"""Checks that the skill text and the generated decks follow Rule 45 and the v0.4 session changes.

    python3 scripts/verify_skill.py      (run from anywhere; prints PASS/FAIL per check)
    python3 scripts/verify_skill.py --library rows.jsonl [input.json]   (KPI library rows check, Rules 37-39)
    python3 scripts/verify_skill.py --deck <out>/manifest.json <saved model read>.json   (did the live deck land? Rule 50)
"""
import json, glob, re, subprocess, os, sys, tempfile
SK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# ---------- KPI library rows check (Rules 37-39), used when the library is rebuilt
LAG=re.compile(r"\b(revenue|bookings won|win rate|wins?\b|conversion|retention|churn|renewal rate|satisf|csat|nps|score|engagement|adoption|accura|error|defect|failure|fail rate|mortality|rework|finding|incident|complaint|on[- ]time|sla|slo|attainment|spend|cost|fees?|saving|margin|profit|roi|penalt|loss|yield|productivity|time saved|hours returned)",re.I)
BANQ=re.compile(r"\b(should|aim|target|goal|standard|ideal|expect|hope|plan to|would like|want)\b",re.I)
SLOTS={"More":({"effort","volume"},{"effort","volume","waiting"}),"Better":({"rate"},{"rate","effort"}),"Faster":({"cycle"},{"cycle","hands_on"})}
SIG={"More":"activity","Better":"coverage","Faster":"flow"}
KEYS="sub_category category domain kpi_rank kpi lens signal unit better item items work slots limit freed_time_goes_to system leads_to adapt skip_if".split()
def library_check(rows,inp=None):
    p=[]
    if inp is not None:
        if len(rows)!=3*len(inp): p.append(f"{len(rows)} rows for {len(inp)} sub-categories")
        want=[x['sub_category'] for x in inp for _ in range(3)]
        got=[r.get('sub_category') for r in rows]
        if got!=want[:len(got)]: p.append("sub-category order differs from input")
    for r in rows:
        t=f"{r.get('sub_category')} #{r.get('kpi_rank')} {r.get('kpi')}"
        miss=[k for k in KEYS if k not in r]
        if miss: p.append(f"{t}: missing {miss}"); continue
        L=r['lens']
        if L not in SLOTS: p.append(f"{t}: lens {L}"); continue
        if r['signal']!=SIG[L]: p.append(f"{t}: signal {r['signal']} for {L}")
        if LAG.search(r['kpi']): p.append(f"{t}: lagging word in KPI name")
        if len(r['kpi'].split())>6: p.append(f"{t}: name over 6 words")
        if r['kpi_rank']==1 and L!="More": p.append(f"{t}: rank 1 must be More")
        if L=="More" and r['unit'] not in ("count per week","count per month"): p.append(f"{t}: unit {r['unit']}")
        if L=="Better" and (not r['unit'].startswith('%') or r['better']!='higher'): p.append(f"{t}: Better unit/direction")
        if L=="Faster" and r['better']!='lower': p.append(f"{t}: Faster direction")
        ids={s['id'] for s in r['slots']}
        lo,hi=SLOTS[L]
        if not (lo<=ids<=hi): p.append(f"{t}: slots {sorted(ids)}")
        for s in r['slots']:
            if BANQ.search(s['question']): p.append(f"{t}/{s['id']}: banned word in question")
            if not s['question'].startswith(('About', 'How many', 'What share', 'Days from', 'On average')): p.append(f"{t}/{s['id']}: question must start with About, How many, What share or Days from")
            if len(s['question'].split()) > 20: p.append(f"{t}/{s['id']}: question over 20 words")
            if len(s.get('bands',[]))!=5: p.append(f"{t}/{s['id']}: {len(s.get('bands',[]))} bands")
            if not isinstance(s.get('default'),(int,float)): p.append(f"{t}/{s['id']}: default not a number")
            elif s['default']!=round(s['default']) and s['default']>=10: p.append(f"{t}/{s['id']}: default not round")
            if s.get('ask_as') not in ('team','per person'): p.append(f"{t}/{s['id']}: ask_as")
    for i in range(0,len(rows),3):
        ls={r.get('lens') for r in rows[i:i+3]}
        if len(ls)<2: p.append(f"{rows[i].get('sub_category')}: only one lens")
    return p
def deck_check(manifest_path, model_path):
    """Rule 50: compare the live deck (a GetArtifactModel read saved as JSON) with the build manifest.
    Prints PASS, or the slides that did not land and the batches to resend."""
    m = json.load(open(manifest_path))
    if model_path.lower().endswith(".pptx"):   # the copy GetArtifactModel(render=true) writes to renderPath
        from pptx import Presentation
        prs = Presentation(model_path)
        slides = [{"shapes": [{"text": sh.text_frame.text} for sh in s_.shapes if sh.has_text_frame]} for s_ in prs.slides]
        d = {"slideCount": len(slides), "slides": slides}
    else:
        raw = open(model_path).read(); d = json.loads(raw[raw.index("{"):]); slides = d.get("slides", [])
    norm = lambda t: re.sub(r"\s+", " ", (t or "").replace("\u00a0", " ")).strip()
    bad = []
    if d.get("slideCount", len(slides)) != m["slide_count"]: bad.append(f"slide count {d.get('slideCount', len(slides))}, expected {m['slide_count']}")
    missing = []
    for x in m["slides"]:
        sl = slides[x["n"] - 1] if x["n"] - 1 < len(slides) else None
        texts = [norm(sh.get("text")) for sh in (sl or {}).get("shapes", [])]
        if not sl or norm(x["title"]) not in texts: missing.append(x["n"])
    if missing:
        bad.append(f"slides missing their content: {missing}")
        rs = [i + 1 for i, b in enumerate(m.get("batch_slides", [])) if set(b) & set(missing)]
        if rs: bad.append(f"resend batches: {['b%d.json' % i for i in rs]}")
    print("PASS deck matches the build" if not bad else "FAIL " + "; ".join(bad)); sys.exit(0 if not bad else 1)

if len(sys.argv) > 3 and sys.argv[1] == "--deck":
    deck_check(sys.argv[2], sys.argv[3])

if len(sys.argv) > 2 and sys.argv[1] == "--library":
    rows = [json.loads(l) for l in open(sys.argv[2]) if l.strip()]
    inp = json.load(open(sys.argv[3])) if len(sys.argv) > 3 else None
    p = library_check(rows, inp); print(len(rows), "rows,", len(p), "problems"); [print(" ", x) for x in p[:60]]; sys.exit(1 if p else 0)

res = []
def ok(name, cond, detail=""): res.append((name, bool(cond), detail))

