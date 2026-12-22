#!/usr/bin/env python3
"""Read a Cowork usage export (.xlsx or .csv), normalise it, and print the session summary.

    python3 prepare_export.py <export.xlsx|csv> --out <dir> --ending 2026-12-15 [--industry name]   (--ending: the user's local date)
    python3 prepare_export.py <export.xlsx|csv> --out <dir> --period 2026-11-16 2026-12-15   (only for dates the user gave)
    python3 prepare_export.py <export.xlsx|csv> --out <dir> --kpi-card C D   (letters, names or the pick card's answers)
    python3 prepare_export.py <export.xlsx|csv> --out <dir> --within "<names picked>" --level domain   (large exports)
    python3 prepare_export.py <a365_pull.json> --out <dir> --period 2026-11-19 2026-12-18 --pulled 2026-12-18   (second path)

The period is never asked. Dates the user gave (--period) come first, then dates in the file name or the
export; otherwise it is the 30 days ending --ending (default today), the window the A365 Business Analytics
prompt asks for, marked "assumed".

Writes <dir>/export.csv, <dir>/period.json and, when the export has totals, <dir>/period_totals.csv, in the
shape generate_case.py reads (follow-up calls write nothing), and prints JSON: period, totals, every sub-category sorted by cost with its three library KPIs,
the Step 1 table card (`step1_card`, for render_ui), the Step 1 question (`step1_question`, for
AskUserQuestion), the tap list for "Pick other sub-categories" (`pick_card`, at the level in `pick_level`)
and a plain-text fallback table (`sub_category_table_md`).
Second path (SKILL.md, Step 1): a .json export is an A365 Analytics run_query result, saved exactly as returned.
The table is found whatever wraps it (a list of rows, columns and rows, or text holding JSON, a markdown table
or CSV), its fields are matched to the export prompt's seven columns by name, and it is then read like any
export. --map "Sessions=<field>" places a field it cannot match. Cost must be in US dollars; credits are a
separate unit and stop the run. --pulled <date> marks the source, so the deck's notes say the table was
pulled from A365 Analytics and when.
An export with more than 15 sub-categories is rolled up to its own Category column, or Domain if that does not
solve it (Rule 53).
With --kpi-card it prints only the KPI card for the named rows (Rule 52).
"""
import argparse, csv, datetime, io, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(HERE, "..", "data", "cowork_kpi_question_library.csv")
COLS = {"sessions": "Sessions", "assisted hours": "Assisted hours (modeled)", "billed cost": "Billed cost attributed (USD)",
        "cost": "Billed cost attributed (USD)", "distinct users": "Distinct users", "users": "Distinct users",
        "domain": "Domain", "category": "Category", "sub-category": "Sub-category", "subcategory": "Sub-category"}
MONTHS = {m: i for i, m in enumerate(["january","february","march","april","may","june","july","august","september","october","november","december"], 1)}

def canon(h):
    h = (h or "").strip().lower()
    for k, v in COLS.items():
        if h.startswith(k): return v
    return None

def parse_period(text):
    m = re.search(r"(\d{4}-\d{2}-\d{2})\D+(\d{4}-\d{2}-\d{2})", text or "")
    if m: return m.group(1), m.group(2)
    m = re.search(r"(\d{1,2})\s+([A-Za-z]+)\s*(\d{4})?\s*[–-]\s*(\d{1,2})\s+([A-Za-z]+)\s+(\d{4})", text or "")
    if m:
        y1 = int(m.group(3) or m.group(6)); y2 = int(m.group(6))
        a = datetime.date(y1, MONTHS[m.group(2).lower()], int(m.group(1))); b = datetime.date(y2, MONTHS[m.group(5).lower()], int(m.group(4)))
        if a > b: a = a.replace(year=a.year - 1)
        return a.isoformat(), b.isoformat()
    return None

