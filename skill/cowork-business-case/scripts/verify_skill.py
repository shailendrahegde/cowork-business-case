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
ok("SKILL: version 0.15", 'version: "0.15"' in S and "Version 0.15" in S)
_ex = f"{SK}/examples/example_export_hr_2026-11-11_to_2026-12-10.csv"
_pe = subprocess.run(["python3", f"{SK}/scripts/prepare_export.py", _ex, "--out", tempfile.mkdtemp()], capture_output=True, text=True)
_pj = json.loads(_pe.stdout) if _pe.returncode == 0 else {}
_card, _q, _tm = _pj.get("step1_card", {}), _pj.get("step1_question", []), _pj.get("use_case_table_md", "")
_ct = json.dumps(_card)
_uc = _pj.get("use_cases", [])
ok("prepare_export: Step 1 table card names the top two, step and time, KPI column, every row lettered (Rule 51)",
   _card.get("type") == "AdaptiveCard" and _card.get("body") and _uc and f"most for {_uc[0]['sub_category']} and {_uc[1]['sub_category']}" in _card["body"][3]["text"]
   and _ct.count('"ProgressBar"') == 3 and all(x in _ct for x in ("1  Choose use cases and KPIs", "2  A few quick questions", "3  Your deck"))
   and _card["body"][0]["text"] == "Your Cowork business case: 3 steps, about 8 minutes" and _card["body"][1]["text"].startswith("You'll get a deck that links")
   and _card["body"][2]["columns"][0]["items"][0]["value"] == 100 and _card["body"][2]["columns"][1]["items"][0]["value"] == 0 and _card["body"][3].get("separator") is True and "KPI it would track" in _ct and "3 KPIs to choose from" in _ct
   and all(f'"text": "{u["letter"]}"' in _ct for u in _uc) and sum(1 for x in _card["body"] if x.get("type") == "Container" and x.get("style") == "accent") == 1, _ct[:200])
ok("prepare_export: Step 1 question has the four choices, no list inside (Rules 51-52)",
   len(_q) == 1 and _q[0]["header"] == "Step 1 of 3" and _q[0]["question"].startswith("■□□□ Build the case on ") and [o["label"] for o in _q[0]["options"]] == ["Yes, use A and B", "Change a KPI", "Pick other use cases", "Skip KPIs"] and _q[0]["options"][-1]["description"] == "Stay with assisted hours for now"
   and len(_q[0]["question"].split(": ", 1)[-1].split()) <= 15 and _uc[2]["sub_category"] not in _q[0]["question"], _q)
_kc = subprocess.run(["python3", f"{SK}/scripts/prepare_export.py", _ex, "--out", tempfile.mkdtemp(), "--kpi-card", "C", "d"], capture_output=True, text=True)
_kq = json.loads(_kc.stdout).get("kpi_card", []) if _kc.returncode == 0 else []
ok("prepare_export: KPI card for typed letters, suggested KPI first, three each, no added 'other' option (Rule 52)",
   len(_kq) == 2 and all(len(q["options"]) == 3 and q["options"][0]["label"].endswith("(suggested)") and not any(o["label"].endswith("(suggested)") for o in q["options"][1:]) for q in _kq)
   and "own_kpi" not in json.loads(_kc.stdout)
   and _kq[0]["header"] == "KPI for C" and _kq[1]["header"] == "KPI for D" and all(q["question"].startswith("■□□□ Which KPI should ") for q in _kq), _kq[:1])
ok("prepare_export: plain-text fallback table with one-word reply", "| Use case | Cowork cost | KPI it would track |" in _tm and "Reply **yes**" in _tm and "**C D**" in _tm)
ok("SKILL: table card and question in one turn, fallback if the card fails (Rule 51)", "`render_ui` with `step1_card`" in S and "`step1_question`" in S and "If `render_ui` fails, send `use_case_table_md`" in S)
ok("Constitution: Rule 51 table card with the question under it", "**Rule 51." in C and "Never list use cases inside a question card" in C and "stays on screen above the question card" in C)
ok("Constitution: Rule 52 two kinds of change, use case then KPI", "**Rule 52." in C and "| Choice check |" in C)
ok("SKILL: three steps, settings last (Rule 48)", "Step 1 of 3" in S and "Step 2 of 3" in S and "Step 3 of 3" in S and "Settings come last" in S and "Use standard settings" in S and "of 4" not in S)
ok("SKILL: KPI-only change goes straight to KPIs; use-case change is a tap list, then always the KPI card (Rule 52)", "--kpi-card A B" in S and "`pick_card`" in S and "--within" in S and "Type up to 3 letters" not in S and "**always** run `--kpi-card`" in S)
_pk = _pj.get("pick_card", []) if _pj.get("pick_level") == "use_case" else []
_pl = [o["label"] for q in _pk for o in q["options"]]
ok("prepare_export: use-case tap list = every row once, multi-select pages of 2-10 (Rule 52)",
   _pk and all(q.get("multiSelect") is True and 2 <= len(q["options"]) <= 15 for q in _pk) and len(_pk) == 1
   and _pl == [f"{u['letter']}: {u['sub_category']}" for u in _uc[:15]] and all(o["description"].startswith("$") for q in _pk for o in q["options"]), _pk[:1])