# ---------- skill text
S = open(f"{SK}/SKILL.md").read(); I = open(f"{SK}/reference/cowork_session_intro.md").read()
C = open(f"{SK}/reference/cowork_case_constitution.md").read(); L = open(f"{SK}/CHANGELOG.md").read(); D = C
step2 = S[S.index("## Step 2"):S.index("## Step 3")]
ok("SKILL: version 0.22", 'version: "0.22"' in S and "Version 0.22" in S and "## v0.22" in L)
_ex = f"{SK}/examples/example_export_hr_2026-11-11_to_2026-12-10.csv"
_pe = subprocess.run(["python3", f"{SK}/scripts/prepare_export.py", _ex, "--out", tempfile.mkdtemp()], capture_output=True, text=True)
_pj = json.loads(_pe.stdout) if _pe.returncode == 0 else {}
_card, _q, _tm = _pj.get("step1_card", {}), _pj.get("step1_question", []), _pj.get("sub_category_table_md", "")
_ct = json.dumps(_card)
_uc = _pj.get("sub_categories", [])
ok("prepare_export: Step 1 table card names the top two, step and time, KPI column, every row lettered (Rule 51)",
   _card.get("type") == "AdaptiveCard" and _card.get("body") and _uc and f"most for {_uc[0]['sub_category']} and {_uc[1]['sub_category']}" in _card["body"][3]["text"]
   and _ct.count('"ProgressBar"') == 3 and all(x in _ct for x in ("1  Choose sub-categories and KPIs", "2  A few quick questions", "3  Your deck"))
   and _card["body"][0]["text"] == "Your Cowork business case: 3 steps, about 8 minutes" and _card["body"][1]["text"].startswith("You'll get a deck that links")
   and _card["body"][2]["columns"][0]["items"][0]["value"] == 100 and _card["body"][2]["columns"][1]["items"][0]["value"] == 0 and _card["body"][3].get("separator") is True and "KPI it would track" in _ct and "3 KPIs to choose from" in _ct
   and all(f'"text": "{u["letter"]}"' in _ct for u in _uc) and sum(1 for x in _card["body"] if x.get("type") == "Container" and x.get("style") == "accent") == 1, _ct[:200])
ok("prepare_export: Step 1 question has the four choices, no list inside (Rules 51-52)",
   len(_q) == 1 and _q[0]["header"] == "Step 1 of 3" and _q[0]["question"].startswith("■□□□ Build the case on ") and [o["label"] for o in _q[0]["options"]] == ["Yes, use A and B", "Change a KPI", "Pick other sub-categories", "Skip KPIs"] and _q[0]["options"][-1]["description"] == "Stay with assisted hours for now"
   and len(_q[0]["question"].split(": ", 1)[-1].split()) <= 15 and _uc[2]["sub_category"] not in _q[0]["question"], _q)
_kc = subprocess.run(["python3", f"{SK}/scripts/prepare_export.py", _ex, "--out", tempfile.mkdtemp(), "--kpi-card", "C", "d"], capture_output=True, text=True)
_kq = json.loads(_kc.stdout).get("kpi_card", []) if _kc.returncode == 0 else []
ok("prepare_export: KPI card for typed letters, suggested KPI first, three each, no added 'other' option (Rule 52)",
   len(_kq) == 2 and all(len(q["options"]) == 3 and q["options"][0]["label"].endswith("(suggested)") and not any(o["label"].endswith("(suggested)") for o in q["options"][1:]) for q in _kq)
   and "own_kpi" not in json.loads(_kc.stdout)
   and _kq[0]["header"] == "KPI for C" and _kq[1]["header"] == "KPI for D" and all(q["question"].startswith("■□□□ Which KPI should ") for q in _kq), _kq[:1])
ok("prepare_export: plain-text fallback table with one-word reply", "| Sub-category | Cowork cost | KPI it would track |" in _tm and "Reply **yes**" in _tm and "**C D**" in _tm)
ok("SKILL: table card and question in one turn, fallback if the card fails (Rule 51)", "`render_ui` with `step1_card`" in S and "`step1_question`" in S and "If `render_ui` fails, send `sub_category_table_md`" in S)
ok("Constitution: Rule 51 table card with the question under it", "**Rule 51." in C and "Never list sub-categories inside a question card" in C and "stays on screen above the question card" in C)
ok("Constitution: Rule 52 two kinds of change, sub-category then KPI", "**Rule 52." in C and "| Choice check |" in C)
ok("SKILL: three steps, settings last (Rule 48)", "Step 1 of 3" in S and "Step 2 of 3" in S and "Step 3 of 3" in S and "Settings come last" in S and "Use standard settings" in S and "of 4" not in S)
ok("SKILL: KPI-only change goes straight to KPIs; sub-category change is a tap list, then always the KPI card (Rule 52)", "--kpi-card A B" in S and "`pick_card`" in S and "--within" in S and "Type up to 3 letters" not in S and "**always** run `--kpi-card`" in S)
_pk = _pj.get("pick_card", []) if _pj.get("pick_level") == "sub_category" else []
_pl = [o["label"] for q in _pk for o in q["options"]]
ok("prepare_export: sub-category tap list = every row once, multi-select pages of 2-10 (Rule 52)",
   _pk and all(q.get("multiSelect") is True and 2 <= len(q["options"]) <= 15 for q in _pk) and len(_pk) == 1
   and _pl == [f"{u['letter']}: {u['sub_category']}" for u in _uc[:15]] and all(o["description"].startswith("$") for q in _pk for o in q["options"]), _pk[:1])
_ka = subprocess.run(["python3", f"{SK}/scripts/prepare_export.py", _ex, "--out", tempfile.mkdtemp(), "--kpi-card", "\n".join(_pl[i] for i in (0, 2, 3))], capture_output=True, text=True)
# Rule 53: a large export (HR + Sales examples together: 22 sub-categories, 2 domains) is grouped by Domain
import csv as _c2
_bd = tempfile.mkdtemp(); _bx = os.path.join(_bd, "combined_2026-11-11_to_2026-12-10.csv")
_rows = [r for f in (_ex, f"{SK}/examples/example_export_sales_2026-11-11_to_2026-12-10.csv") for r in _c2.DictReader(open(f, encoding="utf-8-sig"))]
with open(_bx, "w", newline="") as _f: _w = _c2.DictWriter(_f, list(_rows[0].keys())); _w.writeheader(); _w.writerows(_rows)
_bj = json.loads(subprocess.run(["python3", f"{SK}/scripts/prepare_export.py", _bx, "--out", _bd], capture_output=True, text=True).stdout or "{}")
_bc = json.dumps(_bj.get("step1_card", {})); _doms = sorted({u["domain"] for u in _bj.get("sub_categories", [])})
ok("Large export: first card keeps the suggested two, then lists domains, not every sub-category (Rule 53)",
   _bj.get("large_export") is True and _bj.get("pick_level") == "domain" and f"sub-categories in {len(_doms)} domains" in _bc and "Largest:" in _bc
   and sum(f'"text": "{u["sub_category"]}"' in _bc for u in _bj["sub_categories"]) == 2 and [o["label"] for o in _bj["step1_question"][0]["options"]][0] == "Yes, use A and B", _bc[:200])
