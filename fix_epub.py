#!/usr/bin/env python3
"""Fix invalid EPUB 3 nav landmarks directly in .epub files, without Sigil.

Usage: fix_epub.py [--in-place] BOOK.epub [BOOK.epub ...]

Uses the same repair logic as the Sigil plugin (FixLandmarks/landmarks_core.py).
"""

import argparse
import os
import posixpath
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from urllib.parse import unquote

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "FixLandmarks"))
from landmarks_core import fix_landmarks  # noqa: E402

CONTAINER = "META-INF/container.xml"
NS = {"c": "urn:oasis:names:tc:opendocument:xmlns:container", "opf": "http://www.idpf.org/2007/opf"}


class EpubError(Exception):
    pass


class SkipBook(Exception):
    pass


def find_nav(zf):
    """Return the ZIP entry name of the EPUB 3 nav document."""
    try:
        container = ET.fromstring(zf.read(CONTAINER))
    except KeyError:
        raise EpubError("missing " + CONTAINER) from None
    rootfile = container.find(".//c:rootfile", NS)
    if rootfile is None or not rootfile.get("full-path"):
        raise EpubError("no rootfile in " + CONTAINER)
    opf_path = rootfile.get("full-path")
    try:
        opf = ET.fromstring(zf.read(opf_path))
    except KeyError:
        raise EpubError("OPF not found: " + opf_path) from None
    if not opf.get("version", "").startswith("3"):
        raise SkipBook("EPUB %s book: no nav landmarks to fix" % (opf.get("version") or "2"))
    for item in opf.iterfind("opf:manifest/opf:item", NS):
        if "nav" in item.get("properties", "").split():
            href = unquote(item.get("href", "").split("#")[0])
            return posixpath.normpath(posixpath.join(posixpath.dirname(opf_path), href))
    raise EpubError('no manifest item with properties="nav"')


def rewrite_zip(zf, dest, nav_name, nav_bytes):
    """Write a copy of zf to dest: mimetype first and STORED, nav replaced, order kept."""
    with zipfile.ZipFile(dest, "w") as out:
        if "mimetype" in zf.namelist():
            info = zipfile.ZipInfo("mimetype", zf.getinfo("mimetype").date_time)
            info.compress_type = zipfile.ZIP_STORED
            out.writestr(info, zf.read("mimetype"))
        for info in zf.infolist():
            if info.filename == "mimetype":
                continue
            data = nav_bytes if info.filename == nav_name else zf.read(info)
            out.writestr(info, data)


def output_path(path, in_place):
    if in_place:
        return path
    root, ext = os.path.splitext(path)
    return "%s (fixed)%s" % (root, ext or ".epub")


def fix_book(path, in_place=False):
    """Fix one book. Returns (output_path or None if unchanged, change log)."""
    with zipfile.ZipFile(path) as zf:
        nav_name = find_nav(zf)
        try:
            raw = zf.read(nav_name)
        except KeyError:
            raise EpubError("nav document not found in ZIP: " + nav_name) from None
        original = raw.decode("utf-8")
        fixed, log = fix_landmarks(original)
        if fixed == original:
            return None, log
        dest = output_path(path, in_place)
        fd, tmp = tempfile.mkstemp(suffix=".epub", dir=os.path.dirname(os.path.abspath(dest)))
        os.close(fd)
        try:
            rewrite_zip(zf, tmp, nav_name, fixed.encode("utf-8"))
            os.replace(tmp, dest)
        except BaseException:
            os.unlink(tmp)
            raise
    return dest, log


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("books", nargs="+", metavar="BOOK.epub")
    parser.add_argument("--in-place", action="store_true", help="overwrite the input file")
    args = parser.parse_args(argv)
    failed = 0
    for path in args.books:
        try:
            dest, log = fix_book(path, args.in_place)
        except SkipBook as e:
            print("%s: skipped (%s)" % (path, e))
            continue
        except (EpubError, OSError, zipfile.BadZipFile, ET.ParseError, UnicodeDecodeError) as e:
            print("%s: error: %s" % (path, e), file=sys.stderr)
            failed += 1
            continue
        if dest is None:
            print("%s: landmarks already valid, not changed" % path)
            continue
        print("%s: fixed -> %s" % (path, dest))
        for line in log:
            print("  " + line)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