_ka = subprocess.run(["python3", f"{SK}/scripts/prepare_export.py", _ex, "--out", tempfile.mkdtemp(), "--kpi-card", "\n".join(_pl[i] for i in (0, 2, 3))], capture_output=True, text=True)
# Rule 53: a large export (HR + Sales examples together: 22 use cases, 2 domains) is grouped by Domain
import csv as _c2
_bd = tempfile.mkdtemp(); _bx = os.path.join(_bd, "combined_2026-11-11_to_2026-12-10.csv")
_rows = [r for f in (_ex, f"{SK}/examples/example_export_sales_2026-11-11_to_2026-12-10.csv") for r in _c2.DictReader(open(f, encoding="utf-8-sig"))]
with open(_bx, "w", newline="") as _f: _w = _c2.DictWriter(_f, list(_rows[0].keys())); _w.writeheader(); _w.writerows(_rows)
_bj = json.loads(subprocess.run(["python3", f"{SK}/scripts/prepare_export.py", _bx, "--out", _bd], capture_output=True, text=True).stdout or "{}")
_bc = json.dumps(_bj.get("step1_card", {})); _doms = sorted({u["domain"] for u in _bj.get("use_cases", [])})
ok("Large export: first card keeps the suggested two, then lists domains, not every use case (Rule 53)",
   _bj.get("large_export") is True and _bj.get("pick_level") == "domain" and f"use cases in {len(_doms)} domains" in _bc and "Largest:" in _bc
   and sum(f'"text": "{u["sub_category"]}"' in _bc for u in _bj["use_cases"]) == 2 and [o["label"] for o in _bj["step1_question"][0]["options"]][0] == "Yes, use A and B", _bc[:200])
ok("Large export: domain tap list, then use cases by name with no letters, then numbered KPI card (Rule 53)",
   sorted(o["label"] for q in _bj.get("pick_card", []) for o in q["options"]) == _doms and all(q.get("multiSelect") for q in _bj["pick_card"]), _bj.get("pick_card"))
_wd = json.loads(subprocess.run(["python3", f"{SK}/scripts/prepare_export.py", _bx, "--out", _bd, "--within", _bj["pick_card"][0]["options"][0]["label"], "--level", "domain"], capture_output=True, text=True).stdout or "{}")
_wl = [o["label"] for q in _wd.get("card", []) for o in q["options"]]
_wk = json.loads(subprocess.run(["python3", f"{SK}/scripts/prepare_export.py", _bx, "--out", _bd, "--kpi-card", "\n".join(_wl[2:4])], capture_output=True, text=True).stdout or "{}")
ok("Large export: --within lists that domain's use cases; --kpi-card reads names", _wd.get("level") == "use_case" and _wl and not any(":" in l[:3] for l in _wl)
   and [q["header"] for q in _wk.get("kpi_card", [])] == ["KPI 1", "KPI 2"], (_wd.get("level"), _wl[:3], _wk.get("kpi_card", [])[:1]))
# no grouping when the groups would not halve the list: same 22 use cases, each in its own domain and category
_nd = tempfile.mkdtemp(); _nx = os.path.join(_nd, "spread_2026-11-11_to_2026-12-10.csv")
with open(_nx, "w", newline="") as _f:
    _w = _c2.DictWriter(_f, list(_rows[0].keys())); _w.writeheader()
    [_w.writerow(dict(r, Domain=f"Domain {i}", Category=f"Category {i}") if r["Category"] != "Other" else r) for i, r in enumerate(_rows)]
_nj = json.loads(subprocess.run(["python3", f"{SK}/scripts/prepare_export.py", _nx, "--out", _nd], capture_output=True, text=True).stdout or "{}")
ok("No grouping at 20 or fewer use cases, or when domains and categories would not halve the list (Rule 53)",
   _pj.get("large_export") is False and _nj.get("large_export") is False and _nj.get("pick_level") == "use_case"
   and len([o for q in _nj.get("pick_card", []) for o in q["options"]]) == 15 and len(_nj.get("pick_card", [])) == 1 and "more use cases with lower cost" in json.dumps(_nj.get("step1_card")),
   (_pj.get("large_export"), _nj.get("large_export"), _nj.get("pick_level")))
