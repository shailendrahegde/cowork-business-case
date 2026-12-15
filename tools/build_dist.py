#!/usr/bin/env python3
"""Rebuild dist/cowork-business-case.zip from skill/cowork-business-case, the zip Cowork installs.

    python3 tools/build_dist.py           rebuild the zip
    python3 tools/build_dist.py --check   fail if the zip no longer matches skill/
"""
import os, re, sys, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "skill", "cowork-business-case")
OUT = os.path.join(ROOT, "dist", "cowork-business-case.zip")
TOP = "cowork-business-case"


def source_files():
    out = {}
    for d, dirs, files in os.walk(SRC):
        dirs[:] = sorted(x for x in dirs if x != "__pycache__")
        for f in sorted(files):
            if f.endswith(".pyc") or f == ".DS_Store":
                continue
            p = os.path.join(d, f)
            out[TOP + "/" + os.path.relpath(p, SRC).replace(os.sep, "/")] = open(p, "rb").read()
    return out


def version():
    m = re.search(r'version: "([^"]+)"', open(os.path.join(SRC, "SKILL.md"), encoding="utf-8").read())
    return m.group(1) if m else "unknown"


files = source_files()
if "--check" in sys.argv:
    if not os.path.exists(OUT):
        sys.exit("dist/cowork-business-case.zip is missing: run python3 tools/build_dist.py")
    with zipfile.ZipFile(OUT) as z:
        packed = {n: z.read(n) for n in z.namelist() if not n.endswith("/")}
    diff = sorted(set(files) ^ set(packed)) + sorted(n for n in files if n in packed and files[n] != packed[n])
    if diff:
        sys.exit("dist/ is out of date for: " + ", ".join(diff[:10]) + ". Run python3 tools/build_dist.py")
    print(f"dist/ matches skill/ (v{version()}, {len(files)} files)")
    sys.exit(0)

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
    for name, data in files.items():
        info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))   # fixed time: the same source gives the same zip
        info.compress_type = zipfile.ZIP_DEFLATED
        info.external_attr = 0o644 << 16
        z.writestr(info, data)
print(f"v{version()}: {len(files)} files -> {os.path.relpath(OUT, ROOT)}")