ok("Large export: domain tap list, then sub-categories by name with no letters, then numbered KPI card (Rule 53)",
   sorted(o["label"] for q in _bj.get("pick_card", []) for o in q["options"]) == _doms and all(q.get("multiSelect") for q in _bj["pick_card"]), _bj.get("pick_card"))
_wd = json.loads(subprocess.run(["python3", f"{SK}/scripts/prepare_export.py", _bx, "--out", _bd, "--within", _bj["pick_card"][0]["options"][0]["label"], "--level", "domain"], capture_output=True, text=True).stdout or "{}")
_wl = [o["label"] for q in _wd.get("card", []) for o in q["options"]]
_wk = json.loads(subprocess.run(["python3", f"{SK}/scripts/prepare_export.py", _bx, "--out", _bd, "--kpi-card", "\n".join(_wl[2:4])], capture_output=True, text=True).stdout or "{}")
ok("Large export: --within lists that domain's sub-categories; --kpi-card reads names", _wd.get("level") == "sub_category" and _wl and not any(":" in l[:3] for l in _wl)
   and [q["header"] for q in _wk.get("kpi_card", [])] == ["KPI 1", "KPI 2"], (_wd.get("level"), _wl[:3], _wk.get("kpi_card", [])[:1]))
# no grouping when the groups would not halve the list: same 22 sub-categories, each in its own domain and category
_nd = tempfile.mkdtemp(); _nx = os.path.join(_nd, "spread_2026-11-11_to_2026-12-10.csv")
with open(_nx, "w", newline="") as _f:
    _w = _c2.DictWriter(_f, list(_rows[0].keys())); _w.writeheader()
    [_w.writerow(dict(r, Domain=f"Domain {i}", Category=f"Category {i}") if r["Category"] != "Other" else r) for i, r in enumerate(_rows)]
_nj = json.loads(subprocess.run(["python3", f"{SK}/scripts/prepare_export.py", _nx, "--out", _nd], capture_output=True, text=True).stdout or "{}")
ok("No grouping at 20 or fewer sub-categories, or when domains and categories would not halve the list (Rule 53)",
   _pj.get("large_export") is False and _nj.get("large_export") is False and _nj.get("pick_level") == "sub_category"
   and len([o for q in _nj.get("pick_card", []) for o in q["options"]]) == 15 and len(_nj.get("pick_card", [])) == 1 and "more sub-categories with lower cost" in json.dumps(_nj.get("step1_card")),
   (_pj.get("large_export"), _nj.get("large_export"), _nj.get("pick_level")))
_cd = tempfile.mkdtemp(); _cx = os.path.join(_cd, "onedomain_2026-11-11_to_2026-12-10.csv")
_ls = sorted({(r["domain"], r["category"], r["sub_category"]) for r in _c2.DictReader(open(f"{SK}/data/cowork_kpi_question_library.csv")) if r["domain"] == "Banking, Insurance & Financial Services"})
with open(_cx, "w", newline="") as _f:
    _w = _c2.writer(_f); _w.writerow(["Sessions", "Assisted hours (modeled)", "Billed cost attributed (USD)", "Distinct users", "Domain", "Category", "Sub-category"])
    [_w.writerow([20 + i, 30 + 7 * i, 25 + (i * 37) % 400, 3 + i % 9, d, c, sc]) for i, (d, c, sc) in enumerate(_ls)]
_cj = json.loads(subprocess.run(["python3", f"{SK}/scripts/prepare_export.py", _cx, "--out", _cd], capture_output=True, text=True).stdout or "{}")
_cc = _cj.get("pick_card", []); _c1 = _cc[0]["options"][0]["label"] if _cc else ""
_cw = json.loads(subprocess.run(["python3", f"{SK}/scripts/prepare_export.py", _cx, "--out", _cd, "--within", _c1, "--level", "category"], capture_output=True, text=True).stdout or "{}")
ok("Large export: rolled up to Category first, then its sub-categories (Rule 53)",
   _cj.get("large_export") is True and _cj.get("pick_level") == "category" and f"{len(_ls)} sub-categories in 11 categories" in json.dumps(_cj.get("step1_card"))
   and "■□□□ Which categories should the case cover?" in _cc[0]["question"] and _cw.get("level") == "sub_category"
   and {o["label"] for q in _cw.get("card", []) for o in q["options"]} == {sc for d, c, sc in _ls if c == _c1}, (_cj.get("pick_level"), _cw.get("level")))
_mx = os.path.join(_bd, "manyareas_2026-11-11_to_2026-12-10.csv")
with open(_mx, "w", newline="") as _f:
    _w = _c2.DictWriter(_f, list(_rows[0].keys())); _w.writeheader()
    [_w.writerow(dict(r, Category=f"Category {i}") if r["Category"] != "Other" else r) for i, r in enumerate(_rows)]
_mj = json.loads(subprocess.run(["python3", f"{SK}/scripts/prepare_export.py", _mx, "--out", _bd], capture_output=True, text=True).stdout or "{}")
ok("Large export: Domain only when categories do not solve it (Rule 53)", _mj.get("pick_level") == "domain", _mj.get("pick_level"))
_p3 = json.loads(subprocess.run(["python3", f"{SK}/scripts/prepare_export.py", _ex, "--out", tempfile.mkdtemp(), "--kpi-card", "C", "D", "E"], capture_output=True, text=True).stdout or "{}")
_yp = _pj.get("progress", {}).get("yes_path", {}); _allq = [q["question"] for q in _pk + _q + _kq + _p3.get("kpi_card", [])]
# v0.15: an A365 Business Analytics CSV: no dates in the name, "$" and thousands separators, a hidden value
import csv as _c3
_xd = tempfile.mkdtemp(); _xx = os.path.join(_xd, "cowork-activity.csv")
_hr = list(_c3.DictReader(open(_ex, encoding="utf-8-sig")))
with open(_xx, "w", newline="") as _f:
    _w = _c3.DictWriter(_f, list(_hr[0].keys())); _w.writeheader()
    for r in _hr: _w.writerow(dict(r, **{"Billed cost attributed (USD)": f"${float(r['Billed cost attributed (USD)']):,.2f}"}))
    _w.writerow(dict(_hr[0], **{"Sub-category": "Hidden Row", "Sessions": "<5"}))