_cd = tempfile.mkdtemp(); _cx = os.path.join(_cd, "onedomain_2026-11-11_to_2026-12-10.csv")
_ls = sorted({(r["domain"], r["category"], r["sub_category"]) for r in _c2.DictReader(open(f"{SK}/data/cowork_kpi_question_library.csv")) if r["domain"] == "Banking, Insurance & Financial Services"})
with open(_cx, "w", newline="") as _f:
    _w = _c2.writer(_f); _w.writerow(["Sessions", "Assisted hours (modeled)", "Billed cost attributed (USD)", "Distinct users", "Domain", "Category", "Sub-category"])
    [_w.writerow([20 + i, 30 + 7 * i, 25 + (i * 37) % 400, 3 + i % 9, d, c, sc]) for i, (d, c, sc) in enumerate(_ls)]
_cj = json.loads(subprocess.run(["python3", f"{SK}/scripts/prepare_export.py", _cx, "--out", _cd], capture_output=True, text=True).stdout or "{}")
_cc = _cj.get("pick_card", []); _c1 = _cc[0]["options"][0]["label"] if _cc else ""
_cw = json.loads(subprocess.run(["python3", f"{SK}/scripts/prepare_export.py", _cx, "--out", _cd, "--within", _c1, "--level", "category"], capture_output=True, text=True).stdout or "{}")
ok("Large export: rolled up to Category first, then its use cases (Rule 53)",
   _cj.get("large_export") is True and _cj.get("pick_level") == "category" and f"{len(_ls)} use cases in 11 categories" in json.dumps(_cj.get("step1_card"))
   and "■□□□ Which categories should the case cover?" in _cc[0]["question"] and _cw.get("level") == "use_case"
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
   [round(u["cost"], 2) for u in _j1.get("use_cases", [])] == [round(u["cost"], 2) for u in _uc] and not any("$" in r["Billed cost attributed (USD)"] for r in _cl)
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
ok("Expectations up front: the export request and the first card both give the 3 steps and about 8 minutes (Rule 48)",
   "It takes about 8 minutes in 3 steps: choose use cases and KPIs, answer about 6 quick questions," in S and "Expectations come first" in C and "Your Cowork business case: 3 steps, about 8 minutes" in I)
ok("Progress squares: one per block (choose, each use case, settings); no 'Step N of 3' in questions; none on the deck reply (Rule 48)",
   all(q.startswith("■□□□ ") for q in [q["question"] for q in _pk + _q + _kq]) and all(q.startswith("■□□□□ ") for q in [q["question"] for q in _p3.get("kpi_card", [])])
   and [x["label"] for x in _yp.get("use_cases", [])] == [f"■■□□ {_uc[0]['sub_category']}:", f"■■■□ {_uc[1]['sub_category']}:"] and _yp.get("settings") == "■■■■ Last one:"
   and _pj["progress"]["skip_kpis"]["settings"] == "■■ Last one:"
   and [x["label"][:5] for x in _p3.get("progress", {}).get("use_cases", [])] == ["■■□□□", "■■■□□", "■■■■□"] and _p3["progress"]["settings"] == "■■■■■ Last one:"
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
ok("Library: every volume question asks an average per person (Rule 47)", _vq and all(a == "per person" and q.startswith("On average") and "personally" not in q for q, a in _vq), f"{sum(not q.startswith('On average') for q, _ in _vq)} not reworded")
ok("Constitution: Rule 47 present", "**Rule 47." in C and "| Volume check |" in C)
_long = [q for r in _lib for i in (1, 2, 3) for q in [r[f"q{i}_question"]] if q and len(q.split()) > 20]
ok("Library: no question over 20 words (Rule 48)", not _long, _long[:3])
ok("Constitution: Rule 46 present (outcomes hedged, nothing labelled stated)", "**Rule 46." in C and "| Outcome check |" in C)
ok("Session text: no 'objective'/'yours' claim in opening or recap", "→ objective" not in S and "(yours)" not in I and "Stated by you" not in I)
ok("SKILL: 'What I'll ask' removed from opening", "What I'll ask" not in step2 and "How the pieces connect" not in step2)
ok("Constitution: Rule 45 present", "**Rule 45." in C)
ok("Constitution: Rule 35 rewritten for stacked rows", "one chain per priority use case, stacked" in C)
ok("Constitution: change check in Part 6", "| Change check |" in C)
ok("CHANGELOG: v0.4 entry", "## v0.4" in L)
ok("Deck page list (rules file, Part 9) updated (intro + summary)", "one chain per priority use case, stacked" in D and "No takeaway band" in D)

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
    used = [txt(o) for o in inp if o.get("op") == "add_text_box" and o.get("x") == 8257200 and txt(o) != "Used for"]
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
