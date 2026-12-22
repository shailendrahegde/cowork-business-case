#!/usr/bin/env python3
"""Rebuild cowork-business-case.zip, the file Cowork installs, from skill/cowork-business-case.

    python3 tools/build_dist.py           rebuild the zip (left as it is when nothing in it would change)
    python3 tools/build_dist.py --check   fail if the zip no longer matches skill/ or the README names another version

Added KPI suggestions (contributions/kpis/*.json) go into the zip's KPI library, each in the place of the KPI it
beats. The library in skill/ stays as it is.
"""
import glob, importlib.util, json, os, re, sys, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "skill", "cowork-business-case")
OUT = os.path.join(ROOT, "cowork-business-case.zip")
TOP = "cowork-business-case"
LIBRARY = TOP + "/data/cowork_kpi_question_library.csv"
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


def with_suggestions(files):
    paths = sorted(glob.glob(os.path.join(ROOT, "contributions", "kpis", "*.json")))
    if not paths:
        return files, []
    spec = importlib.util.spec_from_file_location("kpi_suggestions", os.path.join(ROOT, "tools", "kpi_suggestions.py"))
    K = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(K)
    fields, rows = K.load(os.path.join(SRC, "data", "cowork_kpi_question_library.csv"))
    recs = []
    for p in paths:
        rec = json.load(open(p, encoding="utf-8"))
        cur, _ = K.fold(fields, rows, recs)
        problems, _ = K.check(rec, cur, strict=False)
        if problems:
            sys.exit(f"{os.path.relpath(p, ROOT)}: " + " ".join(problems))
        recs.append(rec)
    new_rows, log = K.fold(fields, rows, recs)
    return dict(files, **{LIBRARY: K.csv_bytes(fields, new_rows)}), log


def version():
    m = re.search(r'version: "([^"]+)"', open(os.path.join(SRC, "SKILL.md"), encoding="utf-8").read())
    return m.group(1) if m else "unknown"


def packed():
    if not os.path.exists(OUT):
        return None
    with zipfile.ZipFile(OUT) as z:
        return {n: z.read(n) for n in z.namelist() if not n.endswith("/")}


files, merged = with_suggestions(source_files())
if len(files) - 1 > MAX_OTHER:
    sys.exit(f"{len(files) - 1} files besides SKILL.md; Cowork accepts at most {MAX_OTHER}. Merge or remove some.")
readme_ok = f"v{version()}" in open(os.path.join(ROOT, "README.md"), encoding="utf-8").read()
note = f", {len(merged)} added KPI suggestion(s) in the library" if merged else ""

if "--check" in sys.argv:
    have = packed()
    if have is None:
        sys.exit("cowork-business-case.zip is missing: run python3 tools/build_dist.py")
    diff = sorted(set(files) ^ set(have)) + sorted(n for n in files if n in have and files[n] != have[n])
    if diff:
        sys.exit("cowork-business-case.zip is out of date for: " + ", ".join(diff[:10]) + ". Run python3 tools/build_dist.py")
    if not readme_ok:
        sys.exit(f"README.md does not name v{version()}: update the download line.")
    print(f"cowork-business-case.zip matches skill/ (v{version()}, {len(files)} files{note})")
    sys.exit(0)

if packed() == files:
    print(f"v{version()}: cowork-business-case.zip is up to date ({len(files)} files{note})")
    sys.exit(0)
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
    for name, data in files.items():
        info = zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0))   # fixed time: the same source gives the same zip
        info.compress_type = zipfile.ZIP_DEFLATED
        info.external_attr = 0o644 << 16
        z.writestr(info, data)
for sub, old, new in merged:
    print(f"library: {sub}: '{new}' in place of '{old}'")
print(f"v{version()}: {len(files)} files -> cowork-business-case.zip{note}" + ("" if readme_ok else f". Update the README's download line to v{version()}."))