# ---------- second path: a table pulled from A365 Analytics (run_query), saved exactly as returned
WANT = ["Sessions", "Assisted hours (modeled)", "Billed cost attributed (USD)", "Distinct users", "Domain", "Category", "Sub-category"]
NEED = ["Sessions", "Assisted hours (modeled)", "Billed cost attributed (USD)", "Distinct users", "Sub-category"]

def pull_canon(name):   # an A365 field name -> the export prompt's column ("SessionCount" -> "Sessions")
    s = re.sub(r"([a-z])([A-Z])", r"\1 \2", str(name or ""))
    s = re.sub(r"[_\-./]+", " ", s).lower()
    if "sub" in s and "categor" in s: return "Sub-category"
    if "categor" in s: return "Category"
    if "domain" in s: return "Domain"
    if "credit" in s: return None            # credits are a separate unit from US dollars; never converted
    if "cost" in s or "spend" in s: return "Billed cost attributed (USD)"
    if "assist" in s and "hour" in s: return "Assisted hours (modeled)"
    if "session" in s: return "Sessions"
    if "user" in s: return "Distinct users"
    return None

def pull_table(obj):   # the rows in a run_query result, whatever wraps them
    if isinstance(obj, str):
        t = obj.strip()
        if t[:1] in "[{":
            try: return pull_table(json.loads(t))
            except ValueError: pass
        md = [l.strip() for l in t.splitlines() if l.strip().startswith("|")]
        if len(md) >= 3:
            cells = lambda l: [c.strip() for c in l.strip().strip("|").split("|")]
            return [dict(zip(cells(md[0]), cells(l))) for l in md[1:] if set(l) - set("|-: ")]
        if "\n" in t and "," in t.splitlines()[0]:
            return list(csv.DictReader(io.StringIO(t)))
        return None
    if isinstance(obj, list):
        if obj and all(isinstance(r, dict) for r in obj) and sum(1 for k in obj[0] if pull_canon(k)) >= 2: return obj
        for x in obj:
            r = pull_table(x)
            if r: return r
        return None
    if isinstance(obj, dict):
        cols = next((obj[k] for k in ("columns", "headers", "header", "fields", "schema") if isinstance(obj.get(k), list)), None)
        data = next((obj[k] for k in ("rows", "data", "values", "records", "results") if isinstance(obj.get(k), list)), None)
        if cols and data and all(isinstance(r, (list, tuple)) for r in data):
            names = [(c.get("name") or c.get("columnName") or c.get("displayName") or c.get("id")) if isinstance(c, dict) else c for c in cols]
            return [dict(zip(names, r)) for r in data]
        for v in obj.values():
            r = pull_table(v)
            if r: return r
    return None

def read_pull(path, pairs):
    try: raw = json.load(open(path, encoding="utf-8-sig"))
    except ValueError: raw = open(path, encoding="utf-8-sig").read()
    tbl = pull_table(raw)
    if not tbl: sys.exit("No table found in the A365 pull. Save the run_query result exactly as returned, or ask for the export.")
    fields = list(tbl[0].keys()); fmap = {}
    for pr in pairs or []:
        col, _, fld = pr.partition("="); col = next((w for w in WANT if w.lower() == col.strip().lower()), col.strip())
        if col not in WANT or fld.strip() not in fields: sys.exit(f"--map {pr}: name one of {WANT} and one of the fields returned: {fields}")
        fmap[col] = fld.strip()
    for col in WANT:
        if col in fmap: continue
        cands = [f for f in fields if pull_canon(f) == col and f not in fmap.values()]
        if len(cands) > 1: sys.exit(f"Two fields could be {col}: {', '.join(map(str, cands))}. Pass --map \"{col}=<field>\".")
        if cands: fmap[col] = cands[0]
    miss = [c for c in NEED if c not in fmap]
    if "Billed cost attributed (USD)" in miss and any("credit" in str(f).lower() for f in fields):
        sys.exit("The A365 pull gave cost in credits only. The case needs cost in US dollars, as the export gives it; credits are a separate unit and are not converted. Ask for the export.")
    if miss: sys.exit(f"The A365 pull has no field for: {', '.join(miss)}. Fields returned: {', '.join(map(str, fields))}. "
                      "Pass --map \"<column>=<field>\" if one of them is it; otherwise ask for the export.")
    def n(x):
        try: return float(str(x).replace(",", "").replace("$", ""))
        except ValueError: return -1.0
    rows = [{col: r.get(f) for col, f in fmap.items()} for r in tbl]
    return sorted(rows, key=lambda r: -n(r.get("Sessions"))), fmap   # as the export prompt sorts: sessions, highest first

