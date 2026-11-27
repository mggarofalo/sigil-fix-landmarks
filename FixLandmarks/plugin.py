#!/usr/bin/env python3
"""Sigil edit plugin: repair invalid epub:type values in the EPUB 3 nav landmarks.

The repair logic lives in landmarks_core.py (shared with the command-line tool).
Sigil adds this plugin's folder to sys.path, so the sibling import works.
"""

from landmarks_core import fix_landmarks


def run(bk):
    if not bk.epub_version().startswith("3"):
        print("EPUB 2 book: no nav landmarks to fix.")
        return 0
    nav_id = bk.getnavid()
    if nav_id is None:
        print("No nav document found in the manifest.")
        return 0
    original = bk.readfile(nav_id)
    fixed, log = fix_landmarks(original)
    if fixed == original:
        print("Landmarks are already valid. No changes made.")
        return 0
    bk.writefile(nav_id, fixed)
    print("Fixed nav landmarks:")
    for line in log:
        print("  " + line)
    return 0


def main():
    print("This module is a Sigil plugin; run it from Sigil's Plugins menu.")
    return -1


if __name__ == "__main__":
    import sys

    sys.exit(main())