_r0 = subprocess.run(["python3", f"{SK}/scripts/prepare_export.py", _xx, "--out", _xd, "--ending", "2026-12-15"], capture_output=True, text=True)
_r2 = subprocess.run(["python3", f"{SK}/scripts/prepare_export.py", _xx, "--out", tempfile.mkdtemp(), "--period", "2026-11-01", "2026-11-30"], capture_output=True, text=True)
_j1 = json.loads(_r0.stdout or "{}"); _j2 = json.loads(_r2.stdout or "{}")
_pjp = os.path.join(_xd, "period.json"); _pjs = json.load(open(_pjp)) if os.path.exists(_pjp) else {}
_before = sorted(os.listdir(_xd))
_r3 = subprocess.run(["python3", f"{SK}/scripts/prepare_export.py", _xx, "--out", _xd, "--kpi-card", "A", "B"], capture_output=True, text=True)
_cl = list(_c3.DictReader(open(os.path.join(_xd, "export.csv")))) if _r0.returncode == 0 else []
ok("A365 export: no dates anywhere is read as the 30 days ending today, marked assumed and never asked; dates the user gives win; a follow-up call writes nothing (v0.15)",
   _r0.returncode == 0 and _j1.get("period") == {"start": "2026-11-16", "end": "2026-12-15"} and _j1.get("period_source") == "assumed"
   and _pjs == {"start": "2026-11-16", "end": "2026-12-15", "source": "assumed"} and _j1.get("export_csv", "").endswith("export.csv")
   and _j2.get("period") == {"start": "2026-11-01", "end": "2026-11-30"} and _j2.get("period_source") == "given"
   and _r3.returncode == 0 and len(json.loads(_r3.stdout or "{}").get("kpi_card", [])) == 2 and sorted(os.listdir(_xd)) == _before,
   (_r0.stderr[-160:], _j1.get("period"), _j2.get("period"), _before, sorted(os.listdir(_xd))))
ok("A365 export: '$1,234.50' costs read as numbers; a hidden value drops the row and names it in the notes (v0.15)",
   [round(u["cost"], 2) for u in _j1.get("sub_categories", [])] == [round(u["cost"], 2) for u in _uc] and not any("$" in r["Billed cost attributed (USD)"] for r in _cl)
   and any("Hidden Row" in n for n in _j1.get("export_notes", [])), (_j1.get("export_notes"), _cl[:1]))
ok("SKILL: the export request points to A365 Business Analytics with the exact prompt; the period is never asked (v0.15)",
   "a365analytics.cloud.microsoft/InteractiveInsights" in S and "> Sort by Sessions from highest to lowest. Return only the CSV download link." in S
   and "Never ask for the period." in S and "--ending <the user's local date>" in S and "Which 30 days" not in S + C and "Export period" not in S + C and "--last-days" not in S)
_ah = json.load(open(f"{SK}/examples/answers_example_hr.json")); _ah.pop("period", None); _ah.pop("session_date", None)
json.dump(_ah, open(os.path.join(_xd, "answers.json"), "w"))
_g = subprocess.run(["python3", f"{SK}/scripts/generate_case.py", "--export", os.path.join(_xd, "export.csv"), "--answers", os.path.join(_xd, "answers.json"), "--out", os.path.join(_xd, "out")], capture_output=True, text=True)
_gc = json.load(open(os.path.join(_xd, "out", "calc.json"))) if _g.returncode == 0 else {}
ok("A365 export: the deck reads the assumed period from period.json and its notes say so (v0.15)",
   _gc.get("period") == ["2026-11-16", "2026-12-15"] and _gc.get("period_source") == "assumed"
   and any("the window the A365 Business Analytics prompt asks for" in open(p, encoding="utf-8").read() for p in glob.glob(os.path.join(_xd, "out", "b*.json"))),
   (_g.returncode, _g.stderr[-300:], _gc.get("period")))
ok("Own KPI: the first card and 'Change a KPI' say the user can name their own; the card's text field takes it (Part 8) (v0.15)",
   any(o["label"] == "Change a KPI" and o["description"].endswith("pick another KPI or name your own") for o in _q[0]["options"]) and "or name your own" in _ct
   and "Describe another option" in S and "Describe another option" in C and "### 3. User-submitted KPIs" in C and "My own KPI" not in S + C)
# v0.16: the second path, the same table pulled from A365 Analytics (run_query result saved as returned)
_s1 = S[S.index("## Step 1"):S.index("## Step 2")]
ok("SKILL: the export stays the main path; the pull is offered only when the plugin's tools are found, never with an export attached, and falls back to the export (v0.16)",
   "The export is the main path." in _s1 and "never pull" in _s1 and "`run_query|get_team_composition|list_attributes`" in _s1
   and _s1.index("Create one downloadable CSV") < _s1.index("Or reply **pull it**") < _s1.index("### Second path")
   and "--pulled <the user's local date>" in _s1 and "credits are a separate unit" in _s1
   and "send the Step 1 message for the export" in _s1 and "Never fill a gap with a guess." in _s1 and "Step 0. Read the export.**\n- The export is the main path." in C)
_F = {"Sessions": "SessionCount", "Assisted hours (modeled)": "AssistedHoursModeled", "Billed cost attributed (USD)": "BilledCostAttributedUsd",
      "Distinct users": "DistinctUsers", "Domain": "UseCaseDomain", "Category": "UseCaseCategory", "Sub-category": "UseCaseSubCategory"}
_NUM = ("Sessions", "Assisted hours (modeled)", "Billed cost attributed (USD)", "Distinct users")
_recs = [{_F[k]: (float(v) if k in _NUM else v) for k, v in r.items()} for r in reversed(_hr)]
_md = "| " + " | ".join(_F.values()) + " |\n|" + "---|" * len(_F) + "\n" + "\n".join("| " + " | ".join(str(r[f]) for f in _F.values()) + " |" for r in _recs)
_shapes = {"rows": _recs,
           "columns and rows": {"columns": [{"name": f} for f in _F.values()], "rows": [[r[f] for f in _F.values()] for r in _recs]},
           "text holding JSON": {"content": [{"type": "text", "text": json.dumps({"result": {"rows": _recs}})}]},
           "markdown table": {"content": [{"type": "text", "text": "Cowork activity:\n\n" + _md}]}}
_pdir = tempfile.mkdtemp()
_base = subprocess.run(["python3", f"{SK}/scripts/prepare_export.py", _ex, "--out", os.path.join(_pdir, "csv"), "--period", "2026-11-11", "2026-12-10"], capture_output=True, text=True)
_bj = json.loads(_base.stdout or "{}"); _same = {}
for _k, _v in _shapes.items():
    _d = os.path.join(_pdir, _k.replace(" ", "_")); _pp = _d + ".json"; json.dump(_v, open(_pp, "w"))
    _r = subprocess.run(["python3", f"{SK}/scripts/prepare_export.py", _pp, "--out", _d, "--period", "2026-11-11", "2026-12-10", "--pulled", "2026-12-18"], capture_output=True, text=True)
    _j = json.loads(_r.stdout or "{}")
    _same[_k] = (_r.returncode == 0 and _j.get("sub_categories") == _bj.get("sub_categories") and _j.get("step1_card") == _bj.get("step1_card")
                 and _j.get("period_source") == "a365 pull" and json.load(open(os.path.join(_d, "period.json"))).get("pulled") == "2026-12-18")