ap = argparse.ArgumentParser(); ap.add_argument("export"); ap.add_argument("--out", required=True)
ap.add_argument("--industry", default="")
ap.add_argument("--period", nargs=2, metavar=("START", "END"), default=None, help="dates the user gave in passing (YYYY-MM-DD YYYY-MM-DD); never ask for them")
ap.add_argument("--ending", default=None, help="the user's local date (YYYY-MM-DD). With no dates given or in the file, the period is the 30 days ending it")
ap.add_argument("--kpi-card", nargs="*", default=None, help="row letters or names (e.g. C D): print the KPI card for those sub-categories")
ap.add_argument("--within", nargs="*", default=None, help="domain or category names picked on a group card: print the next card (Rule 53)")
ap.add_argument("--level", default=None, choices=["domain", "category"], help="which level the --within names are")
ap.add_argument("--pulled", default=None, help="second path: the date the table was pulled from A365 Analytics (YYYY-MM-DD)")
ap.add_argument("--map", nargs="*", default=None, help='second path: "Export column=field" for a field the script cannot match')
a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
rows, totals, period, notes = [], {}, parse_period(os.path.basename(a.export)), []
pull_fields = None
if a.export.lower().endswith(".json"):   # second path: the table pulled from A365 Analytics
    rows, pull_fields = read_pull(a.export, a.map)
elif a.export.lower().endswith((".xlsx", ".xlsm")):
    import openpyxl
    wb = openpyxl.load_workbook(a.export, data_only=True, read_only=True)
    for ws in wb.worksheets:
        vals = [list(r) for r in ws.iter_rows(values_only=True)]
        for i, r in enumerate(vals):
            heads = [canon(str(x)) if x is not None else None for x in r]
            if "Sub-category" in heads and "Assisted hours (modeled)" in heads:
                for rr in vals[i + 1:]:
                    if not any(x not in (None, "") for x in rr): break
                    rows.append({h: rr[j] for j, h in enumerate(heads) if h})
                break
        for r in vals:
            if not r or r[0] is None: continue
            k = str(r[0]).lower(); v = r[1] if len(r) > 1 else None
            if period is None: period = parse_period(str(r[0]))
            if isinstance(v, (int, float)):
                if "sessions" in k: totals["sessions"] = v
                elif "users" in k: totals["users"] = v
                elif "assisted hours" in k: totals["hours"] = v
                elif "cost" in k: totals["cost"] = v
            elif "note" in k and v: notes.append(str(v))
else:
    with open(a.export, newline="", encoding="utf-8-sig") as f:
        for r in csv.DictReader(f): rows.append({canon(k): v for k, v in r.items() if canon(k)})
if not rows: sys.exit("No sub-category table found: the export needs Sub-category and Assisted hours columns.")
period_source = ("file name" if parse_period(os.path.basename(a.export)) else "export") if period else None
try:
    if a.period:   # dates the user mentioned in passing
        d0, d1 = (datetime.date.fromisoformat(x) for x in a.period)
        if d0 > d1: sys.exit("The period must start on or before the day it ends.")
        period, period_source = (d0.isoformat(), d1.isoformat()), "given"
    elif not period:   # never asked: the A365 prompt exports the last 30 days, ending the day it runs
        d1 = datetime.date.fromisoformat(a.ending) if a.ending else datetime.date.today()
        period, period_source = ((d1 - datetime.timedelta(days=29)).isoformat(), d1.isoformat()), "assumed"
    if a.pulled:   # second path: the table came from A365 Analytics on this date
        datetime.date.fromisoformat(a.pulled); period_source = "a365 pull"
