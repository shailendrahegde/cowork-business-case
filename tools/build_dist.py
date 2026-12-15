#!/usr/bin/env python3
"""Rebuild cowork-business-case.zip, the file Cowork installs, from skill/cowork-business-case.

    python3 tools/build_dist.py           rebuild the zip
    python3 tools/build_dist.py --check   fail if the zip no longer matches skill/ or the README names another version
"""
import os, re, sys, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "skill", "cowork-business-case")
OUT = os.path.join(ROOT, "cowork-business-case.zip")
TOP = "cowork-business-case"
MAX_OTHER = 20   # Cowork accepts SKILL.md plus at most 20 other files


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
if len(files) - 1 > MAX_OTHER:
    sys.exit(f"{len(files) - 1} files besides SKILL.md; Cowork accepts at most {MAX_OTHER}. Merge or remove some.")
readme_ok = f"v{version()}" in open(os.path.join(ROOT, "README.md"), encoding="utf-8").read()

if "--check" in sys.argv:
    if not os.path.exists(OUT):
        sys.exit("cowork-business-case.zip is missing: run python3 tools/build_dist.py")
    with zipfile.ZipFile(OUT) as z:
        packed = {n: z.read(n) for n in z.namelist() if not n.endswith("/")}
    diff = sorted(set(files) ^ set(packed)) + sorted(n for n in files if n in packed and files[n] != packed[n])
    if diff:
        sys.exit("cowork-business-case.zip is out of date for: " + ", ".join(diff[:10]) + ". Run python3 tools/build_dist.py")
    if not readme_ok:
        sys.exit(f"README.md does not name v{version()}: update the download line.")
    print(f"cowork-business-case.zip matches skill/ (v{version()}, {len(files)} files)")
    sys.exit(0)

with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
    for name, data in files.items():
        info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))   # fixed time: the same source gives the same zip
        info.compress_type = zipfile.ZIP_DEFLATED
        info.external_attr = 0o644 << 16
        z.writestr(info, data)
print(f"v{version()}: {len(files)} files -> cowork-business-case.zip" + ("" if readme_ok else f". Update the README's download line to v{version()}."))