ok("Second path: an A365 pull in four result shapes gives the same sub-categories and first card as the CSV, marked as pulled (v0.16)", _bj and len(_same) == 4 and all(_same.values()), _same)
_e = []
for _b in ([{k: v for k, v in r.items() if k != "DistinctUsers"} for r in _recs],
           [dict({k: v for k, v in r.items() if k != "BilledCostAttributedUsd"}, BilledCredits=12345) for r in _recs]):
    _pp = os.path.join(_pdir, f"bad{len(_e)}.json"); json.dump(_b, open(_pp, "w"))
    _e.append(subprocess.run(["python3", f"{SK}/scripts/prepare_export.py", _pp, "--out", os.path.join(_pdir, f"bad{len(_e)}"), "--pulled", "2026-12-18"], capture_output=True, text=True))
ok("Second path: a missing field, or cost in credits only, stops with a plain message and writes no export (v0.16)",
   _e[0].returncode != 0 and "Distinct users" in _e[0].stderr and _e[1].returncode != 0 and "credits" in _e[1].stderr
   and not any(os.path.exists(os.path.join(_pdir, f"bad{i}", "export.csv")) for i in (0, 1)), (_e[0].stderr[-150:], _e[1].stderr[-150:]))
json.dump(_ah, open(os.path.join(_pdir, "answers.json"), "w"))
_gs = {_k: subprocess.run(["python3", f"{SK}/scripts/generate_case.py", "--export", os.path.join(_pdir, _k, "export.csv"), "--answers", os.path.join(_pdir, "answers.json"),
                           "--out", os.path.join(_pdir, _k, "out")], capture_output=True, text=True) for _k in ("csv", "rows")}
_cc = {_k: (json.load(open(os.path.join(_pdir, _k, "out", "calc.json"))) if _g2.returncode == 0 else {}) for _k, _g2 in _gs.items()}
_strip = lambda c: {k: v for k, v in c.items() if k not in ("export", "period_source")}
_pn = any("pulled from A365 Analytics through its Cowork plugin (preview) on 18 Dec 2026" in open(p, encoding="utf-8").read() for p in glob.glob(os.path.join(_pdir, "rows", "out", "b*.json")))
ok("Second path: the case from the pull matches the CSV's figure for figure, and the deck's notes say it was pulled and when (v0.16)",
   _cc["csv"] and _strip(_cc["csv"]) == _strip(_cc["rows"]) and _cc["rows"].get("period_source") == "a365 pull" and _pn,
   ([g.returncode for g in _gs.values()], _gs["rows"].stderr[-200:], _pn, [k for k in _cc["csv"] if _cc["csv"].get(k) != _cc["rows"].get(k)][:6]))
# v0.19: KPI suggestions are made on GitHub, never from a session
_s6 = S[S.index("## Step 6"):S.index("## When NOT to use")]
ok("SKILL: no KPI suggestion flow in a session; a user who named their own KPI is pointed to the repo's Issues at delivery (v0.19)",
   "suggest_kpi" not in S and "Suggest a better KPI for the library" not in S and "suggest it**" not in S
   and "github.com/shailendrahegde/cowork-business-case/issues" in _s6 and "only if the user named their own KPI" in _s6
   and "**Suggesting a KPI for the shared library:**" in S and not os.path.exists(f"{SK}/scripts/suggest_kpi.py")
   and "Nothing is sent from the session." in C, _s6[-400:])
# v0.20: the rows are sub-categories, A365's name for the level the export is grouped by (Rule 54)
_LV = re.compile(r"(?i)\buse[ -]cases?\b")
def _lv_lines(text):   # lines that say "use case" outside the explanation of A365's levels or library wording
    text = re.sub(r"(?i)(\buse)[ \t]*\n[ \t>*#-]*(cases?\b)", r"\1 \2", text)   # v0.21: also when wrapped across two lines
    return [l.strip()[:90] for l in text.splitlines() if _LV.search(l) and not re.search(r"A365|sub-category > use case|AI use cases assessed", l)]
_lvt = _lv_lines(S) + _lv_lines(I) + _lv_lines(C) + _lv_lines(open(f"{SK}/reference/generator_answers_schema.md", encoding="utf-8").read())
ok("Wording: the rules, session text and schema call the rows sub-categories; 'use case' only where A365's levels are explained (Rule 54, v0.20)",
   "**Rule 54." in C and "| Level-name check |" in C and "| Old level name |" in C and not _lvt, _lvt[:3])
_kv = json.loads(subprocess.run(["python3", f"{SK}/scripts/prepare_export.py", _ex, "--out", tempfile.mkdtemp(), "--kpi-card", "A", "B"], capture_output=True, text=True).stdout or "{}")
_said = json.dumps([_card, _q, _pj.get("pick_card"), _tm, _kv.get("kpi_card"), _kv.get("progress")], ensure_ascii=False)
_said_bad = [m for m in _LV.findall(_said.replace("A365's level above use cases", ""))]
ok("Session cards: rows are sub-categories, one line says they are A365's level above use cases, the export is the group's (Rule 54, v0.20)",
   not _said_bad and _said.count("A365's level above use cases") == 1 and "Your group used Cowork" in _said and "what your group used Cowork for" in _said
   and _pj.get("pick_level") == "sub_category" and "sub_category_table_md" in _pj and "sub_categories" in _pj and "use_cases" not in _pj
   and [x["sub_category"] for x in _kv.get("progress", {}).get("sub_categories", [])] == [u["sub_category"] for u in _uc[:2]], (_said_bad, _pj.get("pick_level")))
import importlib.util as _ilu
_ls = _ilu.spec_from_file_location("cbc_lint", f"{SK}/scripts/lint.py"); _lint = _ilu.module_from_spec(_ls); _ls.loader.exec_module(_lint)
_lh = lambda txt, ex=(): sum(1 for h in _lint.lint([{"op": "add_text_box", "slide": 1, "text": txt}], 0, exempt=ex)[0] if h[2] == _lint.LEVEL_NAME)
ok("Lint: blocks 'use case' on slides and in notes, allows A365's level chain and library text that names the work (Rule 54, v0.20)",
   _lh("Each use case moves one KPI") == 1 and _lh("SEVEN OTHER USE CASES") == 1 and _lh("A365 sorts the work into domain > category > sub-category > use case.") == 0
   and _lh("Cowork could lift AI use cases assessed by 4", ["AI use cases assessed"]) == 0
   and sum(1 for h in _lint.lint([{"op": "set_notes", "slide": 1, "text": "one session can count toward several use cases"}], 0)[0] if h[2] == _lint.LEVEL_NAME) == 1)