except ValueError: sys.exit("Dates must be YYYY-MM-DD.")
NUMCOLS = ("Sessions", "Assisted hours (modeled)", "Billed cost attributed (USD)", "Distinct users")
def clean(x):   # "$1,234.50" -> "1234.50"; None or "" -> ""; anything else unreadable -> None
    if x is None: return ""
    if isinstance(x, (int, float)): return str(x)
    s = str(x).strip().replace(",", "").replace("$", "").replace("USD", "").strip()
    if s == "": return ""
    try: float(s); return s
    except ValueError: return None
kept, dropped = [], []
for r in rows:
    c = {h: clean(r.get(h)) for h in NUMCOLS}
    if any(v is None for v in c.values()): dropped.append(r.get("Sub-category") or "a row"); continue
    kept.append(dict(r, **c))
if dropped:
    notes.append(f"{len(dropped)} row{'s' if len(dropped) != 1 else ''} left out because a number was missing or hidden: " + ", ".join(map(str, dropped[:5])) + ("…" if len(dropped) > 5 else ""))
rows = kept
if not rows: sys.exit("Every row has a missing or hidden number; export again with suppressed rows left out.")
name = "export.csv"
follow_up = a.kpi_card is not None or a.within is not None   # a follow-up call prints its card and writes nothing
hdr = ["Sessions", "Assisted hours (modeled)", "Billed cost attributed (USD)", "Distinct users", "Domain", "Category", "Sub-category"]
if not follow_up:
    with open(os.path.join(a.out, name), "w", newline="") as f:
        w = csv.DictWriter(f, hdr); w.writeheader(); [w.writerow({h: r.get(h, "") for h in hdr}) for r in rows]
    with open(os.path.join(a.out, "period.json"), "w") as f:
        json.dump(dict({"start": period[0], "end": period[1], "source": period_source}, **({"pulled": a.pulled} if a.pulled else {})), f)
num = lambda x: float(str(x).replace(",", "")) if x not in (None, "") else 0.0
tp = os.path.join(a.out, "period_totals.csv")
if not follow_up and not totals and os.path.exists(tp): os.remove(tp)   # never reuse an earlier export's totals
if totals and not follow_up:
    with open(tp, "w", newline="") as f:
        w = csv.writer(f); w.writerow(["Industry", "Team size", "Distinct users represented", "Distinct sessions represented", "Modeled assisted hours", "Billed cost attributed (USD)", "Sub-category file"])
        w.writerow([a.industry, "", totals.get("users", ""), totals.get("sessions", ""), totals.get("hours", ""), totals.get("cost", ""), name])
lib = {}
for r in csv.DictReader(open(LIB)): lib.setdefault(r["sub_category"], []).append(f"{r['kpi']} ({r['lens'].lower()}, {r['unit']})")
uc = sorted(({"sub_category": r["Sub-category"], "category": r.get("Category"), "domain": r.get("Domain"),
              "hours": round(num(r["Assisted hours (modeled)"]), 1), "cost": round(num(r["Billed cost attributed (USD)"]), 2),
              "users": int(num(r.get("Distinct users"))), "sessions": int(num(r.get("Sessions"))),
              "library_kpis": lib.get(r["Sub-category"], []), "in_library": r["Sub-category"] in lib}
             for r in rows), key=lambda x: -x["cost"])
other = [u for u in uc if u["sub_category"] in ("Other", "") or u["category"] in ("Other", None)]
# Rules 51-53: the Step 1 card and question, the tap lists, the KPI card and a plain-text fallback
FLAT_MAX, PAGE, PICK_MAX = 15, 15, 3   # up to 15 sub-categories on one page of one card (it scrolls; no page to go back to)
LIBROWS = {}
for r in csv.DictReader(open(LIB)): LIBROWS.setdefault(r["sub_category"], []).append(r)
allmain = [u for u in uc if u not in other]          # every sub-category, for the agent
def solves(lv, rows):                                # a level solves it: 2+ groups, at most half as many as sub-categories,
    n = len({u.get(lv) or "" for u in rows} - {""})   # and short enough to list (20 categories; domains are the top level)
    return 2 <= n <= (FLAT_MAX if lv == "category" else 40) and n <= len(rows) / 2
