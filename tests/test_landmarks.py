import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "FixLandmarks"))
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

import plugin  # noqa: E402
import sample_epub  # noqa: E402
from landmarks_core import fix_landmarks, infer_type  # noqa: E402

import fix_epub  # noqa: E402


def wrap(items):
    return '<nav epub:type="landmarks" id="landmarks"><ol>%s</ol></nav>' % "".join(
        "<li>%s</li>" % i for i in items
    )


class FixLandmarksTest(unittest.TestCase):
    def test_arthur_fixture(self):
        with open(os.path.join(HERE, "fixtures", "arthur_nav.xhtml"), encoding="utf-8") as f:
            original = f.read()
        fixed, log = fix_landmarks(original)
        self.assertIn('<a epub:type="titlepage" href="xhtml/xhtml-0-3.xhtml#aid_38">Title Page</a>', fixed)
        self.assertIn('<a epub:type="toc" href="xhtml/xhtml-0-6.xhtml#aid_41">Contents</a>', fixed)
        self.assertEqual(len(log), 2)
        # Only those two attributes change.
        reverted = fixed.replace('epub:type="titlepage"', 'epub:type=""')
        reverted = reverted.replace('epub:type="toc" href="xhtml', 'epub:type="TOC" href="xhtml')
        self.assertEqual(reverted, original)

    def test_sample_nav(self):
        fixed, log = fix_landmarks(sample_epub.NAV)
        self.assertIn('epub:type="titlepage" href="title.xhtml"', fixed)
        self.assertIn('epub:type="toc" href="nav.xhtml"', fixed)
        self.assertIn('epub:type="bodymatter"', fixed)
        self.assertEqual(len(log), 2)

    def test_idempotent(self):
        once, _ = fix_landmarks(sample_epub.NAV)
        twice, log = fix_landmarks(once)
        self.assertEqual(once, twice)
        self.assertEqual(log, [])

    def test_valid_unchanged(self):
        nav = wrap(['<a epub:type="cover" href="c.xhtml">Cover</a>'])
        self.assertEqual(fix_landmarks(nav), (nav, []))

    def test_unknown_tokens_dropped(self):
        fixed, _ = fix_landmarks(wrap(['<a epub:type="Bogus TOC toc" href="t.xhtml">X</a>']))
        self.assertIn('epub:type="toc"', fixed)

    def test_missing_attribute_inferred(self):
        fixed, _ = fix_landmarks(wrap(['<a href="c.xhtml">Copyright</a>']))
        self.assertIn('<a epub:type="copyright-page" href="c.xhtml">', fixed)

    def test_uninferable_dropped(self):
        nav = wrap(
            ['<a epub:type="cover" href="c.xhtml">Cover</a>', '<a epub:type="weird" href="w.xhtml">Zzz</a>']
        )
        fixed, log = fix_landmarks(nav)
        self.assertNotIn("w.xhtml", fixed)
        self.assertIn("c.xhtml", fixed)
        self.assertEqual(len(log), 1)

    def test_nav_removed_when_empty(self):
        fixed, log = fix_landmarks("<body>" + wrap(['<a epub:type="" href="w.xhtml">Zzz</a>']) + "</body>")
        self.assertEqual(fixed, "<body></body>")
        self.assertIn("removed landmarks nav", log[-1])

    def test_toc_nav_untouched(self):
        nav = '<nav epub:type="toc"><ol><li><a href="a.xhtml">Zzz</a></li></ol></nav>'
        self.assertEqual(fix_landmarks(nav), (nav, []))

    def test_infer_type_markup_and_entities(self):
        self.assertEqual(infer_type("<span>Table&#160;of Contents</span>"), "toc")
        self.assertEqual(infer_type("Half Title"), "halftitlepage")
        self.assertIsNone(infer_type("Chapter Seven"))


class FixEpubTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp)

    def book(self, name="book.epub", **kw):
        return sample_epub.build(os.path.join(self.tmp, name), **kw)

    def test_fix_writes_sibling(self):
        src = self.book()
        dest, log = fix_epub.fix_book(src)
        self.assertEqual(dest, os.path.join(self.tmp, "book (fixed).epub"))
        self.assertEqual(len(log), 2)
        with zipfile.ZipFile(src) as a, zipfile.ZipFile(dest) as b:
            self.assertIsNone(b.testzip())
            self.assertEqual(a.namelist(), b.namelist())
            first = b.infolist()[0]
            self.assertEqual(first.filename, "mimetype")
            self.assertEqual(first.compress_type, zipfile.ZIP_STORED)
            self.assertEqual(first.extra, b"")
            for info in a.infolist():
                if info.filename != sample_epub.NAV_PATH:
                    self.assertEqual(a.read(info), b.read(info.filename), info.filename)
            self.assertIn(b'epub:type="titlepage"', b.read(sample_epub.NAV_PATH))
        # The fixed book needs no further changes.
        self.assertEqual(fix_epub.fix_book(dest), (None, []))

    def test_in_place(self):
        src = self.book()
        dest, _ = fix_epub.fix_book(src, in_place=True)
        self.assertEqual(dest, src)
        self.assertEqual(os.listdir(self.tmp), ["book.epub"])
        self.assertEqual(fix_epub.fix_book(src), (None, []))

    def test_unchanged_not_written(self):
        src = self.book(nav=fix_landmarks(sample_epub.NAV)[0])
        self.assertEqual(fix_epub.fix_book(src), (None, []))
        self.assertEqual(os.listdir(self.tmp), ["book.epub"])

    def test_epub2_skipped(self):
        src = self.book(version="2.0")
        with self.assertRaises(fix_epub.SkipBook):
            fix_epub.fix_book(src)

    def test_committed_sample_is_broken(self):
        src = shutil.copy(os.path.join(ROOT, "samples", "broken-landmarks.epub"), self.tmp)
        dest, log = fix_epub.fix_book(src)
        self.assertEqual(len(log), 2)
        self.assertEqual(fix_epub.fix_book(dest), (None, []))

    def test_cli_exit_codes(self):
        good = self.book()
        bad = os.path.join(self.tmp, "bad.epub")
        with open(bad, "wb") as f:
            f.write(b"not a zip")
        script = os.path.join(ROOT, "fix_epub.py")
        ok = subprocess.run([sys.executable, script, good], capture_output=True, text=True)
        self.assertEqual(ok.returncode, 0, ok.stderr)
        self.assertIn("'TOC' -> 'toc'", ok.stdout)
        fail = subprocess.run([sys.executable, script, good, bad], capture_output=True, text=True)
        self.assertEqual(fail.returncode, 1)
        self.assertIn("bad.epub: error", fail.stderr)


class FakeBook:
    """Mimics the parts of Sigil's BookContainer the plugin uses."""

    def __init__(self, nav, version="3.0"):
        self.version, self.files = version, {"nav": nav}

    def epub_version(self):
        return self.version

    def getnavid(self):
        return None if self.version == "2.0" else "nav"

    def readfile(self, id):
        return self.files[id]

    def writefile(self, id, data):
        self.files[id] = data


class PluginTest(unittest.TestCase):
    def test_run_fixes_and_is_idempotent(self):
        bk = FakeBook(sample_epub.NAV)
        self.assertEqual(plugin.run(bk), 0)
        self.assertIn('epub:type="titlepage"', bk.files["nav"])
        fixed = bk.files["nav"]
        plugin.run(bk)
        self.assertEqual(bk.files["nav"], fixed)

    def test_run_epub2(self):
        bk = FakeBook(sample_epub.NAV, version="2.0")
        self.assertEqual(plugin.run(bk), 0)
        self.assertEqual(bk.files["nav"], sample_epub.NAV)


if __name__ == "__main__":
    unittest.main()