_hd = tempfile.mkdtemp()
_hg = subprocess.run(["python3", f"{SK}/scripts/generate_case.py", "--export", _ex, "--answers", f"{SK}/examples/answers_example_hr.json", "--out", _hd], capture_output=True, text=True)
_hops = [o for f in sorted(glob.glob(f"{_hd}/b*.json")) for o in json.load(open(f))]
_htx = "\n".join([o.get("text") or "" for o in _hops] + [q["text"] for o in _hops for q in (o.get("paragraphs") or [])])
ok("HR deck: slides and notes say sub-category; the method slide gives A365's levels once; summed sessions read 'up to N' (Rules 6, 54, v0.20)",
   _hg.returncode == 0 and _htx.count("domain > category > sub-category > use case") == 1 and not _LV.findall(_htx.replace("sub-category > use case", ""))
   and "Each sub-category moves one KPI" in _htx and re.search(r"up to [\d,]+ sessions \(rows added up; one session can count in more than one sub-category\)", _htx),
   (_hg.returncode, _hg.stdout[-200:], _LV.findall(_htx.replace("sub-category > use case", ""))[:3]))
_ld = tempfile.mkdtemp(); _lx = os.path.join(_ld, "libwords_2026-11-11_to_2026-12-10.csv")
with open(_lx, "w") as _f:
    _f.write("Sessions,Assisted hours (modeled),Billed cost attributed (USD),Distinct users,Domain,Category,Sub-category\n"
             '140,160.0,120.5,14,"Data, Analytics & AI",Machine Learning & AI,AI Strategy & Use Cases\n'
             "120,110.0,98.2,12,Software & Application Engineering,Developer Relations & Experience,Developer Documentation & Tutorials\n"
             "60,52.0,48.1,8,Software & Application Engineering,Developer Relations & Experience,Developer Advocacy & Evangelism\n")
json.dump({"industry": "technology", "session_date": "2026-12-22", "labor_rate": 75, "labor_rate_source": "default", "recapture": 0.7, "recapture_source": "default", "path": "kpi",
           "priorities": [{"sub_category": "AI Strategy & Use Cases", "kpi": {"rank": 1, "answer": "AI use cases assessed"}, "time_share": {"answer": "About a day a week", "value": 0.2},
                           "slots": {"effort": {"answer": "4 to 8 hours", "value": 6, "unit": "hours per use case assessment"}, "volume": {"answer": "Under 1 a month", "value": 0.5, "unit": "count per month", "per": "person"}},
                           "headline": "level", "words": {"label": "AI strategy", "short": "AI strategy", "use": "AI use case assessment", "kpi": "AI use cases assessed", "objective": "delivering the highest-value AI use cases",
                                                          "work": "AI use case assessment", "work_short": "assessment", "item": "use case assessment", "items": "use case assessments", "kpi_items": "AI use cases assessed",
                                                          "summary": "AI use cases assessed", "count_label": "use case assessments", "queue": "AI use case ideas waiting", "goes_to": "AI use case ideas waiting"}}]},
          open(os.path.join(_ld, "answers.json"), "w"))
_lp = subprocess.run(["python3", f"{SK}/scripts/prepare_export.py", _lx, "--out", _ld], capture_output=True, text=True)
_lg = subprocess.run(["python3", f"{SK}/scripts/generate_case.py", "--export", os.path.join(_ld, "export.csv"), "--answers", os.path.join(_ld, "answers.json"), "--out", os.path.join(_ld, "out")], capture_output=True, text=True)
_lops = [o for f in sorted(glob.glob(os.path.join(_ld, "out", "b*.json"))) for o in json.load(open(f))]
ok("Library wording that names the work ('AI use cases assessed', 'top use cases') builds and stays as written (Rule 54, v0.20)",
   _lp.returncode == 0 and _lg.returncode == 0 and "lint: 0 blocking" in _lg.stdout and "AI use cases assessed" in json.dumps(_lops), (_lg.returncode, _lg.stdout[-300:]))
# v0.21: three sub-categories never run off the inputs slide; a fourth is held out (Rule 45)
import csv as _csv
_lib3 = list(_csv.DictReader(open(f"{SK}/data/cowork_kpi_question_library.csv")))
def _round_in(band):
    xs = [float(x) for x in re.findall(r"[\d.]+", band)[:2]]
    if len(xs) < 2: return xs[0] if xs else 1.0
    m = (xs[0] + xs[1]) / 2
    return m if m * 2 == int(m * 2) and not (m != int(m) and m < 2) else xs[1]
_heavy = sorted([r for r in _lib3 if r["lens"] == "More" and all(r[f"q{i}_slot"] for i in (1, 2, 3))],
                key=lambda r: -(len(r["sub_category"]) + 2 * len(r["items"])))
_hs, _seen = [], set()
for r in _heavy:
    if r["sub_category"] not in _seen: _hs.append(r); _seen.add(r["sub_category"])
    if len(_hs) == 4: break
_td = tempfile.mkdtemp(); _tx = os.path.join(_td, "heavy_2026-11-11_to_2026-12-10.csv")
with open(_tx, "w", newline="") as _f:
    _w = _csv.writer(_f); _w.writerow(["Sessions", "Assisted hours (modeled)", "Billed cost attributed (USD)", "Distinct users", "Domain", "Category", "Sub-category"])
    for _k, (r, _u) in enumerate(zip(_hs, (60, 45, 38, 30))): _w.writerow([400 - 50 * _k, 900.0 - 150 * _k, 700.0 - 120 * _k, _u, r["domain"], r["category"], r["sub_category"]])
def _prio(r):
    sl = {}
    for i in (1, 2, 3):
        nm, band, unit = r[f"q{i}_slot"], r[f"q{i}_bands"].split("|")[2].strip(), r[f"q{i}_unit"]
        sl[nm] = dict(answer=f"{band} {unit}", value=_round_in(band), unit=unit, **({"per": "person"} if nm == "volume" else {}))
    return {"sub_category": r["sub_category"], "kpi": {"rank": int(r["kpi_rank"]), "answer": r["kpi"]},
            "time_share": {"answer": "About two days a week", "value": 0.4}, "slots": sl}