TOP = next((lv for lv in ("category", "domain") if solves(lv, allmain)), None)
big = len(allmain) > FLAT_MAX and TOP is not None   # Rule 53: past 15 sub-categories, roll up to Category; only if that fails, Domain
for j, u in enumerate(allmain[:FLAT_MAX]): u["letter"] = chr(65 + j)
main = allmain[:FLAT_MAX]                             # rows shown with letters (flat) or reachable by typed letters
top = main[:2]
visible = {u["letter"] for u in (top if big else main)}
money = lambda c: f"${c:,.0f}" if c >= 1 else "under $1"
kpi1 = lambda u: u["library_kpis"][0].split(" (")[0] if u["library_kpis"] else "Picked with you"
low1 = lambda k: k[0].lower() + k[1:] if len(k) > 1 and k[1].islower() else k
both = " and ".join(x["letter"] for x in top)
names = " and ".join(x["sub_category"] for x in top)
def marks(done, total): return "■" * done + "□" * (total - done)   # Rule 48: one square per block
TOTAL0 = len(top) + 2                                             # before the choice: choose + suggested sub-categories + settings
def progress(rows):   # labels for the questions after Step 1: one block per sub-category, then settings
    n = len(rows) + 2
    return {"sub_categories": [{"sub_category": u["sub_category"], "label": f"{marks(2 + k, n)} {u['sub_category']}:"} for k, u in enumerate(rows)],
            "settings": f"{marks(n, n)} Last one:"}
NOUN = {"domain": ("domain", "domains", "Domain"), "category": ("category", "categories", "Category")}

