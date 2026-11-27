#!/usr/bin/env python3
"""Build a tiny synthetic EPUB 3 whose nav landmarks Apple Books rejects.

Run directly to (re)generate samples/broken-landmarks.epub:
    python3 tests/sample_epub.py
"""

import os
import sys
import zipfile

CONTAINER = """<?xml version="1.0" encoding="UTF-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
  <rootfiles>
    <rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/>
  </rootfiles>
</container>
"""

OPF = """<?xml version="1.0" encoding="utf-8"?>
<package version="{version}" unique-identifier="BookId" xmlns="http://www.idpf.org/2007/opf">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
    <dc:identifier id="BookId">urn:uuid:00000000-0000-4000-8000-000000000000</dc:identifier>
    <dc:title>Broken Landmarks Sample</dc:title>
    <dc:language>en</dc:language>
    <meta property="dcterms:modified">2026-01-01T00:00:00Z</meta>
  </metadata>
  <manifest>
    <item id="nav" href="Text/nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>
    <item id="title" href="Text/title.xhtml" media-type="application/xhtml+xml"/>
    <item id="chapter" href="Text/chapter.xhtml" media-type="application/xhtml+xml"/>
  </manifest>
  <spine>
    <itemref idref="title"/>
    <itemref idref="nav"/>
    <itemref idref="chapter"/>
  </spine>
</package>
"""

NAV = """<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops" lang="en" xml:lang="en">
<head>
  <title>Contents</title>
</head>
<body>
  <nav epub:type="toc" id="toc">
    <h1>Table of Contents</h1>
    <ol>
      <li><a href="title.xhtml">Title Page</a></li>
      <li><a href="nav.xhtml">Contents</a></li>
      <li><a href="chapter.xhtml">Chapter One</a></li>
    </ol>
  </nav>
  <nav epub:type="landmarks" id="landmarks">
    <h1>Guide</h1>
    <ol>
      <li><a epub:type="" href="title.xhtml">Title Page</a></li>
      <li><a epub:type="TOC" href="nav.xhtml">Contents</a></li>
      <li><a epub:type="bodymatter" href="chapter.xhtml">Start</a></li>
    </ol>
  </nav>
</body>
</html>
"""

PAGE = """<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE html>
<html xmlns="http://www.w3.org/1999/xhtml" lang="en" xml:lang="en">
<head><title>{title}</title></head>
<body><h1>{title}</h1><p>{text}</p></body>
</html>
"""

NAV_PATH = "OEBPS/Text/nav.xhtml"


def build(path, nav=NAV, version="3.0"):
    """Write a sample EPUB to path. Returns path."""
    files = [
        ("META-INF/container.xml", CONTAINER),
        ("OEBPS/content.opf", OPF.format(version=version)),
        (NAV_PATH, nav),
        ("OEBPS/Text/title.xhtml", PAGE.format(title="Broken Landmarks Sample", text="A test book.")),
        ("OEBPS/Text/chapter.xhtml", PAGE.format(title="Chapter One", text="Placeholder text.")),
    ]
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr(zipfile.ZipInfo("mimetype", (2026, 1, 1, 0, 0, 0)), "application/epub+zip")
        for name, data in files:
            info = zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            zf.writestr(info, data)
    return path


if __name__ == "__main__":
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "samples", "broken-landmarks.epub")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    print(build(os.path.normpath(out)))
    sys.exit(0)
