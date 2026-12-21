#!/usr/bin/env python3
"""KPI suggestions: issues of plain lines (see Contributing in the README), and their files in contributions/kpis once added.

    python3 tools/kpi_suggestions.py check   the added suggestions, the library's own text, the README's example and the
                                             issue template all pass the skill's checks
    python3 tools/kpi_suggestions.py apply   (GitHub Actions, when the repo owner labels an issue kpi-accepted) read the
                                             issue in $BODY, check it and write its file, or say which line to fix

Nothing runs when an issue is opened. The checks are the skill's own (skill/cowork-business-case/scripts/suggest_kpi.py),
and their messages name lines and library text only, never what the issue says.
"""
import glob, importlib.util, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SK = os.path.join(ROOT, "skill", "cowork-business-case")
DIR = os.path.join(ROOT, "contributions", "kpis")
TMP = os.path.join(ROOT, ".kpi")
README = os.path.join(ROOT, "README.md")
TEMPLATE = os.path.join(ROOT, ".github", "ISSUE_TEMPLATE", "kpi-suggestion.md")


def skill():
    spec = importlib.util.spec_from_file_location("suggest_kpi", os.path.join(SK, "scripts", "suggest_kpi.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


K = skill()


def merged(quiet=False):
    """Every added suggestion, checked against the library with the earlier files already in it (a later file wins a
    shared place). Returns (problems, records, fields, library rows)."""
    fields, rows = K.load(os.path.join(SK, "data", "cowork_kpi_question_library.csv"))
    probs, recs, seen = [], [], {}
    for p in sorted(glob.glob(os.path.join(DIR, "*.json"))):
        name = os.path.relpath(p, ROOT)
        try:
            rec = json.load(open(p, encoding="utf-8"))
            cur, _ = K.fold(fields, rows, recs)
            P, W = K.check(rec, cur, strict=False)
        except Exception as e:   # a file edited out of shape
            P, W = [f"can't be read ({type(e).__name__})"], []
        probs += [f"{name}: {x}" for x in P]
        if not P:
            key = (rec["use_case"]["sub_category"], rec["rank"])
            if key in seen: W.append(f"it takes the same place as {seen[key]}; this later file wins")
            seen[key] = name
            recs.append(rec)
        if not quiet:
            for w in W: print(f"note: {name}: {w}")
    return probs, recs, fields, rows


def docs_problems(rows):
    """The README's example is a suggestion the checks accept, and the issue template has the suggestion's lines."""
    out = []
    m = re.search(r"## Contributing.*?```text\n(.*?)```", open(README, encoding="utf-8").read(), re.S)
    if not m: out.append("README.md: the Contributing section has no example suggestion")
    else: out += [f"README.md example: {p}" for p in K.from_issue(m.group(1), rows)[1]]
    body = open(TEMPLATE, encoding="utf-8").read().split("---", 2)[-1]
    if [ln.split(":")[0] for ln in body.strip().splitlines()] != K.LABELS:
        out.append("the issue template's lines aren't the suggestion's lines, in order")
    return out


def apply():
    body, issue = os.environ.get("BODY", ""), int(os.environ.get("ISSUE", "0"))
    os.makedirs(TMP, exist_ok=True)
    out = open(os.environ["GITHUB_OUTPUT"], "a") if os.environ.get("GITHUB_OUTPUT") else sys.stdout
    _, recs, fields, rows = merged(quiet=True)
    cur, _ = K.fold(fields, rows, recs)
    try:
        rec, P, W = K.from_issue(body, cur)
    except Exception as e:
        rec, P, W = None, [f"The suggestion couldn't be read ({type(e).__name__})."], []
    if P:
        with open(os.path.join(TMP, "problems.md"), "w", encoding="utf-8") as f:
            f.write("This suggestion can't be added yet:\n\n" + "\n".join(f"- {x}" for x in P) +
                    "\n\nEdit the issue to fix the line named above. The kpi-accepted label has been taken off; add it again to retry.\n")
        print("ok=false", file=out)
        return 0
    old = next(r for r in cur if r["sub_category"] == rec["use_case"]["sub_category"] and r["kpi_rank"] == str(rec["rank"]))
    name = f"{K.slug(rec['use_case']['sub_category'])}--{K.slug(rec['kpi'])}.json"
    path = os.path.join(DIR, name)
    if os.path.exists(path): path = os.path.join(DIR, name[:-5] + f"-{issue}.json")
    os.makedirs(DIR, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(rec, f, indent=2, ensure_ascii=False); f.write("\n")
    sub = rec["use_case"]["sub_category"]
    open(os.path.join(TMP, "title.txt"), "w", encoding="utf-8").write(f"Add a KPI suggestion for {sub}")
    open(os.path.join(TMP, "done.md"), "w", encoding="utf-8").write(
        f"Added to the library for {sub}, in the place of {old['kpi']}. The skill zip has been rebuilt with it. Thanks for the suggestion.\n")
    print(f"ok=true\nfile={os.path.relpath(path, ROOT)}", file=out)
    return 0


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "check":
        P, recs, fields, rows = merged()
        P += K.library_problems(rows) + docs_problems(rows)
        for x in P: print(x)
        print(f"{len(recs)} added KPI suggestion(s); the library's text, the README's example and the issue template pass" if not P else f"{len(P)} problem(s)")
        sys.exit(1 if P else 0)
    if cmd == "apply":
        sys.exit(apply())
    sys.exit(__doc__)