_tp = subprocess.run(["python3", f"{SK}/scripts/prepare_export.py", _tx, "--out", _td], capture_output=True, text=True)
_three = []
for _nm, _pr in (("heavy", [_prio(r) for r in _hs[:3]]), ("four", [_prio(r) for r in (_hs[3], _hs[0], _hs[1], _hs[2])])):
    json.dump({"industry": "test", "session_date": "2026-12-22", "labor_rate": 75, "labor_rate_source": "default", "recapture": 0.7,
               "recapture_source": "default", "path": "kpi", "priorities": _pr}, open(os.path.join(_td, f"{_nm}.json"), "w"))
    _g = subprocess.run(["python3", f"{SK}/scripts/generate_case.py", "--export", os.path.join(_td, "export.csv"), "--answers", os.path.join(_td, f"{_nm}.json"),
                         "--out", os.path.join(_td, _nm)], capture_output=True, text=True)
    _m = json.load(open(os.path.join(_td, _nm, "manifest.json"))) if _g.returncode == 0 else {}
    _ops = [o for f in sorted(glob.glob(os.path.join(_td, _nm, "b*.json"))) for o in json.load(open(f))]
    _s4 = [o for o in _ops if o.get("slide") == 3]
    _src4 = [o.get("text") or "" for o in _s4 if o.get("y") == 6150000]
    _n4 = next((o["text"] for o in _s4 if o.get("op") == "set_notes"), "")
    _three.append((_nm, _g, _m, _src4, _n4))
_bad = [(n, g.returncode, [l for l in (g.stdout + g.stderr).splitlines() if "runs off" in l or "runs to" in l or "does not fit" in l][:2]) for n, g, m, s4, n4 in _three
        if g.returncode or not m.get("inputs_layout", {}).get("grouped") or m["inputs_layout"]["size"] < 12]
_notes_ok = all((m["inputs_layout"]["in_notes"] == 0) or (s4 and "in the speaker notes for space" in s4[0] and "Kept off the table for space" in n4)
                for n, g, m, s4, n4 in _three if m)
ok("Three sub-categories with every input answered and long answers fit the inputs slide at 12pt or more, grouped one KPI row per sub-category; anything moved to the notes is said on the slide (Rule 45, v0.21)",
   _tp.returncode == 0 and not _bad and _notes_ok, (_tp.stderr[-200:], _bad))
_fg, _fm = _three[1][1], _three[1][2]
ok("A fourth sub-category is held out: the case keeps the 3 with the highest Cowork cost and says so (v0.21)",
   _fg.returncode == 0 and "Held to 3 sub-categories" in _fg.stdout and sum(1 for x in _fm.get("slides", []) if x["role"] == "kpi") == 3
   and _hs[3]["sub_category"] not in [x["title"] for x in _fm.get("slides", []) if x["role"] == "kpi"][0], (_fg.returncode, _fg.stdout[-300:]))
ok("Expectations up front: the export request and the first card both give the 3 steps and about 8 minutes (Rule 48)",
   "It takes about 8 minutes in 3 steps: choose sub-categories and KPIs, answer about 6 quick questions," in S and "Expectations come first" in C and "Your Cowork business case: 3 steps, about 8 minutes" in I)
ok("Progress squares: one per block (choose, each sub-category, settings); no 'Step N of 3' in questions; none on the deck reply (Rule 48)",
   all(q.startswith("■□□□ ") for q in [q["question"] for q in _pk + _q + _kq]) and all(q.startswith("■□□□□ ") for q in [q["question"] for q in _p3.get("kpi_card", [])])
   and [x["label"] for x in _yp.get("sub_categories", [])] == [f"■■□□ {_uc[0]['sub_category']}:", f"■■■□ {_uc[1]['sub_category']}:"] and _yp.get("settings") == "■■■■ Last one:"
   and _pj["progress"]["skip_kpis"]["settings"] == "■■ Last one:"
   and [x["label"][:5] for x in _p3.get("progress", {}).get("sub_categories", [])] == ["■■□□□", "■■■□□", "■■■■□"] and _p3["progress"]["settings"] == "■■■■■ Last one:"
   and not any("Step " in q and " of 3" in q for q in _allq) and "Your deck is ready." in S and "Step 3 of 3: your deck is ready" not in S and "| Progress check |" in C,
   (_yp, _p3.get("progress")))
ok("Constitution: Rule 53 rolls up to Category, then Domain, never 'function'", "**Rule 53." in C and "Category first, then Domain" in C and "never called functions, teams or departments" in C and "| Grouping check |" in C)
ok("prepare_export: --kpi-card reads the tap list's answers", _ka.returncode == 0 and [c["letter"] for c in json.loads(_ka.stdout)["chosen"]] == ["A", "C", "D"], _ka.stdout[:200])
ok("SKILL: no typed-letter options left", "A. $60" not in S)
ok("Session guide: opening is the Step 1 of 3 table card, no 'What I'll ask'", "Step 1 of 3" in I and "of 4" not in I and "What I'll ask" not in I)
ok("SKILL: share question offered with options (50/70/85/100)", "50%, 70% Recommended, 85%, 100%" in S)
ok("SKILL: verify deck before reporting, retry once, fallback summary (Rule 50)", "--deck" in S and "summary.md" in S and "retry once" in S)
ok("Constitution: Rules 48-50 present", all(f"**Rule {n}." in C for n in (48, 49, 50)))
import csv as _csv
_lib = list(_csv.DictReader(open(f"{SK}/data/cowork_kpi_question_library.csv")))
_vq = [(r[f"q{i}_question"], r[f"q{i}_ask_as"]) for r in _lib for i in (1, 2, 3) if r[f"q{i}_slot"] == "volume"]
_vbad = [q for q, a in _vq if not ((a == "per person" and q.startswith("On average") and "one person" in q) or
                                   (a == "team" and q.startswith("In a typical") and "the team" in q and "in total" in q)) or "personally" in q]
ok("Library: every volume question asks one person's average, or the team's total for shared work (Rule 47)", _vq and not _vbad, _vbad[:3])
_sh = [r for r in _lib if r["lens"] == "More" and len({r[f"q{i}_ask_as"] for i in (1, 2, 3) if r[f"q{i}_slot"] in ("effort", "volume")}) != 1]
ok("Library: a count's effort and volume questions are both per person or both team (shared work, Rule 47)", not _sh, [(r["sub_category"], r["kpi"]) for r in _sh[:3]])
ok("Constitution: Rule 47 present", "**Rule 47." in C and "| Volume check |" in C)
_long = [q for r in _lib for i in (1, 2, 3) for q in [r[f"q{i}_question"]] if q and len(q.split()) > 20]
ok("Library: no question over 20 words (Rule 48)", not _long, _long[:3])
ok("Constitution: Rule 46 present (outcomes hedged, nothing labelled stated)", "**Rule 46." in C and "| Outcome check |" in C)
ok("Session text: no 'objective'/'yours' claim in opening or recap", "→ objective" not in S and "(yours)" not in I and "Stated by you" not in I)
ok("SKILL: 'What I'll ask' removed from opening", "What I'll ask" not in step2 and "How the pieces connect" not in step2)
ok("Constitution: Rule 45 present", "**Rule 45." in C)
ok("Constitution: Rule 35 rewritten for stacked rows", "one chain per priority sub-category, stacked" in C)
ok("Constitution: change check in Part 6", "| Change check |" in C)
ok("CHANGELOG: v0.4 entry", "## v0.4" in L)
ok("Deck page list (rules file, Part 9) updated (intro + summary)", "one chain per priority sub-category, stacked" in D and "No takeaway band" in D)

