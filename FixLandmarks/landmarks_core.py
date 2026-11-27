"""Repair the landmarks list in an EPUB 3 nav document (pure logic, stdlib only).

Shared by the Sigil plugin (plugin.py) and the command-line tool (fix_epub.py).

Apple Books rejects ("malformed") or crashes on books whose landmarks carry
invalid epub:type values, e.g. epub:type="" or epub:type="TOC".

For each landmark entry:
  * valid type (any case)      -> lowercased, unknown extra tokens dropped
  * empty/invalid type         -> inferred from the link text ("Title Page" -> titlepage)
  * cannot infer               -> entry removed (landmarks are optional)
If no entries survive, the landmarks <nav> is removed entirely.
"""

import html
import re

# Structural semantics that make sense as landmarks (EPUB 3 Structural Semantics Vocabulary).
VALID = set(
    """
    cover titlepage toc frontmatter bodymatter backmatter loi lot preface foreword
    introduction prologue epilogue preamble dedication epigraph copyright-page
    acknowledgments colophon appendix bibliography glossary index afterword
    conclusion landmarks page-list halftitlepage imprint errata contributors
    other-credits notice credits seriespage
    """.split()
)

# Link-text keyword -> type. Order matters: first match wins.
INFER = [
    ("cover", "cover"),
    ("illustration", "loi"),
    ("list of figures", "loi"),
    ("list of tables", "lot"),
    ("contents", "toc"),
    ("toc", "toc"),
    ("half title", "halftitlepage"),
    ("title", "titlepage"),
    ("copyright", "copyright-page"),
    ("dedication", "dedication"),
    ("epigraph", "epigraph"),
    ("foreword", "foreword"),
    ("preface", "preface"),
    ("introduction", "introduction"),
    ("prologue", "prologue"),
    ("epilogue", "epilogue"),
    ("afterword", "afterword"),
    ("acknowledg", "acknowledgments"),
    ("appendix", "appendix"),
    ("bibliograph", "bibliography"),
    ("glossary", "glossary"),
    ("index", "index"),
    ("colophon", "colophon"),
    ("start", "bodymatter"),
    ("begin", "bodymatter"),
    ("text", "bodymatter"),
]

LANDMARKS_RE = re.compile(
    r'(<nav\b[^>]*\bepub:type\s*=\s*(["\'])[^"\']*\blandmarks\b[^"\']*\2[^>]*>)(.*?)(</nav>)', re.S | re.I
)
LI_RE = re.compile(r"(\s*)<li\b[^>]*>.*?</li>", re.S | re.I)
A_RE = re.compile(r"<a\b([^>]*)>(.*?)</a>", re.S | re.I)
TYPE_RE = re.compile(r'\sepub:type\s*=\s*(["\'])(.*?)\1', re.S)


def infer_type(link_text):
    text = html.unescape(re.sub(r"<[^>]+>", "", link_text)).lower()
    for keyword, etype in INFER:
        if keyword in text:
            return etype
    return None


def fix_entry(li, log):
    """Return the repaired <li> markup, or '' to drop it."""
    a = A_RE.search(li)
    if not a:
        log.append("dropped entry with no link: %s" % li.strip()[:80])
        return ""
    attrs, label = a.group(1), a.group(2)
    m = TYPE_RE.search(attrs)
    old = m.group(2) if m else None
    tokens = [t for t in (old or "").lower().split() if t in VALID]
    new = " ".join(dict.fromkeys(tokens)) or infer_type(label)
    if not new:
        log.append('dropped "%s" (epub:type=%r, cannot infer)' % (label.strip(), old))
        return ""
    if new == old:
        return li
    new_attr = ' epub:type="%s"' % new
    new_attrs = TYPE_RE.sub(new_attr, attrs, count=1) if m else new_attr + attrs
    log.append('"%s": epub:type %r -> %r' % (label.strip(), old, new))
    return li[: a.start(1)] + new_attrs + li[a.end(1) :]


def fix_landmarks(nav_xhtml):
    """Pure function: return (fixed_markup, list_of_change_messages)."""
    log = []

    def fix_nav(m):
        open_tag, body, close_tag = m.group(1), m.group(3), m.group(4)
        new_body = LI_RE.sub(lambda li: fix_entry(li.group(0), log), body)
        if not LI_RE.search(new_body):
            log.append("no valid landmarks left; removed landmarks nav")
            return ""
        return open_tag + new_body + close_tag

    return LANDMARKS_RE.sub(fix_nav, nav_xhtml), log