def pages_of(items):
    n = -(-len(items) // PAGE) if items else 0
    k = -(-len(items) // n) if n else 0
    return [items[i:i + k] for i in range(0, len(items), k)] if k else []

def where(n): return "" if n == 1 else (" across both pages" if n == 2 else " across all pages")

def rank_header(p, start): return (f"Top {len(p)}" if start == 0 else f"{start + 1} to {start + len(p)}")

def uc_desc(u): return f"{money(u['cost'])}; tracks {low1(kpi1(u))}" if u["library_kpis"] else f"{money(u['cost'])}; KPI picked with you"

def sub_category_card(rows, lettered):
    ps, out, start = pages_of(rows), [], 0
    for p in ps:
        hdr = (f"{p[0]['letter']} to {p[-1]['letter']}" if len(p) > 1 else p[0]["letter"]) if lettered else rank_header(p, start)
        out.append({"header": hdr, "question": f"{marks(1, TOTAL0)} Which sub-categories should the case cover? Pick up to {PICK_MAX}{where(len(ps))}.",
                    "multiSelect": True, "options": [{"label": f"{u['letter']}: {u['sub_category']}" if lettered else u["sub_category"],
                                                      "description": uc_desc(u)} for u in p]})
        start += len(p)
    return out

def groups(rows, lv):
    g = {}
    for u in rows: g.setdefault(u.get(lv) or "Not given in the export", []).append(u)
    return sorted(({"name": k, "rows": v, "cost": sum(x["cost"] for x in v)} for k, v in g.items()), key=lambda x: -x["cost"])

def group_card(rows, lv):
    gs, out, start = groups(rows, lv)[:40], [], 0
    ps = pages_of(gs)
    for p in ps:
        out.append({"header": rank_header(p, start), "question": f"{marks(1, TOTAL0)} Which {NOUN[lv][1]} should the case cover? Pick up to {PICK_MAX}{where(len(ps))}.",
                    "multiSelect": True, "options": [{"label": g["name"], "description": f"{len(g['rows'])} sub-categor{'ies' if len(g['rows']) != 1 else 'y'}, {money(g['cost'])}; largest: {g['rows'][0]['sub_category']}"} for g in p]})
        start += len(p)
    return out

def lines_of(args): return [l.strip() for l in "\n".join(args or []).splitlines() if l.strip()]

if a.within is not None:     # Rule 53 drill-down: groups picked -> next level or the sub-categories in them
    lv = a.level or TOP or "category"
    want = {l.lower() for l in lines_of(a.within)}
    rows = [u for u in allmain if (u.get(lv) or "Not given in the export").lower() in want]
    if not rows: sys.exit(f"No {NOUN[lv][1]} matched: pass the names exactly as the card showed them.")
    nxt = "category" if lv == "domain" and solves("category", rows) else None   # after domains: categories, if they solve it
    if len(rows) > FLAT_MAX and nxt:
        print(json.dumps({"level": nxt, "rows": len(rows), "card": group_card(rows, nxt)}, indent=1)); sys.exit(0)
    print(json.dumps({"level": "sub_category", "rows": len(rows), "card": sub_category_card(rows[:40], False)}, indent=1)); sys.exit(0)

def lens_note(r):
    if r["lens"] == "More": return "Counts how many get done each " + ("week" if "week" in r["unit"] else "month")
    if r["lens"] == "Faster": return f"Tracks how long it takes, in {r['unit']}"
    return "Tracks the share of " + r["unit"].replace("% of ", "") + " covered"

def kpi_card(rows):
    lettered = all(u.get("letter") in visible for u in rows)
    qs = []
    for i, u in enumerate(rows):
        opts = [{"label": r["kpi"] + (" (suggested)" if k == 0 else ""), "description": lens_note(r)}
                for k, r in enumerate(LIBROWS.get(u["sub_category"], [])[:3])]
        m = marks(1, len(rows) + 2)
        q = f"{m} Which KPI should {u['sub_category']} move?" if opts else f"{m} Which number does your team track for {u['sub_category']}?"
        qs.append({"header": f"KPI for {u['letter']}" if lettered else f"KPI {i + 1}", "question": q, "options": opts})
    return qs   # no "other" option: the card's own text field takes a KPI the user names (Rule 52)

if a.kpi_card is not None:
    STOP = {"and", "use", "the", "with", "only", "rows", "row", "pick"}
    byname = {u["sub_category"].lower(): u for u in allmain}
    pick = []
    for line in lines_of(a.kpi_card) or [x["letter"] for x in top]:
        m = re.match(r"^([A-Za-z]):\s*(.+)$", line)
        hit = byname.get((m.group(2) if m else line).lower())
        if hit:
            if hit not in pick: pick.append(hit)
            continue
        toks = re.findall(r"(?:^|\s)([A-Za-z]):", line) or [t for t in re.split(r"[^A-Za-z]+", line) if t and t.lower() not in STOP]
        if len(toks) == 1 and len(toks[0]) > 1 and all(c.upper() in [u["letter"] for u in main] for c in toks[0]): toks = list(toks[0])
        for t in toks:
            hit = next((u for u in main if u["letter"] == t.upper()), None) if len(t) == 1 else \
                  next((u for u in allmain if t.lower() in u["sub_category"].lower()), None)
            if hit and hit not in pick: pick.append(hit)
    pick = pick[:PICK_MAX]
    if not pick: sys.exit("No matching rows: give letters from the table (A, B, C...) or sub-category names.")
    print(json.dumps({"chosen": [{"letter": u.get("letter"), "sub_category": u["sub_category"]} for u in pick],
                      "kpi_card": kpi_card(pick), "progress": progress(pick)}, indent=1)); sys.exit(0)

T = lambda text, **k: dict({"type": "TextBlock", "text": text, "wrap": True}, **k)
def row(u, strong, sep=True):
    w = {"weight": "Bolder"} if strong else {}
    return {"type": "ColumnSet", "separator": sep, "columns": [
        {"type": "Column", "width": "28px", "items": [T(u["letter"], weight="Bolder") if strong else T(u["letter"], isSubtle=True)]},
        {"type": "Column", "width": "stretch", "items": [T(u["sub_category"], **w)]},
        {"type": "Column", "width": "70px", "items": [T(money(u["cost"]), horizontalAlignment="Right", **w)]},
        {"type": "Column", "width": "stretch", "items": [T(kpi1(u), **w)]}]}
def group_row(g, sep=True):
    return {"type": "ColumnSet", "separator": sep, "columns": [
        {"type": "Column", "width": "stretch", "items": [T(g["name"]), T(f"Largest: {g['rows'][0]['sub_category']}", size="Small", isSubtle=True, spacing="None")]},
        {"type": "Column", "width": "100px", "items": [T(str(len(g["rows"])), horizontalAlignment="Right")]},
        {"type": "Column", "width": "70px", "items": [T(money(g["cost"]), horizontalAlignment="Right")]}]}
hours = totals.get("hours") or sum(u["hours"] for u in uc)
cost = totals.get("cost") or sum(u["cost"] for u in uc)
title = f"Your group used Cowork most for {names}" if len(top) == 2 else f"Your group used Cowork for {names}"
STEPS = [("Choose sub-categories and KPIs", "Now"), ("A few quick questions", "About 6"), ("Your deck", "Built and checked")]
def tracker(cur=1):   # Rule 48: a fill line split into the three steps, the current one filled
    return {"type": "ColumnSet", "spacing": "None", "columns": [
        {"type": "Column", "width": "stretch", "items": [
            {"type": "ProgressBar", "value": 100 if i <= cur else 0, "max": 100, "color": "Accent"},
            T(f"{i}  {lab}", size="Small", weight="Bolder" if i == cur else "Default", color="Accent" if i == cur else "Default", spacing="Small"),
            T(sub, size="Small", isSubtle=True, spacing="None")]} for i, (lab, sub) in enumerate(STEPS, 1)]}
INTRO_HEAD = "Your Cowork business case: 3 steps, about 8 minutes"
INTRO_LINE = "You'll get a deck that links what your group used Cowork for to KPIs leaders track."
def intro():   # Rule 48: expectations up front: the steps, the questions and the time, before the table
    t = tracker(); t["spacing"] = "Medium"
    return [T(INTRO_HEAD, size="Large", weight="Bolder"), T(INTRO_LINE, isSubtle=True, spacing="None"), t]
head = {"type": "ColumnSet", "spacing": "Medium", "columns": [
    {"type": "Column", "width": "28px", "items": [T(" ", size="Small")]},
    {"type": "Column", "width": "stretch", "items": [T("Sub-category", size="Small", isSubtle=True)]},
    {"type": "Column", "width": "70px", "items": [T("Cost", size="Small", isSubtle=True, horizontalAlignment="Right")]},
    {"type": "Column", "width": "stretch", "items": [T("KPI it would track", size="Small", isSubtle=True)]}]}
accent = {"type": "Container", "style": "accent", "roundedCorners": True, "spacing": "Small",
          "items": [row(u, True, k > 0) for k, u in enumerate(top)]}
if big:
    lv = TOP; gs = groups(allmain, lv); sg, pl, Cap = NOUN[lv]
    body = intro() + [T(title, size="Medium", weight="Bolder", spacing="Large", separator=True),
            T(f"{len(allmain)} sub-categories in {len(gs)} {pl}: the suggested two first, then every {sg} by Cowork cost.",
              isSubtle=True, spacing="None"), head, accent,
            T(f"{len(gs)} {pl} in this export, highest Cowork cost first", weight="Bolder", spacing="Large"),
            {"type": "ColumnSet", "spacing": "Small", "columns": [
                {"type": "Column", "width": "stretch", "items": [T(Cap, size="Small", isSubtle=True)]},
                {"type": "Column", "width": "100px", "items": [T("Sub-categories", size="Small", isSubtle=True, horizontalAlignment="Right")]},
                {"type": "Column", "width": "70px", "items": [T("Cost", size="Small", isSubtle=True, horizontalAlignment="Right")]}]}]
    n_open = len(gs) if len(gs) <= 12 else 10        # fold only when it hides 3 or more
    body += [group_row(g, k > 0) for k, g in enumerate(gs[:n_open])]
    if len(gs) > n_open:
        body.append({"type": "Accordion", "spacing": "Small", "pages": [{"type": "AccordionPage", "headerTitle": f"{len(gs) - n_open} more {pl}",
                     "isExpanded": False, "items": [group_row(g, k > 0) for k, g in enumerate(gs[n_open:])]}]})
    pick_level, pick_card = lv, group_card(allmain, lv)
    pick_desc = f"Pick {pl}, then sub-categories in them"
else:
    shown = main
    body = intro() + [T(title, size="Medium", weight="Bolder", spacing="Large", separator=True),
            T(f"{len(shown)} sub-categories, highest Cowork cost first. "
              + ("The highlighted two are suggested." if len(top) == 2 else "It is suggested."), isSubtle=True, spacing="None"),
            head, accent]
    body += [row(u, False) for u in shown[len(top):]]
    if len(allmain) > len(shown):
        body.append(T(f"{len(allmain) - len(shown)} more sub-categories with lower cost are in the deck as extra capacity.", size="Small", isSubtle=True))
    pick_level, pick_card = "sub_category", (sub_category_card(shown, True) if len(shown) > 1 else [])
    pick_desc = "Tap them in a list, then confirm a KPI for each"
body.append(T(f"Sub-categories are A365's level above use cases; each has 3 KPIs to choose from, or name your own. This export: {hours:,.0f} hrs of Cowork work, {money(cost)}.",
              size="Small", isSubtle=True, spacing="Medium"))
step1_card = {"type": "AdaptiveCard", "version": "1.6", "body": body}
opts = [{"label": f"Yes, use {both}", "description": f"{names}, with the KPIs shown"}]
if len(top) == 2 or len(main) == 1:
    opts.append({"label": "Change a KPI", "description": f"Keep {both}; pick another KPI or name your own"})
if len(allmain) > 1:
    opts.append({"label": "Pick other sub-categories", "description": pick_desc})
opts.append({"label": "Skip KPIs", "description": "Stay with assisted hours for now"})
step1_question = [{"header": "Step 1 of 3", "question": f"{marks(1, TOTAL0)} Build the case on {both} with the KPIs shown?", "options": opts}]
md = ["**Choose what the case is built on.** " + title + "; the two in bold are suggested.", "",
      "| | Sub-category | Cowork cost | KPI it would track |", "|---|---|--:|---|"]
for u in main:
    c = (u["letter"], u["sub_category"], money(u["cost"]), kpi1(u))
    md.append("| " + " | ".join(f"**{x}**" if u in top else x for x in c) + " |")
if len(allmain) > len(main):
    md += ["", f"{len(allmain) - len(main)} more sub-categories with lower cost are in the deck as extra capacity; type a name to pick one."]
md += ["", f"Reply **yes** to build on {both}, **KPI** to change a KPI, letters such as **C D** to pick other sub-categories, or **skip** to stay with assisted hours for now."]
print(json.dumps({"export_csv": os.path.join(a.out, name), "period": {"start": period[0], "end": period[1]}, "period_source": period_source,
                  **({"pulled": a.pulled, "pull_fields": pull_fields} if pull_fields or a.pulled else {}),
                  "totals": totals or "none in export; generator will sum rows and say so", "sub_categories": allmain,
                  "other_bucket": other, "export_notes": notes, "large_export": big, "step1_card": step1_card,
                  "step1_question": step1_question, "pick_level": pick_level, "pick_card": pick_card,
                  "progress": {"yes_path": progress(top), "skip_kpis": {"settings": f"{marks(2, 2)} Last one:"}},
                  "sub_category_table_md": "\n".join(md)}, indent=1, default=str))