# ---------- generator runs
cases = [("HR (3 KPIs: faster, more, faster)", f"{SK}/examples/example_export_hr_2026-11-11_to_2026-12-10.csv", f"{SK}/examples/answers_example_hr.json"),
         ("Sales (1 KPI)", f"{SK}/examples/example_export_sales_2026-11-11_to_2026-12-10.csv", f"{SK}/examples/answers_example_sales.json")]
for nm, ex, an in cases:
    out = os.path.join(tempfile.gettempdir(), f"cbc_verify_{nm.split()[0]}")
    r = subprocess.run(["python3", f"{SK}/scripts/generate_case.py", "--export", ex, "--answers", an, "--out", out], capture_output=True, text=True)
    ok(f"{nm}: builds with Rule 45 check passing", r.returncode == 0, r.stdout[-300:] if r.returncode else "")
    if r.returncode: continue
    ops = [o for f in sorted(glob.glob(f"{out}/b*.json")) for o in json.load(open(f))]
    sl = lambda i: [o for o in ops if o.get("slide") == i]
    txt = lambda o: o.get("text") or " ".join(p["text"] for p in o.get("paragraphs", []))
    # slide 2 intro
    intro = sl(1); acc = [o for o in intro if o.get("op") == "add_shape" and o.get("fill") == "C46A00"]
    para = [txt(o) for o in intro if o.get("op") == "add_text_box" and txt(o).startswith(("Each row", "The row below"))]
    ok(f"{nm}: p2 one stacked row per KPI with signed move", len(acc) >= 1 and all(o["paragraphs"][0]["text"][0] in "+\u2212" or o["paragraphs"][0]["text"].startswith("Less than one") for o in acc), [o["paragraphs"][0]["text"] for o in acc])
    heads = [o["paragraphs"][0]["text"] for o in intro if o.get("paragraphs")]
    ok(f"{nm}: p2 last column is CAN LEAD TO (no OBJECTIVE)", "CAN LEAD TO" in heads and "OBJECTIVE" not in heads)
    alltxt = " ".join(txt(o) for o in ops if o.get("op") in ("add_text_box", "add_shape"))
    ok(f"{nm}: no 'X · Y' labels or 'stated by the group' on any slide", " · " not in alltxt and "stated by the group" not in alltxt.lower())
    ok(f"{nm}: no 'put to use' on any slide (Rule 48)", "put to use" not in alltxt.lower())
    _man = json.load(open(f"{out}/manifest.json")); _pn = next(x["n"] for x in _man["slides"] if x["key"] == "plan")
    pl = [txt(o) for o in sl(_pn - 1)]
    ok(f"{nm}: plan slide is a First 30 days checklist (Rule 49)", any("FIRST 30 DAYS" in t for t in pl) and any("Name owners" in t for t in pl) and any("Re-run" in t for t in pl))
    ok(f"{nm}: fallback summary written (Rule 50)", os.path.exists(f"{out}/summary.md") and "Cost:" in open(f"{out}/summary.md").read())
    ok(f"{nm}: p2 paragraph is two sentences", para and para[0].count(". ") == 1, para[:1])
    # slide 3 summary
    summ = sl(2)
    tiles = [o["paragraphs"][0]["text"] for o in summ if o.get("op") == "add_shape" and o.get("paragraphs") and o["paragraphs"][0].get("sizePt", 0) >= 24]
    ok(f"{nm}: p3 tiles in delta terms", all(t[0] in "+\u2212$<" for t in tiles), tiles)
    ok(f"{nm}: p3 no blue takeaway band", not any(o.get("fill") == "0B1F3A" and txt(o).startswith("The share of freed time") for o in summ))
    finds = [txt(o) for o in summ if o.get("op") == "add_text_box" and o.get("sizePt") in (13, 14) and o.get("x") == 957200]
    ok(f"{nm}: p3 <=2 KPI explanations + cost bullet", 2 <= len(finds) <= 3 and finds[-1].startswith("Cost:"), [f[:50] for f in finds])
    title3 = [txt(o) for o in summ if o.get("fontFamily") == "Georgia"]
    ok(f"{nm}: p3 title states change", title3 and re.search(r"\b(cut|add|lift|bring)\b.*\d", title3[0]), title3[:1])
    # slide 4 inputs
    inp = sl(3); t4 = [txt(o) for o in inp if o.get("fontFamily") == "Georgia"]
    _ux = next((o.get("x") for o in inp if o.get("op") == "add_text_box" and txt(o) == "Used for"), None)
    used = [txt(o) for o in inp if o.get("op") == "add_text_box" and o.get("x") == _ux and txt(o) != "Used for"]
    _lay = json.load(open(f"{out}/manifest.json")).get("inputs_layout", {})
    if _lay.get("grouped"):   # three sub-categories: each KPI row says its slide; the inputs under it say their job
        _kp = [u for u in used if u.startswith("Slide ")]
        ok(f"{nm}: p4 grouped: one KPI row per sub-category names its slide", len(_kp) == len([x for x in _man["slides"] if x["role"] == "kpi"]), _kp)
        used = _kp
    ok(f"{nm}: p4 explicit title", t4 and t4[0].startswith("Your ") and "inputs set" in t4[0], t4[:1])
    if nm.startswith("HR"):
        ok(f"{nm}: p4 per-person volume shows the multiplication", any(re.search(r"\d+ x 22 people = \d+", u) for u in [txt(o) for o in inp]))
    ok(f"{nm}: p4 Used for = 'Slide N: purpose'", used and all(re.match(r"Slide \d+: \w", u) for u in used), used[:3])
    # KPI slides baseline grey
    m = json.load(open(f"{out}/manifest.json")) if os.path.exists(f"{out}/manifest.json") else {}
    grey = [o for o in ops if o.get("op") == "add_shape" and o.get("fill") == "C2C7CF"]
    ok(f"{nm}: KPI charts show grey no-Cowork bar", len(grey) >= 1, f"{len(grey)} grey bars")
for n, c, d in res: print(("PASS " if c else "FAIL ") + n + ("" if c else f"  -> {d}"))
print(f"\n{sum(c for _, c, _ in res)}/{len(res)} passed"); sys.exit(0 if all(c for _, c, _ in res) else 1)
