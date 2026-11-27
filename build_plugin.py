#!/usr/bin/env python3
"""Build the Sigil plugin zip: dist/FixLandmarks_v<version>.zip.

The zip contains the FixLandmarks/ folder (plugin.xml, plugin.py, landmarks_core.py),
which is the layout Sigil's Plugins > Manage Plugins > Add Plugin expects.
"""

import os
import sys
import xml.etree.ElementTree as ET
import zipfile

ROOT = os.path.dirname(os.path.abspath(__file__))
PLUGIN = "FixLandmarks"
FILES = ["plugin.xml", "plugin.py", "landmarks_core.py"]


def build(out_dir=None):
    out_dir = out_dir or os.path.join(ROOT, "dist")
    version = ET.parse(os.path.join(ROOT, PLUGIN, "plugin.xml")).findtext("version")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "%s_v%s.zip" % (PLUGIN, version))
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as zf:
        for name in FILES:
            zf.write(os.path.join(ROOT, PLUGIN, name), "%s/%s" % (PLUGIN, name))
    return path


if __name__ == "__main__":
    print(build())
    sys.exit(0)
