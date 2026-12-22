#!/usr/bin/env python3
"""Generic Cowork business-case deck generator.

Builds the patch batches for a Cowork business-case deck from any usage-export CSV and a
session answers file:

    python3 generate_case.py --export <csv> --answers <answers.json> --out <dir>

Industry and sub-category wording comes only from the answers file, the export and the KPI library.
Every number on a slide goes through the number registry (F-helpers below), so the number
check can trace it back to the export, the answers or a computed result. See README.md.
"""
import argparse, csv, datetime, glob, json, os, re, sys

WORK = os.path.dirname(os.path.abspath(__file__))   # the skill's scripts folder
sys.path.insert(0, WORK)
exec(open(os.path.join(WORK, "gen4_head.py")).read())
ERR = []
exec(open(os.path.join(WORK, "required_pages.py")).read())
import lint

LIBRARY = os.path.join(WORK, "..", "data", "cowork_kpi_question_library.csv")
HOURS_MONTH = 160          # convention: one working month
OTHER_SHARE = 0.20         # assumed team time on non-priority sub-categories (Rule 33: labelled assumed)
SKIP_SHARES = (0.10, 0.20, 0.40)   # Rule 8 defaults shown on the Skip KPIs path
REC_MIN, REC_REC = 0.5, 0.7        # allowed minimum and recommended share of freed time that goes back into the work
PATCH_CAP = 195
GROUPF = "DCE3EC"         # group rows on the inputs table (one per sub-category when the case covers three)
FIT_TOL = 50000

# ---------------------------------------------------------------- number registry
NUMS = set()
def reg(v):
    NUMS.add(float(v)); return v
def n0(v): reg(v); return f"{v:,.0f}"
def n1(v): reg(v); return f"{v:,.1f}"
def n2(v): reg(v); return f"{v:,.2f}"
def ng(v):
    reg(v); s = f"{v:,.2f}"
    return s.rstrip("0").rstrip(".") if "." in s else s
def nc(v): return n1(v) if abs(v) < 10 else n0(v)
def kround(x, kind):
    """Rule 40: KPI results are shown as round, believable numbers."""
    if kind == "count":
        if x < 1: return max(round(x, 1), 0.1) if x > 0 else 0.0
        if x < 20: return float(round(x))
        if x < 100: return float(5 * round(x / 5))
        if x < 1000: return float(10 * round(x / 10))
        return float(50 * round(x / 50))
    if kind == "pct": return float(round(x))
    if x < 10: return round(x * 2) / 2
    return float(round(x))
def pc(frac): return n0(frac * 100) + "%"
def usd(v): return "$" + n0(v)
def usd2(v): return "$" + n2(v)

NUMW = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight", 9: "nine", 10: "ten",
        11: "eleven", 12: "twelve", 13: "thirteen", 14: "fourteen", 15: "fifteen", 16: "sixteen", 17: "seventeen",
        18: "eighteen", 19: "nineteen", 20: "twenty"}
def words_n(n): return NUMW.get(n, n0(n))
def cap1(s): return s[:1].upper() + s[1:] if s else s
def low1(s): return s[:1].lower() + s[1:] if s and not (len(s) > 1 and s[1].isupper()) else s
def join(xs):
    xs = [x for x in xs if x]
    if not xs: return ""
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]
def plural(n, one, many): return one if n == 1 else many

CONTRAST = re.compile(lint.BLOCK["contrast frame"], re.I)
def clean_phrase(s, fallback):
    """Library text is reused only if it passes the writing lint."""
    if not s: return fallback
    for rx in lint.BLOCK.values():
        if re.search(rx, s, re.I): return fallback
    return s

def fits(text, size, width, bold=False, font=BF, maxl=1):
    return lines_of(text, size, width, font, bold) <= maxl
def art(numstr):
    """'a' or 'an' before a number as it is read aloud (an 8-day, an 11-day, an 18-hour)."""
    t = str(numstr).replace(",", "")
    return "an" if re.match(r"^(8|11|18)(\D|$)|^8\d", t) else "a"

def pick(options, size, width, bold=False, font=BF, maxl=1):
    for o in options:
        if fits(o, size, width, bold, font, maxl): return o
    return options[-1]

# ---------------------------------------------------------------- inputs
ap = argparse.ArgumentParser()
ap.add_argument("--export", required=True)
ap.add_argument("--answers", required=True)
ap.add_argument("--out", required=True)
ap.add_argument("--totals", help="period totals CSV (default: *period_totals.csv next to the export)")
args = ap.parse_args()
os.makedirs(args.out, exist_ok=True)
A = json.load(open(args.answers))
ANS_TEXT = open(args.answers).read()

def num(x):
    try: return float(str(x).replace(",", ""))
    except Exception: return None

rows = list(csv.DictReader(open(args.export)))
U = {}; OTHER = None
for r in rows:
    sub = (r.get("Sub-category") or "").strip()
    d = dict(sub=sub or "Other", cat=(r.get("Category") or "").strip(), dom=(r.get("Domain") or "").strip(),
             h=num(r["Assisted hours (modeled)"]) or 0.0, c=num(r["Billed cost attributed (USD)"]) or 0.0,
             u=int(num(r["Distinct users"]) or 0), s=int(num(r["Sessions"]) or 0))
    if not sub or sub == "Other" or not d["cat"] or d["cat"] == "Other":
        OTHER = d if OTHER is None else dict(OTHER, h=OTHER["h"] + d["h"], c=OTHER["c"] + d["c"], s=OTHER["s"] + d["s"], u=max(OTHER["u"], d["u"]))
    else:
        U[sub] = d
ROWCOST = sum(d["c"] for d in U.values()) + (OTHER["c"] if OTHER else 0)
ROWHRS = sum(d["h"] for d in U.values())

# period totals
TOTALS_NOTE = ""
tot_file = args.totals or next(iter(glob.glob(os.path.join(os.path.dirname(os.path.abspath(args.export)), "*period_totals*.csv"))), None)
trow = None
if tot_file and os.path.exists(tot_file):
    for r in csv.DictReader(open(tot_file)):
        if os.path.basename(r.get("Sub-category file", "")) == os.path.basename(args.export): trow = r
T = A.get("totals") or {}
def tot(key, col, fallback):
    if T.get(key) is not None: return float(T[key]), "answers"
    if trow and trow.get(col): return float(trow[col]), "totals"
    return fallback, "rows"
TOT_S, src_s = tot("sessions", "Distinct sessions represented", sum(d["s"] for d in U.values()) + (OTHER["s"] if OTHER else 0))
TOT_U, src_u = tot("users", "Distinct users represented", max([d["u"] for d in U.values()] + [OTHER["u"] if OTHER else 0]))
TOT_H, src_h = tot("hours", "Modeled assisted hours", ROWHRS)
TOT_C, src_c = tot("cost", "Billed cost attributed (USD)", ROWCOST)
TOT_S, TOT_U = int(TOT_S), int(TOT_U)
# Rule 6: one session can count in more than one sub-category, so a sum of rows is an upper bound
SESS_TXT = (f"up to {TOT_S:,} sessions (rows added up; one session can count in more than one sub-category)" if src_s == "rows" else f"{TOT_S:,} sessions")
if "rows" in (src_s, src_u, src_h, src_c):
    TOTALS_NOTE = ("No period totals were found for this export, so totals are the sum of the sub-category rows "
                   "(users: the largest single row, a lower bound). Rows overlap and some may be withheld, so true totals can differ.")
# Rule 44: no total group size anywhere (the export does not hold one). Cowork users are a separate,
# labelled count: the export's period total, or "at least N" (the largest single row) when no total is given.
UQ = "at least " if src_u == "rows" else ""
USERS = f"{UQ}{TOT_U:,} Cowork users"
USERS_SRC = ("the export's period total of distinct users" if src_u != "rows" else
             f"no period total was given, so this is the largest single sub-category ({TOT_U:,} users); rows overlap, so the true number is higher")
INDUSTRY = A.get("industry") or (trow["Industry"].lower() if trow else "business")
SYNTH = False   # Rule 43: the deck never judges whether the data is real; it describes the file and inputs given
SYN = ""

# period: the answers file, then period.json beside the export (prepare_export.py), then dates in the file name,
# then the 30 days ending the session date or today (the window the A365 prompt asks for), marked assumed
per = dict(A.get("period") or {})
_pj = os.path.join(os.path.dirname(os.path.abspath(args.export)), "period.json")
if not per.get("end") and os.path.exists(_pj): per = json.load(open(_pj))
m = re.search(r"(\d{4}-\d{2}-\d{2})_to_(\d{4}-\d{2}-\d{2})", os.path.basename(args.export))
if not per.get("end") and m: per = {"start": m.group(1), "end": m.group(2), "source": "file name"}
if not per.get("end"): per = {"end": A.get("session_date") or datetime.date.today().isoformat(), "source": "assumed"}
D1 = datetime.date.fromisoformat(per["end"])
D0 = datetime.date.fromisoformat(per["start"]) if per.get("start") else D1 - datetime.timedelta(days=29)
PERIOD_SRC = per.get("source") or "answers"
PULLED = per.get("pulled")   # second path: the date the table was pulled from A365 Analytics
DSESS = datetime.date.fromisoformat(A.get("session_date") or D1.isoformat())
DAYS = (D1 - D0).days + 1
def dfmt(d, year=True): return f"{reg(d.day)} {d.strftime('%b')}" + (f" {reg(d.year)}" if year else "")
SAME_Y = D0.year == D1.year
PERIOD_EYE = (dfmt(D0, not SAME_Y) + " – " + dfmt(D1)).upper()
PERIOD_TO = dfmt(D0, not SAME_Y) + " to " + dfmt(D1)
PERIOD_AND = dfmt(D0, not SAME_Y) + " and " + dfmt(D1)
SESS_DATE = dfmt(DSESS)
reg(DAYS)

# global inputs
RATE = float(A["labor_rate"]); RATE_SRC = A.get("labor_rate_source", "answer")
REC = float(A.get("recapture", 0.7)); REC_SRC = A.get("recapture_source", "default" if abs(REC - REC_REC) < 1e-9 else "answer")
if not REC_MIN <= REC <= 1.0: sys.exit("recapture must be between 0.5 and 1.0 (Rule 23)")
PATH = A.get("path", "kpi")
VAL = RATE * REC
REC_S = pc(REC)
REC_NOTE = "recommended default" if REC_SRC == "default" else "your answer"
RATE_NOTE = "your answer" if RATE_SRC == "answer" else "assumed"
ALT = REC_MIN if abs(REC - REC_MIN) > 1e-9 else REC_REC
MIN_S, RECD_S, SHARE_S = pc(REC_MIN), pc(REC_REC), pc(OTHER_SHARE)
SKIP_S = join(pc(x) for x in SKIP_SHARES)
ALT_S = pc(ALT); ALT_WORD = f"the {MIN_S} minimum" if ALT == REC_MIN else f"the recommended {RECD_S}"
SCEN = sorted({REC_MIN, REC, 1.0} | ({REC_REC} if len({REC_MIN, REC, 1.0}) < 3 else set()))
def scen_label(r):
    if abs(r - REC) < 1e-9: return f"{pc(r)} ({'default' if REC_SRC == 'default' else 'your input'})"
    return f"{pc(r)} back in the work"
for r in SCEN: reg(r * 100)
reg(HOURS_MONTH); reg(100); reg(50); reg(RATE * 0.5)

# library
LIB = {}
for r in csv.DictReader(open(LIBRARY)):
    LIB.setdefault((r["domain"], r["category"], r["sub_category"]), []).append(r)
for k in LIB: LIB[k].sort(key=lambda r: int(r["kpi_rank"]))
def lib_rows(d):
    rs = LIB.get((d["dom"], d["cat"], d["sub"]))
    if rs: return rs
    for k, v in LIB.items():
        if k[1] == d["cat"] and k[2] == d["sub"]: return v
    for k, v in LIB.items():
        if k[2] == d["sub"]: return v
    return []
def lib_slot(row, slot):
    for i in (1, 2, 3):
        if row and row.get(f"q{i}_slot") == slot:
            return dict(question=row[f"q{i}_question"], unit=row[f"q{i}_unit"], bands=row[f"q{i}_bands"],
                        default=num(row[f"q{i}_default"]), ask_as=row[f"q{i}_ask_as"], basis=row[f"q{i}_basis"])
    return None
FRIENDLY = [1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 25, 30, 40, 50, 60, 75, 100, 120, 150, 200, 250, 300, 400, 500, 600,
            750, 1000, 1200, 1500, 2000, 2500, 3000, 4000, 5000, 7500, 10000, 15000, 20000]
def friendly(v): return min(FRIENDLY, key=lambda f: abs(f - v))

def unit_clean(u):
    u = (u or "").split(" per ")[0].strip()
    for suf in (" late", " before departure"): u = u.replace(suf, "")
    return u or "days"
def unit_one(u):
    u = unit_clean(u)
    return (u[:-1] if u.endswith("s") else u).replace(" ", "-")
def nu(v, u):
    """A number and its unit, singular when the number shows as 1 ("1 day", "3 days")."""
    s = ng(v); w = u or ""
    if s == "1":
        first, sp, rest = w.partition(" ")
        w = (first[:-1] if first.endswith("s") else first) + sp + rest
    return f"{s} {w}"
def is_pct(u): return (u or "").strip().startswith("%")
def sym(u): return "%" if is_pct(u) else " " + unit_clean(u)
def unit_period(u):
    u = (u or "").lower()
    return "week" if "week" in u else ("quarter" if "quarter" in u else ("year" if "year" in u else "month"))
def per_month(v, u):
    u = (u or "").lower()
    if "quarter" in u: return v / 3
    if "year" in u: return v / 12
    if "week" in u: return v * 52 / 12
    if "day" in u and "per day" in u: return v * 21
    return v

# ---------------------------------------------------------------- priority sub-categories
def own_time(u, share): return u * HOURS_MONTH * share

def build_priority(i, a):
    sub = a["sub_category"]
    if sub not in U: sys.exit(f"priority '{sub}' is not a sub-category in the export")
    d = U[sub]; libs = lib_rows(d)
    k = a.get("kpi") or {}
    custom = "rank" not in k and "kpi_rank" not in a
    if not custom:
        rank = int(k.get("rank", a.get("kpi_rank")))
        L = next((r for r in libs if int(r["kpi_rank"]) == rank), None)
        if L is None: sys.exit(f"{sub}: no library KPI with rank {rank}")
        kpi = dict(name=L["kpi"], lens=L["lens"], unit=L["unit"], better=L["better"], item=L["item"], items=L["items"])
        ref = L
    else:
        if "lens" not in k or "name" not in k: sys.exit(f"{sub}: a typed KPI needs 'name' and 'lens'")
        ref = next((r for r in libs if r["lens"] == k["lens"]), libs[0] if libs else None)
        kpi = dict(name=k["name"], lens=k["lens"], unit=k.get("unit", ref["unit"] if ref else ""),
                   better=k.get("better", "higher"), item=k.get("item", ref["item"] if ref else "item"),
                   items=k.get("items", ref["items"] if ref else "items"))
    kpi["answer"] = k.get("answer", kpi["name"]); kpi["custom"] = custom
    lens = kpi["lens"]
    w = dict(a.get("words") or {})
    ts = a.get("time_share")
    share = dict(answer=ts.get("answer") if ts else None, value=float(ts["value"]) if ts else OTHER_SHARE, assumed=not ts)
    own = own_time(d["u"], share["value"])
    p = dict(i=i, sub=sub, d=d, h=d["h"], c=d["c"], u=d["u"], kpi=kpi, lens=lens, share=share, own=own, ref=ref, libs=libs,
             notes=[])
    given = a.get("slots") or {}
    def slot(name, required=True):
        if name in given:
            g = given[name]; ls = lib_slot(ref, name) or next((lib_slot(r, name) for r in libs if lib_slot(r, name)), None)
            per = g.get("per") or ("person" if name == "volume" and (ls or {}).get("ask_as") == "per person" else "team")
            return dict(slot=name, answer=g.get("answer"), value=float(g["value"]), unit=g.get("unit") or (ls or {}).get("unit", ""),
                        assumed=False, written=custom, question=(ls or {}).get("question"), per=per)
        if not required: return None
        ls = lib_slot(ref, name) or next((lib_slot(r, name) for r in libs if lib_slot(r, name)), None)
        if not ls or ls["default"] is None: sys.exit(f"{sub}: slot '{name}' was not answered and the library has no default")
        v = ls["default"]
        if ls["ask_as"] == "team" and name in ("volume", "waiting", "outside_volume"): v = friendly(v * d["u"] / 10)
        p["notes"].append(f"{name} was not answered; the library default {ng(v)} ({ls['unit']}) is used and labelled assumed"
                          + (f", scaled from a team of 10 to {d['u']} people" if ls["ask_as"] == "team" and name in ("volume", "waiting", "outside_volume") else "") + ".")
        return dict(slot=name, answer=None, value=v, unit=ls["unit"], assumed=True, written=False, question=ls["question"],
                    per="person" if ls["ask_as"] == "per person" and name == "volume" else "team")
    S = {}
    if lens in ("More", "Avoid"):
        S["effort"] = slot("effort")
    if lens == "More":
        for nm in ("waiting", "volume"):
            if nm in given: S[nm] = slot(nm)
        if not ("waiting" in S or "volume" in S):
            has_w = lib_slot(ref, "waiting") is not None
            S["waiting" if has_w else "volume"] = slot("waiting" if has_w else "volume")
    elif lens == "Faster":
        S["cycle"] = slot("cycle"); hs = slot("hands_on", required=False)
        if hs: S["hands_on"] = hs
    elif lens == "Better":
        S["rate"] = slot("rate")
        if "target" in given: S["target"] = slot("target")
    elif lens == "Avoid":
        S["outside_cost"] = slot("outside_cost"); S["outside_volume"] = slot("outside_volume")
    # Rule 47: shared work (several people on each item) is asked as the team's total and all-in hours; never multiplied
    p["shared"] = lens == "More" and bool(k.get("shared") if custom else (lib_slot(ref, "effort") or {}).get("ask_as") == "team")
    if p["shared"] and "volume" in S and S["volume"].get("per") == "person" and not (given.get("volume") or {}).get("per"):
        S["volume"]["per"] = "team"   # a shared item's count is the team's total
    if p["shared"] and "volume" in S and S["volume"].get("per") != "person":
        p["notes"].append(f"Several people work on each {kpi['item']}, so the count was asked as the group's total and the hours as everyone's hours for one {kpi['item']}; the count is not multiplied by people.")
    # Rule 47: a volume asked per person is multiplied by the export's user count for this sub-category
    if "volume" in S and S["volume"].get("per") == "person":
        V_ = S["volume"]; V_["each"] = V_["value"]; V_["value"] = kround(V_["each"] * d["u"], "count")
        p["notes"].append(f"Volume was asked per person: about {ng(V_['each'])} each ({V_['unit'] or 'count'}) x {d['u']} people who used Cowork for this work = about {ng(V_['value'])} a {unit_period(V_['unit'])}" + ("" if unit_period(V_['unit']) == "month" else f", about {ng(kround(per_month(V_['value'], V_['unit']), 'count'))} a month") + ". The user count comes from the usage export.")
    order = ["waiting", "volume", "cycle", "rate", "target", "outside_cost", "outside_volume", "effort", "hands_on"]
    S = {k: S[k] for k in sorted(S, key=order.index)}
    p["slots"] = S
    # words
    item, items = w.get("item", kpi["item"]), w.get("items", kpi["items"])
    lim_fb = {"More": "only while work is waiting", "Faster": "only while the team's own work sets the pace",
              "Better": "up to every item on the list", "Avoid": "only while the outside work is actually stopped"}[lens]
    lim = (ref or {}).get("limit", "") if not custom else ""
    W = dict(label=w.get("label", sub), short=w.get("short", w.get("label", sub)), use=w.get("use", sub),
             kpi=w.get("kpi", low1(kpi["name"])), item=item, items=items, work=w.get("work", sub),
             objective=w.get("objective", clean_phrase((ref or {}).get("freed_time_goes_to", ""), "the work the team owns")),
             system=w.get("system", (ref or {}).get("system", "The KPI owner's system")),
             lib_system=(ref or {}).get("system", w.get("system", "The KPI owner's system")),
             summary=w.get("summary", items), waiting_word=w.get("waiting_word", "waiting"), demand=w.get("demand", ""),
             limit=limit_phrase(w.get("limit") or clean_phrase(lim, lim_fb)),
             freed=w.get("freed", clean_phrase((ref or {}).get("freed_time_goes_to", ""), "the same work")))
    lt = (ref or {}).get("leads_to", "") or next((r.get("leads_to", "") for r in libs if r.get("leads_to")), "")
    W["outcome"] = w.get("outcome") or clean_phrase(lt, "the results this work supports")   # Rule 46: from the KPI library, hedged on the slide
    W["work_short"] = w.get("work_short", W["work"])
    W["kpi_items"] = w.get("kpi_items", items)
    W["count_label"] = w.get("count_label", kpi["name"])
    W["card"] = w.get("card", W["count_label"])
    W["cover"] = w.get("cover", W["kpi"])
    W["queue"] = w.get("queue", cap1(f"{items} waiting"))
    p["w"] = W
    # headline style (More only)
    if lens == "More":
        p["headline_chosen"] = bool(a.get("headline"))
        hl = a.get("headline") or ("extra" if "waiting" in S else "level")
        if hl == "level" and "volume" not in S: hl = "extra" if "waiting" in S else "level"
        if hl in ("extra", "backlog") and "waiting" not in S: hl = "level"
        p["headline"] = hl
    compute_priority(p)
    W["goes_to"] = w.get("goes_to", default_goes_to(p))
    return p

def limit_phrase(t):
    t = t.strip().rstrip(".")
    if re.match(r"^(only|capped|up to|until|as long)\b", t): return t
    m = re.match(r"^(limited|bounded|constrained) by (.+)$", t)  # library phrasing "limited by X"
    if m: return "only up to the limit set by " + m.group(2)
    return "only while " + t
def limit_sentence(subject, t):
    """'The rate moves only while ...' or 'The rate is capped at ...'."""
    return f"{subject} is {t}." if re.match(r"^(capped|up to)\b", t) else f"{subject} {'moves' if subject.startswith('The') else 'rise'} {t}."

def eff_hours(sl):
    u = (sl["unit"] or "").lower()
    return sl["value"] / 60 if "minute" in u else sl["value"]
def is_minutes(sl): return "minute" in (sl["unit"] or "").lower()

def compute_priority(p):
    h, own, lens, S = p["h"], p["own"], p["lens"], p["slots"]
    p["counted"] = min(h, own); p["capped"] = h > own
    cnt = lambda r: p["counted"] * r
    p["cnt"] = cnt
    p["cap"] = lambda r: cnt(r) / own
    if lens == "More":
        eh = eff_hours(S["effort"]); p["eh"] = eh
        p["val"] = lambda r: cnt(r) / eh
        if "volume" in S: p["V"] = per_month(S["volume"]["value"], S["volume"]["unit"])
        if "waiting" in S: p["W"] = S["waiting"]["value"]
        p["Vd"] = own / eh
    elif lens == "Faster":
        b = S["cycle"]["value"]; p["before"] = b; p["unit"] = unit_clean(S["cycle"]["unit"] or p["kpi"]["unit"])
        p["val"] = lambda r: b * 100 / (100 + p["cap"](r) * 100)
    elif lens == "Better":
        u = p["kpi"]["unit"]; rate = S["rate"]["value"]
        tgt = S["target"]["value"] if "target" in S else (0 if p["kpi"]["better"] == "lower" else 100)
        lower = p["kpi"]["better"] == "lower"; p["lower"] = lower; p["rate"] = rate; p["target"] = tgt; p["unit"] = u
        def v(r):
            c = p["cap"](r)
            if lower:
                x = rate * 100 / (100 + c * 100); return max(x, tgt) if tgt < rate else x
            x = rate * (1 + c)
            if is_pct(u): x = min(100, x)
            return min(x, tgt) if tgt > rate else x
        p["val"] = v
    elif lens == "Avoid":
        eh = eff_hours(S["effort"]); p["eh"] = eh
        p["ovm"] = per_month(S["outside_volume"]["value"], S["outside_volume"]["unit"] or "count per year")
        p["cost"] = S["outside_cost"]["value"]
        p["val"] = lambda r: min(cnt(r) / eh, p["ovm"])
        p["spend"] = lambda r: p["val"](r) * p["cost"]
    raw = p["val"]; p["val_raw"] = raw
    kind = {"More": "count", "Avoid": "count", "Faster": "time", "Better": "pct" if is_pct(p["kpi"]["unit"]) else "time"}[lens]
    p["val"] = lambda r, _f=raw, _k=kind: kround(_f(r), _k)

def default_goes_to(p):
    W = p["w"]
    if p["lens"] == "More":
        return f"{W['waiting_word']} {W['items']}" if p["headline"] in ("extra", "backlog") else f"{W['items']} waiting"
    if p["lens"] == "Faster": return f"{W['items']} waiting"
    if p["lens"] == "Avoid": return f"{W['items']} now sent outside"
    return W["freed"]

PICK_MAX = 3   # the case covers at most 3 sub-categories (the session asks "Which 3?" when more are picked)
PRIO_IN = list(A.get("priorities") or []) if PATH == "kpi" else []
HELD_OUT = []
if len(PRIO_IN) > PICK_MAX:
    # Hold the case to the 3 with the highest Cowork cost, in the order chosen; the rest show capacity only, like any
    # sub-category the session did not ask about, so the inputs slide never has more than three groups.
    rank = sorted(range(len(PRIO_IN)), key=lambda j: -U.get(PRIO_IN[j].get("sub_category"), {}).get("c", 0))
    HELD_OUT = [PRIO_IN[j]["sub_category"] for j in rank[PICK_MAX:]]
    PRIO_IN = [PRIO_IN[j] for j in sorted(rank[:PICK_MAX])]
    print(f"Held to {PICK_MAX} sub-categories: kept {', '.join(a['sub_category'] for a in PRIO_IN)} (highest Cowork cost); "
          f"{', '.join(HELD_OUT)} {'shows' if len(HELD_OUT) == 1 else 'show'} as extra capacity. Tell the user.")
PR = [build_priority(i + 1, a) for i, a in enumerate(PRIO_IN)]
if PATH == "kpi" and not 1 <= len(PR) <= 3: sys.exit("the KPI path needs 1 to 3 priority sub-categories")
if len({p["sub"] for p in PR}) != len(PR): sys.exit("each priority must be a different sub-category (one lens per sub-category)")

# ---------------------------------------------------------------- other sub-categories
OVR = A.get("other_overrides") or {}
def build_other(sub):
    d = U[sub]; libs = lib_rows(d); o = OVR.get(sub, {})
    lens = o.get("lens") or (libs[0]["lens"] if libs else "More")
    note = ""
    if lens == "Avoid":
        lens = "More"; note = "The library's first KPI here is an outside-spend KPI; it is read as More, because no hours per item were asked."
    L = next((r for r in libs if r["lens"] == lens), libs[0] if libs else None)
    share = float(o.get("time_share", OTHER_SHARE)); own = own_time(d["u"], share)
    cnt = min(d["h"], own) * REC; cap = cnt / own if own else 0
    r = dict(sub=sub, d=d, h=d["h"], c=d["c"], u=d["u"], lens=lens, share=share, own=own, cnt=cnt, cap=cap, note=note,
             kpi=o.get("kpi", L["kpi"] if L else "Items finished a month"), system=(L or {}).get("system", ""),
             item=o.get("item", L["item"] if L else "item"), items=o.get("items", L["items"] if L else "items"),
             short=o.get("short", sub), src="override" if o else "library")
    if lens == "Faster":
        cy = lib_slot(L, "cycle") or {}
        r["before"] = float(o.get("before", cy.get("default") or 10)); r["unit"] = unit_clean(o.get("unit", cy.get("unit", "days")))
        r["q"] = 100 / (100 + cap * 100); r["after"] = r["before"] * r["q"]
    elif lens == "More":
        r["kind"] = "per 100"; r["base"] = 100.0; r["after"] = 100 * (1 + cap); r["what"] = o.get("what", r["items"])
    else:
        rt = lib_slot(L, "rate") or {}
        u = o.get("unit", rt.get("unit", "%")); r["unit"] = u
        r["base"] = float(o.get("base", rt.get("default") or 50)); r["kind"] = "rate"
        r["lower"] = (o.get("better") or (L or {}).get("better", "higher")) == "lower"
        r["suffix"] = o.get("suffix", "")
        if r["lower"]: r["after"] = r["base"] * 100 / (100 + cap * 100)
        else:
            r["after"] = r["base"] * (1 + cap)
            if is_pct(u): r["after"] = min(100, r["after"])
    # Rule 40: round results once, here
    r["after"] = float(round(r["after"])) if lens == "More" else kround(r["after"], "pct" if lens == "Better" and is_pct(r.get("unit", "")) else "time")
    return r

for _p in PR:  # Rule 41: waiting work that clears in under a month is noted, not asked (decision budget, Rule 48)
    if _p["lens"] == "More" and "W" in _p and _p["val"](REC) > 0 and _p["W"] / _p["val"](REC) < 1 and not _p.get("headline_chosen"):
        _p["notes"].append(f"The {ng(_p['W'])} waiting would clear in under a month at this pace; after that, the extra {_p['w']['items']} depend on new work arriving.")
prio_subs = {p["sub"] for p in PR}
OTH = [build_other(s) for s in sorted(U, key=lambda k: -U[k]["c"]) if s not in prio_subs]
FR = sorted([r for r in OTH if r["lens"] == "Faster"], key=lambda r: -r["cap"])
MR = [r for r in OTH if r["lens"] == "More"] + [r for r in OTH if r["lens"] == "Better"]

# ---------------------------------------------------------------- cost model
BE_TOT = TOT_C / VAL; BE_U = BE_TOT / TOT_U; MOD_U = TOT_H / TOT_U; BP = TOT_H / BE_TOT
BE_U_ALT = TOT_C / (RATE * ALT) / TOT_U
COVERS = MOD_U >= BE_U

# ---------------------------------------------------------------- page order
ORDER = ["cover", "intro", "summary", "inputs", "method"]
if PATH == "kpi":
    ORDER += [f"kpi{p['i']}" for p in PR]
    if OTH: ORDER.append("others")   # Rule 42: unasked sub-categories show capacity only
else:
    ORDER.append("subcategories")
ORDER += ["breakeven", "stress", "plan", "appendix", "modeled", "realization"]
ROLE = {"cover": "cover", "intro": "intro", "summary": "summary", "inputs": "inputs", "method": "method", "faster": "other",
        "morebetter": "other", "others": "other", "subcategories": "subcategories", "breakeven": "breakeven", "stress": "stress", "plan": "plan",
        "appendix": "appendix", "modeled": "modeled", "realization": "realization"}
ROLES = [ROLE.get(k, "kpi") for k in ORDER]
check_required(ROLES, PATH)
POS = {k: i for i, k in enumerate(ORDER)}
def slide_no(key): return n0(POS[key] + 1)
INPUTS_NO = slide_no("inputs")
for i in range(len(ORDER)): reg(i + 1)

SL = {}
def start(key):
    global P; P = SL.setdefault(key, []); return POS[key]
def src(s, t): tb(s, M, 6150000, CW, 300000, t, 12, MUTED)
def head(s, eye, title, sub):
    tb(s, M, 330000, CW, 300000, eye, 12, EYE, True, ls=2)
    tb(s, M, 560000, CW, 830000, title, 24, INK, False, HF)
    tb(s, M, 1400000, CW, 450000, sub, 14, MUTED)

# ---------------------------------------------------------------- generic table (rows sized by lines_of)
def table(s, y0, cols, data, hh, rh, size=14, total=False, acc_col=None, bottom=None, draw=True, groups=()):
    """cols: [(header, width, align)]. Row heights grow to fit the words; returns the bottom y.
    groups: row indices drawn as group rows (tinted, first two cells bold) that head the rows under them."""
    hdr_l = max(lines_of(nm, 13, w - 200000, BF, True) for nm, w, _ in cols)
    hh = max(hh, int(hdr_l * 13 * 12700 * 1.2 + 60000))
    hs = []
    for i, row in enumerate(data):
        last = total and i == len(data) - 1
        nl = max(lines_of(str(row[j]), size, w - 200000, BF, j == 0 or last or j == acc_col or (i in groups and j == 1)) for j, (_, w, _) in enumerate(cols))
        hs.append(max(rh, int(nl * size * 12700 * 1.2 + 60000)))
    end = y0 + hh + sum(hs)
    if not draw: return end
    if bottom and end > bottom: ERR.append(f"slide {s + 1}: table runs to {end}, limit {bottom}")
    sh(s, "rect", M, y0, CW, hh, NAVY); x = M
    for nm, w, al in cols:
        tb(s, x + 100000, y0 + 20000, w - 200000, hh - 40000, nm, 13, "FFFFFF", True, align=al); x += w
    yy = y0 + hh
    for i, row in enumerate(data):
        last = total and i == len(data) - 1
        fill = "FBEBD6" if last else (GROUPF if i in groups else ((CARD if (i - max([g for g in groups if g < i], default=-1)) % 2 else "F4F6F9") if groups else (CARD if i % 2 == 0 else "EEF1F6")))
        sh(s, "rect", M, yy, CW, hs[i], fill); x = M
        for j, (nm, w, al) in enumerate(cols):
            tb(s, x + 100000, yy + 20000, w - 200000, hs[i] - 40000, row[j], size, ACC if j == acc_col else INK,
               j == 0 or last or j == acc_col or (i in groups and j == 1), align=al); x += w
        yy += hs[i]
    return end

def fit_rows(cols, data, y0, hh, rh, size, bottom, keep_last=0):
    """Largest number of leading rows that fit above bottom (keep_last rows always kept)."""
    tail = data[len(data) - keep_last:] if keep_last else []
    body = data[:len(data) - keep_last] if keep_last else data
    for n in range(len(body), -1, -1):
        if table(None, y0, cols, body[:n] + tail, hh, rh, size, draw=False) <= bottom: return n
    return 0

def chain(s, x, y, w, h, steps):
    card(s, x, y, w, h)
    tb(s, x + 180000, y + 140000, w - 360000, 300000, "HOW WE GOT HERE", 12, EYE, True, ls=2)
    rh = (h - 560000) // len(steps)
    for j, t in enumerate(steps):
        yy = y + 500000 + j * rh; last = j == len(steps) - 1
        sh(s, "rect", x + 180000, yy + (rh - 60000 - 360000) // 2, 360000, 360000, ACC if last else NAVY, text=str(j + 1), size=12,
           color="FFFFFF", bold=True, align="center")
        tb(s, x + 620000, yy, w - 800000, rh - 60000, t, 13, ACC if last else INK, last)

def kpi_slide(s, eye, title, sub, kpi, rng, rng_lab, lever, lever_line, ctitle, items, maxv, fmt, hlf, caption, steps, band, srct, nt):
    head(s, eye, title, sub)
    y = 1850000; ch = 3200000; c1 = 3300000; c2 = 4400000; c3 = CW - c1 - c2 - 400000
    card(s, M, y, c1, ch, line=ACC); w = c1 - 360000
    # KPI name: largest size that fits the 700,000 EMU box; if none does, drop the unit detail in brackets
    short_k = re.sub(r"\s*\(([^)]*,\s*)?([^,)]*)\)$", r" (\2)", kpi)
    for cand in (kpi, short_k):
        ksz = next((z for z in (16, 14, 13) if lines_of(cand, z, w, BF, True) * z * 12700 * 1.2 + 91440 <= 700000), None)
        if ksz: kpi = cand; break
    if not ksz: ksz = 13
    tb(s, M + 180000, y + 120000, w, 300000, "KPI", 12, EYE, True, ls=2)
    tb(s, M + 180000, y + 400000, w, 700000, kpi, ksz, INK, True)
    tb(s, M + 180000, y + 1120000, w, 300000, "SCENARIO RANGE", 12, MUTED, True, ls=1)
    tb(s, M + 180000, y + 1370000, w, 480000, rng, 26 if fits(rng, 26, w, True) else 20, ACC, True)
    tb(s, M + 180000, y + 1840000, w, 300000, rng_lab, 12, MUTED)
    tb(s, M + 180000, y + 2180000, w, 300000, "LEVER", 12, EYE, True, ls=1)
    sh(s, "roundRect", M + 180000, y + 2460000, 1300000, 340000, NAVY, text=lever, size=12, color="FFFFFF", bold=True, align="center")
    tb(s, M + 180000, y + 2830000, w, 360000, lever_line, 12, MUTED)
    x2 = M + c1 + 200000
    hbars(s, x2, y, c2, ch, ctitle, items, maxv, fmt, hlf, labw=1900000)
    tb(s, x2 + 150000, y + 2560000, c2 - 300000, 560000, caption, 12, MUTED)
    chain(s, x2 + c2 + 200000, y, c3, ch, steps)
    sh(s, "rect", M, 5230000, CW, 780000, NAVY, text=band, size=14, color="FFFFFF")
    src(s, srct); notes(s, nt)

# ---------------------------------------------------------------- per-lens wording
def eff_str(p, short=False):
    sl = p["slots"]["effort"]; v = sl["value"]
    if is_minutes(sl): return f"{ng(v)} min" if short else f"{ng(v)} {plural(v, 'minute', 'minutes')}"
    return f"{ng(v)} hrs" if short else f"{ng(v)} {plural(v, 'hour', 'hours')}"
def per_hour(p):
    sl = p["slots"]["effort"]
    if is_minutes(sl) and sl["value"] < 60 and abs(60 / sl["value"] - round(60 / sl["value"])) < 1e-9: return 60 / sl["value"]
    return None
def asm(sl): return " (assumed)" if sl and sl["assumed"] else ""

def p_move(p, r=None):
    """KPI move as a short phrase (shared pages)."""
    r = REC if r is None else r; W = p["w"]; v = p["val"](r)
    if p["lens"] == "More": return f"+{ng(v)} {W['items']}"
    if p["lens"] == "Faster": return f"{ng(p['before'])} → {nu(v, p['unit'])}"
    if p["lens"] == "Better": return f"{ng(p['rate'])} → {ng(v)}{sym(p['unit'])}"
    return f"+{ng(v)} {W['items']} in-house"

def few(v, W, key):
    """Rule 40: a count under one reads as words, never as 0 or 0.1."""
    return f"less than one {W['item']}" if v < 1 else f"{ng(v)} {W[key]}"
def p_title(p):
    W = p["w"]; v = p["val"](REC)
    if p["lens"] == "More" and v < 1:
        return f"Cowork's {W['work_short']} work could add less than one {W['item']} a month at today's use"
    if p["lens"] == "More":
        if p["headline"] == "backlog":
            return f"Cowork's {W['work_short']} work could clear the {ng(p['W'])}-{W['item']} backlog in about {n0(p['W'] / v)} months"
        if p["headline"] == "level":
            return f"Cowork's {W['work_short']} work could lift {W['kpi_items']} from {ng(p['V'])} to about {n0(p['V'] + v)} a month"
        return f"Cowork's {W['work_short']} work could clear about {n0(v)} {W['kpi_items']} a month"
    if p["lens"] == "Faster":
        return f"Cowork's {W['work_short']} work could cut a {ng(p['before'])}-{unit_one(p['unit'])} {W['item']} to about {nu(v, p['unit'])}"
    if p["lens"] == "Better":
        if p["lower"]: return f"Cowork's {W['work_short']} work could bring {W['kpi']} down from {ng(p['rate'])}{sym(p['unit'])} to about {ng(v)}{sym(p['unit'])}"
        return f"Cowork's {W['work_short']} work could lift {W['kpi']} from {ng(p['rate'])}{sym(p['unit'])} to about {ng(v)}{sym(p['unit'])}"
    return f"Cowork's {W['work_short']} work could bring about {ng(v)} {W['items']} a month in-house"

def p_tile(p):
    """Rule 45: the tile's big figure is the change from today; the label gives before -> after."""
    W = p["w"]; v = p["val"](REC); A = ARW
    if p["lens"] == "More":
        if v < 1: return "<1", f"More {W['count_label']} a month (scenario)"
        if p["headline"] == "level": return f"+{ng(v)}", f"{cap1(W['count_label'])} a month: {ng(p['V'])} {A} {ng(p['V'] + v)} (scenario)"
        return f"+{ng(v)}", f"{cap1(W['count_label'])} a month; {ng(p['W'])} {W['waiting_word']} cleared in about {n0(p['W'] / v)} months"
    if p["lens"] == "Faster":
        per = "" if unit_clean(p["unit"]).lower() in W["kpi"].lower() else f" per {W['item']}"
        return p_delta(p, short=True), f"{cap1(W['kpi'])}{per}: {ng(p['before'])} {A} {nu(v, p['unit'])} (scenario)"
    if p["lens"] == "Better":
        u = sym(p["unit"])
        return p_delta(p), f"{cap1(W['kpi'])}: {ng(p['rate'])}{u} {A} {ng(v)}{u} (scenario)"
    return f"+{ng(v)}", f"{cap1(W['items'])} brought in-house a month, about {usd(p['spend'](REC))} of outside spend (scenario)"

def p_tile_old(p):
    W = p["w"]; v = p["val"](REC)
    if p["lens"] == "More":
        if p["headline"] == "level": return f"+{ng(v)}", f"{cap1(W['count_label'])} a month, from {ng(p['V'])} to {ng(p['V'] + v)} (scenario)"
        return f"+{ng(v)}", f"{cap1(W['count_label'])} a month; {ng(p['W'])} {W['waiting_word']} cleared in about {n0(p['W'] / v)} months"
    if p["lens"] == "Faster":
        return f"{nu(v, p['unit'])}", f"{cap1(W['kpi'])} per {W['item']}, from {nu(p['before'], p['unit'])} without Cowork (scenario)"
    if p["lens"] == "Better":
        return (f"{ng(v)}%" if is_pct(p["unit"]) else ng(v)), f"{cap1(W['kpi'])}, from {ng(p['rate'])}{sym(p['unit'])} without Cowork (scenario)"
    return f"+{ng(v)}", f"{cap1(W['items'])} brought in-house a month, about {usd(p['spend'](REC))} of outside spend (scenario)"

MINUS = "\u2212"
def p_delta_n(p, r=None):
    """Rule 45: the KPI move as a signed change from today (number only, rounded as shown)."""
    r = REC if r is None else r; v = p["val"](r)
    if p["lens"] == "Faster": return round(p["before"] - v, 2)
    if p["lens"] == "Better": return round(abs(v - p["rate"]), 2)
    return v
def p_delta(p, r=None, short=False):
    """Signed change with its unit: '+70 candidate screens a month', '-1.5 days per finalist', '+12 pts'."""
    W = p["w"]; d = p_delta_n(p, r)
    if p["lens"] == "More": return f"+{ng(d)}" if short else (f"+{ng(d)} {W['items']} a month" if d >= 1 else f"less than one more {W['item']} a month")
    if p["lens"] == "Faster": return f"{MINUS}{nu(d, p['unit'])}" + ("" if short else f" per {W['item']}")
    if p["lens"] == "Better":
        sg = MINUS if p["lower"] else "+"
        return f"{sg}{ng(d)} pts" if is_pct(p["unit"]) else f"{sg}{ng(d)}{sym(p['unit'])}"
    return f"+{ng(d)}" if short else f"+{ng(d)} {W['items']} in-house a month"
def p_title_part(p):
    """Summary title clause in delta terms."""
    W = p["w"]; d = p_delta_n(p)
    if p["lens"] == "More": return f"add about {ng(d)} {W['summary']} a month" if d >= 1 else f"add less than one {W['item']} a month"
    if p["lens"] == "Faster": return f"cut {nu(d, p['unit'])} per {W['item']}"
    if p["lens"] == "Better":
        u = " points" if is_pct(p["unit"]) else sym(p["unit"])
        return f"{'cut' if p['lower'] else 'lift'} {W['kpi']} by {ng(d)}{u}"
    return f"bring about {ng(d)} {W['items']} in-house a month"
def p_explain(p):
    """Summary finding for one KPI: what Cowork did, the capacity, the delta and the before -> after."""
    W = p["w"]; v = p["val"](REC); h = n0(p["h"])
    if p["lens"] == "More":
        t = (f"{cap1(W['count_label'])}: Cowork did {h} hours of {W['work']} work. With {REC_S} of that time going back into {W['work_short']} at {eff_str(p)} per {W['item']}, "
             + (f"that is about {ng(v)} more a month" if v >= 1 else f"that is less than one more {W['item']} a month"))
        if p["headline"] == "level" and v >= 1: t += f" ({ng(p['V'])} {ARW} {ng(p['V'] + v)})"
        elif "W" in p and v >= 1: t += f", clearing the {ng(p['W'])} {W['waiting_word']} in about {n0(p['W'] / v)} months"
        return t + "."
    if p["lens"] == "Faster":
        return (f"{cap1(W['kpi'])}: Cowork did {h} hours of {W['work']} work. With {REC_S} of that time going back into {W['work_short']}, the team has {pc(p['cap'](REC))} more capacity, "
                f"so each {W['item']} could take {nu(p_delta_n(p), p['unit'])} less ({ng(p['before'])} {ARW} {nu(v, p['unit'])}).")
    if p["lens"] == "Better":
        u = sym(p["unit"])
        return (f"{cap1(W['kpi'])}: Cowork did {h} hours of {W['work']} work. With {REC_S} of that time going back into {W['work_short']}, the team has {pc(p['cap'](REC))} more capacity "
                f"for the list: {p_delta(p)} ({ng(p['rate'])}{u} {ARW} {ng(v)}{u}).")
    return cap1(p_finding(p, True))
ARW = "\u2192"

def p_phrase(p, r):
    """Short phrase for titles and the summary band."""
    W = p["w"]; v = p["val"](r)
    if p["lens"] == "More": return few(v, W, "summary")
    if p["lens"] == "Faster": return f"{art(ng(p['before']))} {ng(p['before'])}-{unit_one(p['unit'])} {W['item']} in {nu(v, p['unit'])}"
    if p["lens"] == "Better": return f"{W['kpi']} from {ng(p['rate'])}{sym(p['unit'])} to about {ng(v)}{sym(p['unit'])}"
    return f"{ng(v)} {W['items']} in-house"

def p_finding(p, first):
    W = p["w"]; v = p["val"](REC)
    if p["lens"] == "More":
        if first:
            return (f"More {W['summary']}: Cowork did {n0(p['h'])} hours of {W['work']} work. With {REC_S} of that time going back into {W['work_short']} and {eff_str(p)} per {W['item']}, "
                    f"that is about {few(v, W, 'kpi_items').replace(' ' + W['kpi_items'], ' more ' + W['kpi_items']) if v >= 1 else few(v, W, 'kpi_items') + ' more'} a month.")
        return f"{few(v, W, 'summary')} more a month at {eff_str(p)} each" if v < 1 else f"{ng(v)} more {W['summary']} a month at {eff_str(p)} each"
    if p["lens"] == "Faster":
        t = f"{art(ng(p['before']))} {ng(p['before'])}-{unit_one(p['unit'])} {W['item']} could take {nu(v, p['unit'])}, with {pc(p['cap'](REC))} more capacity"
        return (f"{cap1(W['kpi'])}: Cowork did {n0(p['h'])} hours of {W['work']} work; " + t + ".") if first else t
    if p["lens"] == "Better":
        t = f"{W['kpi']} could move from {ng(p['rate'])}{sym(p['unit'])} to {ng(v)}{sym(p['unit'])}"
        return (f"{cap1(W['kpi'])}: Cowork did {n0(p['h'])} hours of {W['work']} work; " + t + ".") if first else t
    t = f"about {ng(v)} {W['items']} a month brought in-house at {eff_str(p)} each"
    return (f"Outside spend: Cowork did {n0(p['h'])} hours of {W['work']} work; " + t + ".") if first else t

def limit_lines(p):
    W = p["w"]
    if not p["capped"]:
        return (f"- The {p['u']} people spend {share_words(p['share']['value'])} on it: {p['u']} x {HOURS_MONTH} x {pc(p['share']['value'])} = {n0(p['own'])} hours a month. "
                f"Cowork's {n1(p['h'])} hours fit inside that, so all of it can count.")
    return (f"- The {p['u']} people spend {share_words(p['share']['value'])} on it: {p['u']} x {HOURS_MONTH} x {pc(p['share']['value'])} = {n0(p['own'])} hours a month. "
            f"Cowork's {n1(p['h'])} hours are more than that; only the team's own {n0(p['own'])} hours can be freed, so {n0(p['own'])} hours count. "
            f"The assisted hours themselves are left as the export shows them.")

def share_words(v):
    return {0.05: "under half a day a week", 0.1: "about half a day a week", 0.2: "about a day a week", 0.4: "about two days a week",
            0.3: "about a day and a half a week", 0.6: "most of the week"}.get(round(v, 2), f"about {pc(v)} of their time")

def p_math(p, r, full=True):
    """Worked math lines (Rule 28) for one scenario."""
    W = p["w"]; c = p["counted"]; v = p["val"](r); rs = pc(r)
    out = [f"- {rs} of it goes into other work: {n1(c)} x {rs} = {n1(c * r)} hours."]
    if p["lens"] == "More":
        ph = per_hour(p)
        if ph: out.append(f"- At {eff_str(p)} per {W['item']}, {ng(ph)} an hour: {n1(c * r)} x {ng(ph)} = {ng(v)} more {W['items']} a month.")
        else: out.append(f"- At {eff_str(p)} per {W['item']}: {n1(c * r)} / {ng(p['eh'])} = {ng(v)} more {W['items']} a month.")
        if p["headline"] == "level": out.append(f"- From {ng(p['V'])} a month today to {ng(p['V'])} + {ng(v)} = {ng(p['V'] + v)}.")
        elif "W" in p: out.append(f"- {ng(p['W'])} {W['waiting_word']} / {ng(v)} a month = about {n0(p['W'] / v)} months to clear, if no new {W['items']} are added faster than today.")
    elif p["lens"] == "Faster":
        cap = p["cap"](r) * 100
        out.append(f"- {n1(c * r)} on top of the team's {n0(p['own'])} hours is {n0(cap)}% more capacity.")
        out.append(f"- {n0(100 + cap)} {W['items']} clear in the time 100 took, so each takes 100 / {n0(100 + cap)} = {n0(10000 / (100 + cap))}% of the time it took before, {n0(100 - 10000 / (100 + cap))}% less.")
        out.append(f"- A {ng(p['before'])}-{unit_one(p['unit'])} {W['item']} takes {ng(p['before'])} x {n0(10000 / (100 + cap))}% = about {nu(v, p['unit'])}.")
    elif p["lens"] == "Better":
        cap = p["cap"](r) * 100; u = sym(p["unit"])
        out.append(f"- {n1(c * r)} on top of the team's {n0(p['own'])} hours is {n0(cap)}% more capacity for checks and follow-up.")
        if p["lower"]:
            raw = p["rate"] * 100 / (100 + cap)
            out.append(f"- {n0(100 + cap)} items get the full check in the time 100 did, so the rate falls to {ng(p['rate'])} x 100 / {n0(100 + cap)} = {n1(raw)}{u}.")
        else:
            raw = p["rate"] * (1 + cap / 100)
            out.append(f"- Out of every 100, about {ng(p['rate'])} meet the standard today. {n0(cap)}% more capacity covers {n0(cap)}% more: {ng(p['rate'])} + {n0(cap)}% of {ng(p['rate'])} = {n1(raw)}.")
        if abs(raw - v) > 1e-6: out.append(f"- Limited by the whole list ({ng(p['target'])}{u}): {ng(v)}{u}." if 'target' not in p['slots'] else f"- Limited by the owner's standard of {ng(p['target'])}{u}: {ng(v)}{u}.")
    else:
        out.append(f"- At {eff_str(p)} per {W['item']}: {n1(c * r)} / {ng(p['eh'])} = {n1(c * r / p['eh'])} {W['items']} could come in-house; up to {n1(p['ovm'])} a month are sent outside today, so {ng(v)} count.")
        out.append(f"- {ng(v)} x {usd(p['cost'])} outside cost per {W['item']} = {usd(p['spend'](r))} a month of outside spend.")
    return out

def inputs_used(p):
    W = p["w"]; sh_ = p["share"]
    xs = [f"Inputs used: {p['u']} people used Cowork for {W['work']} (usage export)."]
    xs.append(f"Time on it: {share_words(sh_['value'])} ({'assumed: not answered' if sh_['assumed'] else 'your answer'}).")
    for nm, sl in p["slots"].items():
        lab = slot_label(p, nm)
        if sl["assumed"]: xs.append(f"{cap1(lab)}: {slot_val(p, nm)}, assumed from the library default because it was not answered.")
        else:
            raw = sl["answer"] or slot_val(p, nm)
            xs.append(f"{cap1(lab)}: {raw}" + (f", modeled at {slot_val(p, nm)}" if raw.strip() != slot_val(p, nm) else "") + " (your answer).")
    xs.append(f"{REC_S} of freed time back in the work ({REC_NOTE}).")
    if p["kpi"]["custom"]: xs.append("This KPI was typed in the session; its questions were written for this session and are not from the library.")
    return " ".join(xs)

def slot_label(p, nm):
    W = p["w"]; sl = p["slots"][nm]
    return {"effort": f"{'team ' if p.get('shared') else ''}{'minutes' if is_minutes(sl) else 'hours'} per {W['item']}", "waiting": f"{W['items']} {W['waiting_word']}",
            "volume": (f"{W['items']} per person a {unit_period(sl['unit'])}" if sl.get('each') is not None else f"{W['items']} a month"), "cycle": f"{p.get('unit', 'days')} per {W['item']}", "hands_on": f"hands-on hours per {W['item']}",
            "rate": f"{W['kpi']} today", "target": "target", "outside_cost": f"outside cost per {W['item']}",
            "outside_volume": f"{W['items']} sent outside"}[nm]
def slot_val(p, nm):
    sl = p["slots"][nm]; v = sl["value"]
    if nm in ("effort", "hands_on"): return eff_str(p) if nm == "effort" else f"{ng(v)} {plural(v, 'hour', 'hours')}"
    if nm == "cycle": return f"{nu(v, p['unit'])}"
    if nm in ("rate", "target"): return f"{ng(v)}{sym(p['unit'])}"
    if nm == "outside_cost": return usd(v)
    if nm == "outside_volume": return f"{ng(v)} ({sl['unit'] or 'count per year'})"
    if nm == "volume" and sl.get("each") is not None:
        return f"{ng(sl['each'])} x {p['u']} people = {ng(kround(per_month(v, sl['unit']), 'count'))} a month"
    return ng(v)
def slot_use(p, nm):
    W = p["w"]
    return {"effort": f"turns freed hours into extra {W['items']}", "waiting": "months to clear the work waiting", "volume": "the starting level",
            "cycle": "the starting time", "hands_on": "speaker notes only", "rate": "the starting rate", "target": "the most the rate can reach",
            "outside_cost": "outside spend avoided", "outside_volume": "the most that can come in-house"}[nm]

# ---------------------------------------------------------------- slides
DAYWK = share_words(OTHER_SHARE); DAYWK_SHORT = DAYWK.replace("about ", "")
FIRST_KPI = POS[[k for k in ORDER if ROLES[POS[k]] in ("kpi", "subcategories")][0]] + 1
LAST_KPI = POS[[k for k in ORDER if ROLES[POS[k]] in ("kpi", "other", "subcategories")][-1]] + 1
reg(TOT_U); group_words = USERS if UQ else f"the {USERS}"
EACH_USER = f"each Cowork user ({UQ}{TOT_U:,})" if UQ else f"each of the {USERS}"

# ----- cover
s = start("cover")
tb(s, 609600, 1150000, 8000000, 300000, f"COWORK BUSINESS CASE, {PERIOD_EYE}", 12, GOLD, True, ls=2)
if PATH == "kpi":
    ct = f"What Cowork changes for {group_words}: {words_n(len(PR))} KPI{'s' if len(PR) != 1 else ''} and the cost behind {'them' if len(PR) != 1 else 'it'}"
    cs = f"{cap1(join(p['w']['cover'] for p in PR))}, modeled from your inputs at {usd(RATE)} an hour and {REC_S} of freed time back in the work."
else:
    ct = f"What Cowork changes for {group_words}: extra capacity by sub-category and the cost behind it"
    cs = f"Extra capacity for each of {words_n(len(U))} sub-categories, modeled from your inputs at {usd(RATE)} an hour and {REC_S} of freed time back in the work."
tb(s, 609600, 1550000, 8000000, 2400000, ct, 30, "FFFFFF", False, HF)
tb(s, 609600, 4100000, 8000000, 1000000, cs, 16, "DDE3EC")
tb(s, 609600, 5750000, 8000000, 330000, "Draft for review, built with the Cowork business value tool", 12, "A9B4C4")
notes(s, "\n".join([
    f"Scope: {USERS} between {PERIOD_AND}. Cowork users: {USERS_SRC}. The deck does not state a total group size: the export does not hold one.",
    f"Inputs given in this session: loaded labor rate {usd(RATE)} an hour ({RATE_NOTE}); {REC_S} of freed time back in the work ({REC_NOTE}; {MIN_S} is the minimum allowed); "
    + (f"priority sub-categories {join(p['sub'] for p in PR)}." if PATH == "kpi" else "path: skip KPIs, so no KPI questions were asked."),
    f"Slide {INPUTS_NO} lists every input, how it was modeled and where it is used. "
    + ("KPI figures are scenarios; measured results replace them at Day 90. The cost check follows the KPI slides." if PATH == "kpi" else
       "Capacity figures are derived; KPIs are added later through the measurement plan. The cost check follows the sub-category table.")]))

# ----- summary
s = start("summary")
if PATH == "kpi":
    # Rule 45: the title states each KPI's change from today
    if all(p["lens"] == "More" for p in PR):
        lead = "Cowork could add " + join((f"about {ng(p_delta_n(p))} {p['w']['summary']}" if p_delta_n(p) >= 1 else f"less than one {p['w']['item']}") for p in PR) + " a month"
    else:
        lead = "Cowork could " + join(p_title_part(p) for p in PR)
    st = pick([lead,
               f"Cowork could move {words_n(len(PR))} KPI{'s' if len(PR) != 1 else ''}: " + ", ".join(f"{p_delta(p)}" for p in PR),
               f"Cowork could move {words_n(len(PR))} KPI{'s' if len(PR) != 1 else ''} at today's use"], 24, CW, False, HF, 2)
    head(s, "SUMMARY", st, f"Your inputs: {usd(RATE)} an hour, {REC_S} of freed time back in the work. Figures are scenarios; slide {INPUTS_NO} lists every input.")
    tiles = [p_tile(p) for p in PR]
else:
    top3 = sorted(U.values(), key=lambda d: -d["c"])[:3]
    def capx(d, sh_=OTHER_SHARE): o = own_time(d["u"], sh_); return min(d["h"], o) * REC / o
    caps = [capx(d) for d in top3]
    st = f"Cowork added capacity for {n0(min(caps) * 100)}% to {n0(max(caps) * 100)}% more work in the three largest sub-categories"
    head(s, "SUMMARY", st, f"Your inputs: {usd(RATE)} an hour, {REC_S} of freed time back in the work. Team time assumed at {DAYWK}; slide {INPUTS_NO} lists every input.")
    tiles = [(f"+{n0(capx(d) * 100)}%", f"{d['sub']}: more capacity at {DAYWK} on the work") for d in top3]
tiles.append((usd(TOT_C), f"Cost, {DAYS} days; covered if each Cowork user gets back {n1(BE_U)} hours a month"))
nt_ = len(tiles); tw = (CW - (nt_ - 1) * 150000) / nt_
for i, (f, l) in enumerate(tiles):
    sh(s, "rect", M + i * (tw + 150000), 1850000, tw, 1350000, CARD, paras=[{"text": f, "sizePt": 30 if fits(f, 30, tw, True) else 24, "bold": True, "color": NAVY},
                                                                      {"text": l, "sizePt": 13, "color": INK}], shadow=SHD)
cost_find = (f"Cost: with {REC_S} of freed time back in the work, {EACH_USER} must get back {n1(BE_U)} hours a month to cover {usd(TOT_C)}. "
             f"Cowork's modeled work today is {n0(MOD_U)} hours per Cowork user" + ("." if COVERS else ", below that, so the modeled work does not cover the cost."))
if PATH == "kpi":
    finds = [p_explain(p) for p in PR[:2]]   # Rule 45: explain at most two KPIs; the tiles carry the rest
    if len(PR) == 1 and (FR or MR):
        finds.append(f"Other sub-categories: {words_n(len(OTH))} more are shown as capacity only, at three levels of team time (slide {slide_no('others')}).")
    finds.append(cost_find)
else:
    finds = [f"Cowork did {n0(TOT_H)} hours of work across {words_n(len(U))} sub-categories. {n0(TOT_H * REC)} of those hours ({REC_S}) go back into the same work.",
             f"The sub-category table (slide {slide_no('subcategories')}) shows extra capacity at {SKIP_S} team time, with a suggested KPI for each.",
             cost_find]
fy = 3420000; fgap = (6050000 - fy) // max(len(finds), 3)
for i, t in enumerate(finds):
    y = fy + i * fgap
    tb(s, M, y, 450000, fgap - 60000, str(i + 1), 22, ACC, True, HF)
    tb(s, M + 500000, y, CW - 500000, fgap - 60000, t, 14 if lines_of(t, 14, CW - 500000) <= 3 else 13, INK)
    if lines_of(t, 13, CW - 500000) * 13 * 12700 * 1.2 + 91440 > fgap - 60000: ERR.append(f"slide 3: finding {i + 1} too long for its space")
src(s, f"Cowork work and cost: usage export{SYN}. Inputs: session answers (slide {INPUTS_NO}). "
    + ("KPI figures: scenarios. " if PATH == "kpi" else "Capacity: derived. ") + "Break-even: derived.")
nl = [f"How each figure on this slide is built. Inputs: {REC_S} of freed time back in the work ({REC_NOTE}), {usd(RATE)} an hour ({RATE_NOTE}).", ""]
if PATH == "kpi":
    for j, p in enumerate(PR):
        t = p_tile(p)
        nl += [f"{j + 1}. {t[0]} {p['w']['summary']}" if p["lens"] == "More" else f"{j + 1}. {t[0]}: {t[1]}",
               f"- Cowork did {n1(p['h'])} hours of {p['w']['work']} work (usage export).", limit_lines(p)] + p_math(p, REC) + [""]
    alt_line = f"At {ALT_WORD}: " + "; ".join(f"{p['w']['label']} {p_move(p, ALT)}" for p in PR) + "."
else:
    alt_line = ""
    for j, d in enumerate(top3):
        o = own_time(d["u"], OTHER_SHARE)
        nl += [f"{j + 1}. {d['sub']}: Cowork did {n1(d['h'])} hours. The {d['u']} people at {DAYWK}: {d['u']} x {HOURS_MONTH} x {SHARE_S} = {n0(o)} hours (assumed). "
               f"{n1(min(d['h'], o))} x {REC_S} = {n1(min(d['h'], o) * REC)} hours count; {n1(min(d['h'], o) * REC)} on top of {n0(o)} is {n0(capx(d) * 100)}% more capacity."]
nl += [f"{len(tiles)}. Cost: each freed hour is worth {usd(RATE)} x {REC_S} = {usd(VAL)}. {usd2(TOT_C)} / {usd(VAL)} = {n1(BE_TOT)} freed hours a month cover it; "
       f"across {n0(TOT_U)} users, {n1(BE_U)} hours each. Cowork's modeled work: {n1(TOT_H)} hours / {n0(TOT_U)} = {n1(MOD_U)} hours per user.",
       "", (alt_line + " " if alt_line else "") + f"Break-even at {ALT_WORD}: {usd(TOT_C)} / {usd(RATE * ALT)} / {n0(TOT_U)} = {n1(BE_U_ALT)} hours per user."]
notes(s, "\n".join(nl))

# ----- inputs
s = start("inputs")
def essential(p, nm):
    """The inputs the KPI slide's own math uses; the rest can sit in the notes when space runs out."""
    if nm == "hands_on": return False
    if p["lens"] == "More" and nm in ("volume", "waiting"):
        return (nm == "volume") == (p["headline"] == "level")
    return True
def flat_rows():
    out = []
    for p in PR:
        W = p["w"]; lab = W["label"]
        k = f"Slide {slide_no('kpi%d' % p['i'])}: "   # Rule 45: slide number plus what the input does there
        out.append((f"{lab}: KPI", p["kpi"]["answer"], f"{cap1(p['lens'].lower())} lever" + ("; typed KPI" if p["kpi"]["custom"] else ""), k + "the KPI this work moves", "kpi", lab, True))
        sa = p["share"]
        out.append((f"{lab}: share of time on it", sa["answer"] or "Not answered", f"{n0(p['own'])} hrs a month ({p['u']} people)" + (" (assumed)" if sa["assumed"] else ""),
                    k + "caps the Cowork hours that count" + ("; sets " + W["items"] + " done today" if p["lens"] == "More" and p["headline"] == "backlog" and "V" not in p else ""), "share", lab, True))
        for nm, sl in p["slots"].items():
            out.append((f"{lab}: {slot_label(p, nm)}", sl["answer"] or "Not answered", slot_val(p, nm) + asm(sl),
                        "Speaker notes only" if nm == "hands_on" else k + slot_use(p, nm), nm, lab, essential(p, nm)))
    return out
def grouped_rows():
    """Rule 45, three sub-categories: each sub-category's KPI row (its name, the KPI, the lever, the slide) heads its inputs,
    so the inputs drop the label in front and the slide number is said once per sub-category."""
    out = []
    for p in PR:
        W = p["w"]; lab = p["sub"]
        out.append((p["sub"], "KPI: " + p["kpi"]["answer"], f"{cap1(p['lens'].lower())} lever" + ("; typed KPI" if p["kpi"]["custom"] else ""),
                    f"Slide {slide_no('kpi%d' % p['i'])}: the KPI this work moves", "kpi", lab, True))
        sa = p["share"]
        out.append(("Share of time on it", sa["answer"] or "Not answered", f"{n0(p['own'])} hrs a month ({p['u']} people)" + (" (assumed)" if sa["assumed"] else ""),
                    "Caps the Cowork hours that count" + ("; sets " + W["items"] + " done today" if p["lens"] == "More" and p["headline"] == "backlog" and "V" not in p else ""), "share", lab, True))
        for nm, sl in p["slots"].items():
            out.append((cap1(glabel(p, nm)), sl["answer"] or "Not answered", slot_val(p, nm) + asm(sl),
                        "Speaker notes only" if nm == "hands_on" else cap1(slot_use(p, nm)), nm, lab, essential(p, nm)))
    return out
def glabel(p, nm):
    """Grouped label: the sub-category is named in the row above, and a volume's period is in the answer and the model."""
    if nm == "volume" and p["slots"][nm].get("each") is not None: return f"{p['w']['items']} per person"
    return slot_label(p, nm)
if PATH == "kpi":
    data = flat_rows()
else:
    data = [("Path", "Skip KPIs", "Capacity and cost deck", "Every slide: capacity and cost only", "path", "", True),
            ("Team time on each sub-category", "Not asked", f"{SKIP_S} (assumed)", f"Slide {slide_no('subcategories')}: capacity for each sub-category", "share", "", True)]
n_inputs = 2 + len(data)
ttl_in = (f"Your {n0(n_inputs)} inputs set where each KPI starts, how far it can move and what Cowork must save to cover its cost" if PATH == "kpi"
          else f"Your {n0(n_inputs)} inputs set the capacity for each sub-category and what Cowork must save to cover its cost")
ttl_in2 = f"Your {n0(n_inputs)} inputs drive every KPI figure and the cost check in this deck"
sub_in = f"Every slide also uses {usd(RATE)} an hour (cost check only) and {REC_S} of freed time back in the work ({'recommended' if REC_SRC == 'default' else 'your answer'})."
Y_IN = 1850000   # top of the inputs table; 1,450,000 under a one-line title when three sub-categories need the room
cols = [("Input", 3000000, "left"), ("Your answer", 2400000, "left"), ("Modeled as", 2300000, "left"), ("Used for", CW - 7700000, "left")]
# Try each type size with the standard widths, then with width moved to whichever column wraps most
alt = [("Input", 2800000, "left"), ("Your answer", 2800000, "left"), ("Modeled as", 2100000, "left"), ("Used for", CW - 7700000, "left")]
alt2 = [("Input", 3200000, "left"), ("Your answer", 2900000, "left"), ("Modeled as", 2000000, "left"), ("Used for", CW - 8100000, "left")]
# Grouped (three sub-categories): the answer and its modeled value share one column, so each input stays on one line
GCOLS = [[("Input", a_, "left"), ("Your answer \u2192 modeled as", b_, "left"), ("Used for", CW - a_ - b_, "left")]
         for a_, b_ in ((3300000, 4300000), (3100000, 4400000), (3500000, 4200000), (2900000, 4500000), (3300000, 4000000), (3400000, 4500000))]
def gidx(rows): return [i for i, r in enumerate(rows) if r[4] == "kpi"] if INPUT_GROUPED else []
def disp(r):
    """The cells drawn for one input: four columns, or three when grouped."""
    if not INPUT_GROUPED: return list(r[:4])
    if r[4] == "kpi": return [r[0], f"{r[1]} ({low1(r[2])})", r[3]]
    return [r[0], r[1] if r[1] == r[2] else f"{r[1]} \u2192 {r[2]}", r[3]]
def _fit(rows):
    """Largest type size (13 or 12; never under 12) at which the table fits above the source line;
    at that size, the column widths that leave the most room."""
    cells = [disp(r) for r in rows]
    for z in (13, 12):
        if not INPUT_GROUPED:   # one or two sub-categories: the first size and widths that fit, in the order used before v0.21
            for cc in ((cols,) if z == 13 else (cols, alt, alt2)):
                if table(None, Y_IN, cc, cells, 340000, 230000, z, draw=False) <= 6100000: return z, cc
            continue
        ok = [(table(None, Y_IN, cc, cells, 300000, 230000, z, draw=False, groups=gidx(rows)), k, cc) for k, cc in enumerate(GCOLS)]
        ok = [o for o in ok if o[0] <= 6100000]
        if ok: return z, min(ok, key=lambda o: (o[0], o[1]))[2]
    return None
SHORT = {"share": "share of time", "volume": "volume today", "rate": "rate today", "cycle": "time per item today", "target": "target",
         "outside_cost": "outside cost per item", "outside_volume": "sent outside", "waiting": "waiting today", "effort": "effort per item"}
def _short(r):
    if r[4] not in SHORT: return r
    if INPUT_GROUPED: return (cap1(SHORT[r[4]]),) + tuple(r[1:])
    lab, _, rest = r[0].partition(": ")
    return (f"{lab}: {SHORT[r[4]]}",) + tuple(r[1:])
def place(rows):
    """Never set the table under 12pt. In order: move notes-only rows to the speaker notes, then inputs the KPI slides
    do not use (said on the slide), then short generic input labels (full names in the notes)."""
    moved, fit = [], _fit(rows)
    if not fit:
        moved = [r for r in rows if r[4] == "hands_on"]; rows = [r for r in rows if r[4] != "hands_on"]; fit = _fit(rows)
    if not fit and any(not r[6] for r in rows):
        moved += [r for r in rows if not r[6]]; rows = [r for r in rows if r[6]]; fit = _fit(rows)
    if not fit:
        long_rows = rows; rows = [_short(r) for r in rows]; fit = _fit(rows)
        if fit: moved = moved + [("Full input names", "; ".join((f"{r[5]}: {low1(r[0])}" if INPUT_GROUPED and r[4] != "kpi" else r[0]) for r in long_rows if r[4] != "kpi"), "", "", "names", "", True)]
        if not fit and INPUT_GROUPED:
            # Last step, so nothing runs off the slide: answered inputs go to the notes from the bottom up (never a KPI
            # or a share-of-time row), with their full names; the source line says how many.
            keep, keep_long = list(rows), list(long_rows)
            for j in range(len(rows) - 1, -1, -1):
                if rows[j][4] in ("kpi", "share"): continue
                moved.append(keep_long[j]); del keep[j]; del keep_long[j]
                fit = _fit(keep)
                if fit: break
            if fit:
                rows = keep
                moved.append(("Full input names", "; ".join((f"{r[5]}: {low1(r[0])}" if r[4] != "kpi" else r[0]) for r in keep_long if r[4] != "kpi"), "", "", "names", "", True))
    return rows, moved, fit
# Rule 45: up to two sub-categories, one row per input with the sub-category in front. Three (or rows that will not fit
# that way): each sub-category's KPI row heads its inputs, so nothing runs off the slide.
INPUT_GROUPED = PATH == "kpi" and len(PR) >= 3
flat = data
data, moved_rows, fit = place(grouped_rows() if INPUT_GROUPED else flat)
if not fit and PATH == "kpi" and not INPUT_GROUPED:
    INPUT_GROUPED = True; data, moved_rows, fit = place(grouped_rows())
def cost_of(moved, fit): return 3 if not fit else (2 if any(r[4] == "names" for r in moved) else (1 if any(r[4] != "hands_on" for r in moved) else 0))
COMPACT_IN = False
if INPUT_GROUPED and cost_of(moved_rows, fit) > 0 and fits(ttl_in2, 24, CW, False, HF, 1):
    # A one-line title lifts the table 400,000 EMU: tried before any answered input leaves the slide
    Y_IN = 1450000; d2, m2, f2 = place(grouped_rows())
    if cost_of(m2, f2) < cost_of(moved_rows, fit): data, moved_rows, fit, COMPACT_IN = d2, m2, f2, True
    else: Y_IN = 1850000
if COMPACT_IN:
    tb(s, M, 330000, CW, 300000, "YOUR INPUTS AND WHERE THEY ARE USED", 12, EYE, True, ls=2)
    tb(s, M, 560000, CW, 450000, ttl_in2, 24, INK, False, HF)
    tb(s, M, 1010000, CW, 400000, sub_in, 14, MUTED)
else:
    head(s, "YOUR INPUTS AND WHERE THEY ARE USED", pick([ttl_in, ttl_in2], 24, CW, False, HF, 2), sub_in)
sz, cols = fit if fit else (12, GCOLS[0] if INPUT_GROUPED else alt)
if not fit: ERR.append("slide 4: inputs table does not fit at 12pt even with notes-only rows moved to the notes")
table(s, Y_IN, cols, [disp(r) for r in data], 300000 if INPUT_GROUPED else 340000, 230000, size=sz, bottom=6100000, groups=gidx(data))
INPUT_ROWS = list(data)
OFF_TABLE = [r for r in moved_rows if r[4] not in ("hands_on", "names")]   # answered inputs the slide does not show: said on the slide
ranges = [(p["w"]["label"], nm, sl) for p in PR for nm, sl in p["slots"].items() if sl["answer"] and not sl["answer"].lower().startswith("about")]
conv = "; ".join(f"'{sl['answer'].lower()}' modeled as {slot_val(p, nm)}" for p, nm, sl in [(p, nm, sl) for p in PR for nm, sl in p["slots"].items()] if sl["answer"] and not sl["answer"].lower().startswith("about"))
anyasm = any(sl["assumed"] for p in PR for sl in p["slots"].values()) or any(p["share"]["assumed"] for p in PR)
asm_t = "; 'assumed' marks library defaults." if anyasm else "."
off_t = (f" {cap1(words_n(len(OFF_TABLE)))} more input{'s are' if len(OFF_TABLE) != 1 else ' is'} in the speaker notes for space." if OFF_TABLE else "")
if PATH == "skip": src(s, f"Inputs: session answers, {SESS_DATE}. No KPI questions were asked on this path; team time is assumed.")
elif not conv: src(s, pick([f"Inputs: session answers, {SESS_DATE}. No ranges needed converting" + asm_t + off_t,
                            f"Inputs: session answers, {SESS_DATE}." + off_t], 12, CW))
else: src(s, pick([f"Inputs: session answers, {SESS_DATE}. Modeled values: a single value chosen by the tool for each range; {conv}" + asm_t + off_t,
                   f"Inputs: session answers, {SESS_DATE}. Modeled values: a single value chosen by the tool for each range; {conv.split('; ')[0]}" + asm_t + off_t,
                   f"Inputs: session answers, {SESS_DATE}. Modeled values: a single value chosen by the tool for each range" + asm_t + off_t,
                   f"Inputs: session answers, {SESS_DATE}. Modeled values: one value for each range." + off_t], 12, CW))
nl = ["Each row is an input to this case."]
def _mv(r):
    nm = f"{r[5]}, {low1(r[0])}" if INPUT_GROUPED and r[4] not in ("kpi", "names") else r[0]
    return f"{nm}: {r[1]} -> {r[2]}" if r[2] else f"{nm}: {r[1]}"
if moved_rows: nl.append("Kept off the table for space: " + "; ".join(_mv(r) for r in moved_rows) + ".")
if INPUT_GROUPED: nl.append("Each sub-category's first row names its KPI, its lever and the slide it is on; the inputs under it feed that slide.")
if HELD_OUT: nl.append(f"The session named {words_n(len(HELD_OUT) + PICK_MAX)} sub-categories; the case covers the three with the highest Cowork cost. "
                       f"{join(HELD_OUT)} {'show' if len(HELD_OUT) > 1 else 'shows'} capacity only, with the other sub-categories, and {'were' if len(HELD_OUT) > 1 else 'was'} not modeled with a KPI.")
if PATH == "kpi":
    if ranges: nl.append("Ranges were turned into single values: " + "; ".join(f"{sl['answer']} -> {slot_val(p, nm)}" for p in PR for nm, sl in p["slots"].items() if sl["answer"] and not sl["answer"].lower().startswith("about")) + ".")
    nl.append("Team time: " + "; ".join(f"{p['u']} people x {HOURS_MONTH}-hour month x {pc(p['share']['value'])} = {n0(p['own'])} hours ({p['w']['label']})" for p in PR)
              + ". People counts are the distinct users in the usage export.")
    capped = [p for p in PR if p["capped"]]
    nl.append("That time is the limit on freed time: Cowork's hours count only up to the time the team spends on the work. "
              + (f"In this case Cowork's hours sit below the limit for {'all ' + words_n(len(PR)) if len(PR) > 1 else 'the sub-category'}." if not capped else
                 "Cowork's hours are above the limit for " + join(p["w"]["label"] for p in capped) + "; only the team's own time counts there."))
    for p in PR:
        for x in p["notes"]: nl.append(f"{p['w']['label']}: {x}")
        if p["share"]["assumed"]: nl.append(f"{p['w']['label']}: the share of time was not answered; {share_words(OTHER_SHARE)} ({SHARE_S}) is assumed and labelled.")
        if p["kpi"]["custom"]: nl.append(f"{p['w']['label']}: '{p['kpi']['answer']}' was typed in the session; its questions were written for this session and are not from the library.")
nl += [f"The two global inputs are the labor rate ({usd(RATE)}, used only on the cost slides) and the share of freed time that goes back into the work ({REC_S}, applied to every scenario and the break-even). The tool allows {MIN_S} to 100% and recommends {RECD_S}.",
       "No roles are named; people are described by the sub-category they used Cowork for."]
notes(s, "\n".join(nl))

# ----- method
s = start("method")
# Rule 54: the method slide says once which A365 level the case works at
D_ = "Cowork's work is the assisted hours in the usage export: hours of work a person would otherwise have done, as modeled by the product. "   # Rule 3: assisted hours are defined once, here
LEVELS_SUB = pick([D_ + "A365 sorts the work into domain > category > sub-category > use case; this case works at the sub-category level.",
                   D_ + "A365 sorts the work into domain > category > sub-category > use case; this case works at sub-category.",
                   D_ + "A365 levels: domain > category > sub-category > use case; this case works at sub-category."], 14, CW, maxl=2)
if PATH == "kpi":
    head(s, "HOW THE SCENARIOS ARE BUILT", "Each sub-category moves one KPI by doing more, doing it faster or doing it better",
         LEVELS_SUB)
    used = [l for l in ("More", "Faster", "Better", "Avoid") if any(p["lens"] == l for p in PR) or any(r["lens"] == l for r in OTH)]
    cw_card = (CW - (len(used) - 1) * 200000) / len(used)
    cards = []
    for l in used:
        pl = [p for p in PR if p["lens"] == l]; ol = [r for r in OTH if r["lens"] == l]
        names = [p["w"]["summary"] if l == "More" else p["w"]["kpi"] for p in pl]
        if l == "More":
            here = cap1(", ".join(names)) if names else cap1(ol[0]["what"])
            extra = len(ol) if names else len(ol) - 1
            if extra: here += f" and {words_n(extra)} other sub-categor{'ies' if extra > 1 else 'y'}"
            cards.append(("DO MORE", "Hours back in the work ÷ hours per item = extra items a month. Counted up to the team's own time on the work.", here, "Work waiting; the team's own time"))
        elif l == "Faster":
            ex = pl[0] if pl else None
            if ex: cap = ex["cap"](REC); its = ex["w"]["items"]; shrt = ex["w"]["label"]
            else: cap = FR[0]["cap"]; its = FR[0]["items"]; shrt = FR[0]["short"]
            tail_ = f"with {n0(cap * 100)}% more capacity, {n0(100 + cap * 100)} {its} clear in the time 100 did, so each takes {n0(100 - 10000 / (100 + cap * 100))}% less time."
            model = pick([f"{cap1(shrt)}: {tail_}", cap1(tail_)], 14, cw_card - 360000, maxl=3)
            lead = cap1(names[0]) if names else cap1(FR[0]["items"])
            rest = (len(names) - 1 if names else 0) + (len(ol) if names else len(ol) - 1)
            here = lead + (f" and {words_n(rest)} other sub-categor{'ies' if rest > 1 else 'y'}" if rest else "")
            cards.append(("DO FASTER", model, here, "Steps Cowork does not touch"))
        elif l == "Better":
            first = cap1(names[0]) if names else cap1(ol[0]["kpi"])
            rest = len(names) - 1 + len(ol) if names else len(ol) - 1
            cards.append(("DO BETTER", "Coverage of a known list rises by the same share as capacity, up to the whole list.",
                          first + (f" and {words_n(rest)} more" if rest else ""), "The whole list (100%)"))
        else:
            cards.append(("AVOID", "Hours back in the work ÷ hours per item = items brought in-house; times the outside cost per item = spend avoided.",
                          cap1(join(names)), "Work sent outside today"))
else:
    head(s, "HOW CAPACITY IS MEASURED", "Each sub-category gets extra capacity: Cowork's work set against the team's own time on it",
         LEVELS_SUB)
    d0 = top3[0]; o = own_time(d0["u"], OTHER_SHARE)
    cards = [("COWORK DID", "Assisted hours from the usage export, counted up to the team's own time on the work.", f"{d0['sub']}: {n0(d0['h'])} hrs", "The team's own time"),
             ("TEAM'S TIME", f"Users × {HOURS_MONTH} hours × share of time on the work. Not asked on this path, so {SKIP_S} are shown.", f"{d0['u']} people at {SHARE_S}: {n0(o)} hrs", "Assumed until asked"),
             ("EXTRA CAPACITY", f"Hours back in the work ÷ the team's own time. {REC_S} of Cowork's hours go back into the work.", f"{n0(capx(d0) * 100)}% more at {DAYWK}", "Work waiting")]
nc_ = len(cards); cw3 = (CW - (nc_ - 1) * 200000) / nc_; y = 1850000 + 110000 * (min(lines_of(LEVELS_SUB, 14, CW, BF), 2) - 1); ch = 3300000   # a two-line subtitle pushes the cards down
for i, (lv, model, here, bound) in enumerate(cards):
    x = M + i * (cw3 + 200000); w = cw3 - 360000
    card(s, x, y, cw3, ch)
    sh(s, "roundRect", x + 180000, y + 180000, 1500000 if fits(lv, 12, 1500000, True) else 2300000, 340000, NAVY, text=lv, size=12, color="FFFFFF", bold=True, align="center")
    tb(s, x + 180000, y + 640000, w, 280000, "MODEL", 12, EYE, True, ls=2)
    tb(s, x + 180000, y + 900000, w, 940000, model, 14 if lines_of(model, 14, w) <= 3 else (12 if lines_of(model, 12, w) <= 4 else 11), INK)
    tb(s, x + 180000, y + 1880000, w, 280000, "IN THIS CASE", 12, EYE, True, ls=2)
    tb(s, x + 180000, y + 2140000, w, 520000, here, 14 if lines_of(here, 14, w, BF, True) <= 2 else 12, INK, True)
    tb(s, x + 180000, y + 2700000, w, 280000, "UPPER BOUND", 12, EYE, True, ls=2)
    tb(s, x + 180000, y + 2950000, w, 330000, bound, 14 if fits(bound, 14, w) else 12, INK)
sh(s, "rect", M, max(5300000, y + ch + 100000), CW, 700000, NAVY, text=f"Share of freed time back in the work: {REC_S}, {'the recommended default' if REC_SRC == 'default' else 'your answer'}. The tool allows {MIN_S} to 100%. Each sub-category is read one way, so its capacity is counted once.", size=14, color="FFFFFF")
src(s, "Assisted hours: Cowork usage export (modeled). " + ("Faster: Little's law, with work in progress held steady. " if any(c[0] == "DO FASTER" for c in cards) else "") + "Share of freed time: session input.")
nl = ["How the levers turn Cowork's work into a KPI change." if PATH == "kpi" else "How Cowork's work becomes extra capacity for each sub-category.", ""]
if PATH == "kpi":
    for l in used:
        pl = [p for p in PR if p["lens"] == l]; ol = [r for r in OTH if r["lens"] == l]
        where = join([p["w"]["label"] for p in pl] + ([f"{words_n(len(ol))} other sub-categor{'ies' if len(ol) > 1 else 'y'}"] if ol else []))
        nl.append(f"{l} (used for {where}):")
        if pl:
            p = pl[0]
            nl += [f"- {p['w']['label']}: Cowork did {n0(p['h'])} of a possible {n0(p['own'])} hours."] + p_math(p, REC)
        else:
            r = ol[0]
            nl.append(f"- {r['sub']}: Cowork did {n0(r['h'])} hours; {REC_S} counts: {n0(min(r['h'], r['own']) * REC)} hours. The {r['u']} people spend {DAYWK} on it: {n0(r['own'])} hours. {n0(r['cnt'])} on top of {n0(r['own'])} is {n0(r['cap'] * 100)}% more capacity.")
            if l == "Faster":
                nl.append(f"- {n0(100 + r['cap'] * 100)} {r['items']} clear in the time 100 took. Each takes 100 / {n0(100 + r['cap'] * 100)} = {n0(r['q'] * 100)}% of the time it took before, {n0(100 - r['q'] * 100)}% less: a {ng(r['before'])}-{unit_one(r['unit'])} {r['item']} becomes {ng(r['before'])} x {n0(r['q'] * 100)}% = about {ng(r['after'])} {r['unit']}. This is Little's law, with the amount of work in progress held steady.")
            elif l == "Better":
                nl.append(f"- Out of every 100, about {ng(r['base'])} meet the standard today; with {n0(r['cap'] * 100)}% more capacity this becomes {ng(r['after'])}. Capped at 100.")
            else:
                nl.append(f"- {n0(r['cap'] * 100)}% more capacity finishes {n0(r['cap'] * 100)}% more: for every 100 today, about {n0(r['after'])}.")
        nl.append("")
    nl.append(f"Where a team's own time on the work was not asked, the tool uses {share_words(OTHER_SHARE)} ({SHARE_S} of a {HOURS_MONTH}-hour month) and labels it assumed.")
else:
    d0 = top3[0]; o = own_time(d0["u"], OTHER_SHARE)
    nl += [f"- {d0['sub']}: Cowork did {n1(d0['h'])} hours (usage export).",
           f"- The {d0['u']} people at {DAYWK}: {d0['u']} x {HOURS_MONTH} x {SHARE_S} = {n0(o)} hours (assumed).",
           f"- {REC_S} of Cowork's hours go into other work: {n1(min(d0['h'], o))} x {REC_S} = {n1(min(d0['h'], o) * REC)} hours.",
           f"- {n1(min(d0['h'], o) * REC)} on top of {n0(o)} is {n0(capx(d0) * 100)}% more capacity. The capacity is capped by demand: it holds only while work is waiting."]
notes(s, "\n".join(nl))

# ----- KPI pages
for p in PR:
    W = p["w"]; s = start(f"kpi{p['i']}"); L = p["lens"]; v = p["val"]; c = p["counted"]
    eye = f"PRIORITY {p['i']}: {p['sub'].upper()}"
    sub = f"Applies to the {p['u']} people who used Cowork for {W['work']}, with {REC_S} of freed time going back into {W['work_short']}"
    if L in ("More", "Avoid"): sub += f" and {eff_str(p)} per {W['item']}."
    else: sub += f" and {share_words(p['share']['value'])} on the work."
    lo, hi = v(0.5), v(1.0)
    hl = lambda lab: lab.startswith(REC_S) and "(" in lab
    src_bits = ["Time share"] + [slot_label(p, nm) for nm in p["slots"]]
    asmd = [slot_label(p, nm) for nm, sl in p["slots"].items() if sl["assumed"]] + (["time share"] if p["share"]["assumed"] else [])
    answered = [b for b in src_bits if b.lower() not in [a.lower() for a in asmd]]
    srct = pick([f"Cowork work and cost: usage export{SYN}. " + (", ".join(answered) + ": session answers. " if answered else "")
                 + (cap1(", ".join(asmd)) + ": assumed (library default). " if asmd else "") + f"{cap1(W['items'])}: scenario.",
                 f"Cowork work and cost: usage export{SYN}. Inputs: session answers (slide {INPUTS_NO})"
                 + (f"; {', '.join(asmd)} assumed. " if asmd else ". ") + f"{cap1(W['items'])}: scenario.",
                 f"Cowork work and cost: usage export{SYN}. Inputs: session answers and assumed values (slide {INPUTS_NO}). {cap1(W['items'])}: scenario."], 12, CW)
    nlines = [inputs_used(p), ""]
    if L == "More":
        f = (lambda x: f"+{n1(x)}") if hi < 10 else (lambda x: f"+{n0(x)}")
        rng = f"+{nc(lo) if hi >= 10 else n1(lo)} to +{nc(hi) if hi >= 10 else n1(hi)}"
        ph = per_hour(p)
        conv = f"Hours back in the work × {ng(ph)} {W['items']} an hour" if ph else f"Hours back in the work ÷ {eff_str(p)} per {W['item']}"
        if p["headline"] == "level":
            rl = pick([f"a month, from {ng(p['V'])} without Cowork", f"a month, from {ng(p['V'])} today", f"from {ng(p['V'])} a month"], 12, 3300000 - 360000)
            ctitle = pick([f"{cap1(W['count_label'])} a month", f"{cap1(W['items'])} a month", f"{cap1(W['items'].split()[-1])} a month"], 15, 4100000, True)
            items = [("Without Cowork", p["V"])] + [(scen_label(r), p["V"] + v(r)) for r in SCEN]
            maxv = (p["V"] + hi) * 1.15; fmt = lambda x: ng(x)
            cap_ = f"{conv}, added to the {ng(p['V'])} a month today."
            last = f"{ng(p['V'])} → {ng(p['V'] + v(REC))} {W['items']} a month"
            band = (f"Upper bound: {W['items']} rise {W['limit']}. The team's own time on this work, {n0(p['own'])} hours a month, limits the freed time."
                    + (f" Cowork's {n0(p['h'])} hours are above it; only {n0(p['own'])} count." if p["capped"] else ""))
        else:
            rl = (f"a month, from about {n0(p['Vd'])} today" if p["headline"] == "backlog" and "V" not in p else f"a month, against {ng(p['W'])} {W['waiting_word']}")
            ctitle = pick([f"Extra {W['items']} a month, {p['u']} people", f"Extra {W['items']} a month", f"Extra {W['items'].split()[-1]} a month"], 15, 4100000, True)
            items = [(scen_label(r), v(r)) for r in SCEN]; maxv = hi * 1.15; fmt = f
            cap_ = f"{conv}. At {REC_S}, the {ng(p['W'])} {W['waiting_word']}{'' if p['headline'] == 'backlog' else ' ' + W['items']} clear in about {n0(p['W'] / v(REC))} months."
            last = f"{ng(p['W'])} {W['waiting_word']}: cleared in about {n0(p['W'] / v(REC))} months"
            if p["headline"] == "backlog":
                band = (f"Upper bound: the {ng(p['W'])} {W['items']} waiting. Once they are cleared, freed time goes to {W['freed']}. "
                        f"Assumes new {W['items']} arrive at today's pace.")
            else:
                band = (f"Upper bound: the team's own {W['work']} time, {n0(p['own'])} hours a month. "
                        + (f"Cowork's {n0(p['h'])} hours sit inside it. " if not p["capped"] else f"Cowork's {n0(p['h'])} hours are above it; only {n0(p['own'])} count. ")
                        + f"Extra {W['items']} count only while {W['waiting_word']} {W['items']} remain.")
        steps = [f"Cowork did {n0(p['h'])} hrs of {W['work_short']} work",
                 f"{REC_S} back into {W['work_short']}: {n0(c * REC)} hrs" if not p["capped"] else f"{REC_S} of the {n0(p['own'])}-hr limit: {n0(c * REC)} hrs",
                 f"At {eff_str(p, True)} per {W['item']}: {nc(v(REC))} more a month", last]
        kname = f"{cap1(W['card'])} a month (higher is better{' while ' + W['demand'] + ' wait' if W['demand'] else ''})"
        lever_line = f"Freed time goes to {W['goes_to']}"
    elif L == "Faster":
        u = p["unit"]
        rng = f"{ng(hi)} to {ng(lo)}"
        rl = pick([f"{u} per {W['item']}, from {ng(p['before'])} today", f"{u}, from {ng(p['before'])} today"], 12, 3300000 - 360000)
        ctitle = pick([f"{cap1(u)} per {W['item']}, {p['u']} people", f"{cap1(u)} per {W['item']}"], 15, 4100000, True)
        items = [("Without Cowork", p["before"])] + [(scen_label(r), v(r)) for r in SCEN]; maxv = p["before"] * 1.15; fmt = lambda x: ng(x)
        cr = p["cap"](REC) * 100
        cap_ = f"{n0(100 + cr)} {W['items']} clear in the time 100 took, so each takes {n0(100 - 10000 / (100 + cr))}% less time."
        steps = [f"Cowork did {n0(p['h'])} hrs of {W['work_short']} work", f"{REC_S} back into {W['work_short']}: {n0(c * REC)} hrs",
                 f"On top of the team's {n0(p['own'])} hrs: {n0(cr)}% more capacity", f"{ng(p['before'])} → {ng(v(REC))} {u} per {W['item']}"]
        lim = ("only in " + W["limit"][5:]) if W["limit"].startswith("only the ") else W["limit"]
        band = (f"Upper bound: steps Cowork does not touch. The time per {W['item']} falls {lim}, with the work in progress held steady (Little's law).")
        kname = f"{cap1(W['card'])} ({u} per {W['item']}, lower is better)"
        lever_line = f"Freed time goes to {W['goes_to']}"
    elif L == "Better":
        u = sym(p["unit"]); a, b = (hi, lo) if p["lower"] else (lo, hi)
        rng = f"{ng(a)} to {ng(b)}{u.strip() if is_pct(p['unit']) else ''}"
        rl = pick([f"from {ng(p['rate'])}{u} without Cowork; up to {ng(p['target'])}{u}" if "target" in p["slots"] else f"from {ng(p['rate'])}{u} without Cowork; up to the whole list", f"from {ng(p['rate'])}{u} without Cowork"], 12, 3300000 - 360000)
        ctitle = pick([f"{cap1(W['kpi'])}, {p['u']} people", cap1(W["kpi"]), f"{cap1(W['short'])}: {p['unit']}", cap1(W["short"])], 15, 4100000, True)
        items = [("Without Cowork", p["rate"])] + [(scen_label(r), v(r)) for r in SCEN]
        maxv = max([p["rate"], p["target"]] + [v(r) for r in SCEN]) * 1.15; fmt = lambda x: ng(x)
        cr = p["cap"](REC) * 100
        cap_ = (f"{n0(cr)}% more capacity covers {n0(cr)}% more of the work, up to every {W['item']} on the list." if not p["lower"]
                else f"{n0(100 + cr)} items get the full check in the time 100 did, so the rate falls in step.")
        steps = [f"Cowork did {n0(p['h'])} hrs of {W['work_short']} work", f"{REC_S} back into {W['work_short']}: {n0(c * REC)} hrs",
                 f"On top of the team's {n0(p['own'])} hrs: {n0(cr)}% more capacity", f"{ng(p['rate'])}{u} → {ng(v(REC))}{u}"]
        band = (f"Upper bound: the owner's standard of {ng(p['target'])}{u}. " if "target" in p["slots"] else f"Upper bound: every {W['item']} on the list (100%). ") + ("" if "target" not in p["slots"] and W["limit"].startswith("up to every") else limit_sentence("The rate", W["limit"]))
        kname = f"{cap1(W['card'])} ({p['kpi']['better']} is better)"
        lever_line = f"Freed time goes to {W['goes_to']}"
    else:
        sp = p["spend"]
        rng = f"{usd(sp(0.5))} to {usd(sp(1.0))}"
        rl = "outside spend avoided a month"
        ctitle = pick([f"Outside spend avoided a month, {p['u']} people", "Outside spend avoided a month"], 15, 4100000, True)
        items = [(scen_label(r), sp(r)) for r in SCEN]; maxv = sp(1.0) * 1.15; fmt = lambda x: usd(x)
        cap_ = f"Hours back in the work ÷ {eff_str(p)} per {W['item']}, times {usd(p['cost'])} per {W['item']} sent outside today."
        steps = [f"Cowork did {n0(p['h'])} hrs of {W['work_short']} work", f"{REC_S} back into {W['work_short']}: {n0(c * REC)} hrs",
                 f"At {eff_str(p, True)} per {W['item']}: {nc(v(REC))} in-house a month", f"About {usd(sp(REC))} of outside spend a month"]
        band = (f"Upper bound: the {n1(p['ovm'])} {W['items']} sent outside a month. Spend falls only if the outside work is actually stopped; "
                f"the owner confirms that before any saving is counted.")
        kname = f"{cap1(W['card'])} (lower is better)"
        lever_line = f"Freed time goes to {W['goes_to']}"
    lever_line = pick([lever_line, "Freed time goes to the same work"], 12, 3300000 - 360000, maxl=2)
    title = p_title(p)
    # notes: worked math
    nlines += [f"Step 1. Cowork did {n1(p['h'])} hours of {W['work']} work this month.",
               "Step 2. Check the limit: " + limit_lines(p)[2:]]
    for j, line in enumerate(p_math(p, REC)): nlines.append(f"Step {j + 3}. " + line[2:])
    nlines += ["", "The other scenarios change only Step 3 onward:"]
    for r in SCEN:
        if abs(r - REC) < 1e-9: continue
        nlines.append(f"- {pc(r)} back in the work: " + " ".join(x[2:] for x in p_math(p, r)))
    if L == "More" and p["headline"] == "backlog" and "V" not in p:
        nlines.append(f"Today: {p['u']} x {HOURS_MONTH} x {pc(p['share']['value'])} = {n0(p['own'])} hours a month on this work. At {eff_str(p)} per {W['item']} that is about {n0(p['Vd'])} {W['items']} a month; the extra is {n1(v(REC) / p['Vd'] * 100)}% more than today.")
    if L == "Faster" and "hands_on" in p["slots"]:
        hs = p["slots"]["hands_on"]["value"]
        nlines.append(f"Hands-on work is about {ng(hs)} hours per {W['item']} (your answer); the rest of the {nu(p['before'], p['unit'])} is waiting time that Cowork does not touch, so the model counts capacity only, through the queue.")
    nlines += [f"Upper bound: {band[len('Upper bound: '):]}", f"Cost of this sub-category: {usd(p['c'])} for the month (usage export)."]
    # The caption under the chart holds three lines: long item names get shorter wording, never a smaller size
    _c2 = cap_.replace("Hours back in the work", "Freed hours")
    _c3 = _c2.replace(f" {W['waiting_word']} {W['items']} clear", f" {W['waiting_word']} clear").replace(f" per {W['item']}", " each")
    cap_ = pick([cap_, _c2, _c3], 12, 4100000, maxl=3)
    kpi_slide(s, eye, title, sub, kname, rng, rl, "DO " + L.upper(), lever_line, ctitle, items, maxv, fmt, hl, cap_, steps, band, srct, "\n".join(nlines))

# ----- other sub-categories: faster
OVERFLOW = {}
if "faster" in POS:
    s = start("faster"); cr = FR[0]
    cols = [("Sub-category", 2600000, "left"), ("Cowork did", 1150000, "right"), (f"{REC_S} counts", 1150000, "right"), ("Team time (assumed)", 1700000, "right"),
            ("More capacity", 1350000, "right"), ("Time per item", 1350000, "right"), ("Before → after", CW - 9300000, "right")]
    data = [(r["sub"], f"{n0(r['h'])} hrs", f"{n0(r['cnt'])} hrs", f"{n0(r['own'])} hrs", f"{n0(r['cap'] * 100)}%", f"{n0(100 - r['q'] * 100)}% less",
             f"{ng(r['before'])} → {ng(r['after'])} {r['unit']}") for r in FR]
    for fsz in (13, 12):
        k = fit_rows(cols, data, 1850000, 420000, 420000, fsz, 5420000)
        if k == len(data): break
    OVERFLOW["faster"] = FR[k:]
    nother = len(FR) - 1
    title = f"{cap1(art(ng(cr['before'])))} {ng(cr['before'])}-{unit_one(cr['unit'])} {cr['item']} could take {ng(cr['after'])} {cr['unit']}" + (
        f"; {words_n(nother)} other queue{'s' if nother > 1 else ''} move{'' if nother > 1 else 's'} sooner" if nother else "")
    head(s, "OTHER SUB-CATEGORIES: FASTER", title, "Faster: the same amount of work, finished sooner. Team time and starting times are tool assumptions; you were not asked for them.")
    table(s, 1850000, cols, data[:k], 420000, 420000, size=fsz, acc_col=6, bottom=5420000)
    sh(s, "rect", M, 5440000, CW, 580000, NAVY, text=f"{cr['short']}: {n0(cr['cap'] * 100)}% more capacity clears {n0(100 + cr['cap'] * 100)} {cr['items']} in the time 100 took, so each takes {n0(100 - cr['q'] * 100)}% less time: {ng(cr['before'])} {cr['unit']} becomes {ng(cr['after'])}.", size=14, color="FFFFFF")
    src(s, f"Cowork work: usage export{SYN}. Team time: {DAYWK_SHORT} each (illustrative). Starting times: illustrative. Results: scenarios.")
    nl = ["How to read this page: each sub-category here is read as FASTER. The same amount of work gets done; it finishes sooner. The extra capacity clears waiting work, so it is not also counted as more output.",
          f"Inputs used: Cowork's hours and users per sub-category (usage export). Team time was not asked in this session, because the flow asks for it only on the priority sub-categories. The tool assumes {DAYWK} each ({SHARE_S} of a {HOURS_MONTH}-hour month) and labels it illustrative. {REC_S} of freed time back in the work ({REC_NOTE}). Starting times are illustrative: "
          + ("set for this session where given, otherwise the library's typical value for each KPI." if any(r["src"] == "override" for r in FR) else "the library's typical value for each KPI."), ""]
    for r in FR:
        nl += [f"{r['sub']} ({r['kpi']})", f"1. Cowork did {n1(r['h'])} hours. {REC_S} counts: {n1(min(r['h'], r['own']))} x {REC_S} = {n1(r['cnt'])} hours.",
               f"2. The {r['u']} people spend {share_words(r['share'])} on it: {r['u']} x {HOURS_MONTH} x {pc(r['share'])} = {n0(r['own'])} hours. {n1(r['cnt'])} on top of {n0(r['own'])} is {n0(r['cap'] * 100)}% more capacity.",
               f"3. {n0(100 + r['cap'] * 100)} done in the time 100 took, so each takes 100 / {n0(100 + r['cap'] * 100)} = {n0(r['q'] * 100)}% of the time it took before, {n0(100 - r['q'] * 100)}% less.",
               f"4. A {ng(r['before'])}-{unit_one(r['unit'])} {r['item']} takes {ng(r['before'])} x {n0(r['q'] * 100)}% = about {ng(r['after'])} {r['unit']}."
               + (" " + r["note"] if r["note"] else ""), ""]
    if OVERFLOW["faster"]:
        nl.append("Not shown for space (worked the same way): " + "; ".join(f"{r['sub']}: {n0(r['cap'] * 100)}% more capacity, {ng(r['before'])} → {ng(r['after'])} {r['unit']}" for r in OVERFLOW["faster"]) + ".")
    notes(s, "\n".join(nl))

# ----- other sub-categories: more and better
if "morebetter" in POS:
    s = start("morebetter")
    mrows = [r for r in MR if r["lens"] == "More"]; brows = [r for r in MR if r["lens"] == "Better"]
    def ba(r):
        if r["kind"] == "per 100": return f"100 → {n0(r['after'])} {r['what']}"
        u = sym(r["unit"]); return f"{ng(r['base'])}{u} → {ng(r['after'])}{u}" + (f" {r['suffix']}" if r["suffix"] else "")
    cols = [("Sub-category", 2800000, "left"), ("Lens", 1000000, "left"), ("Cowork did", 1150000, "right"), (f"{REC_S} counts", 1150000, "right"),
            ("Team time (assumed)", 1700000, "right"), ("More capacity", 1350000, "right"), ("Before → after", CW - 9150000, "right")]
    data = [(r["sub"], r["lens"], f"{n0(r['h'])} hrs", f"{n0(r['cnt'])} hrs", f"{n0(r['own'])} hrs", f"{n0(r['cap'] * 100)}%", ba(r)) for r in MR]
    if OTHER: data.append(("Other", "–", f"{n0(OTHER['h'])} hrs", "–", "–", "–", f"{usd(OTHER['c'])}, {n0(OTHER['s'])} sessions; left out"))
    for msz in (13, 12):
        k = fit_rows(cols, data, 1850000, 420000, 560000, msz, 5420000, keep_last=1 if OTHER else 0)
        if k == len(MR): break
    full = data
    while k > 1 and table(s, 1850000, cols, full[:k] + ([full[-1]] if OTHER else []), 420000, 560000, size=msz, acc_col=6, draw=False) > 5420000: k -= 1
    shown_rows = MR[:k]; OVERFLOW["morebetter"] = MR[k:]
    data = full[:k] + ([full[-1]] if OTHER else [])
    if mrows:
        top_m = [r for r in shown_rows if r["lens"] == "More"][:2]
        title = "For every 100 done today: " + join(f"about {n0(r['after'])} {r['items']}" if i == 0 else f"{n0(r['after'])} {r['items']}" for i, r in enumerate(top_m))
    else:
        r = brows[0]; u = sym(r["unit"])
        title = f"{cap1(r['kpi'])} could move from {ng(r['base'])}{u} to about {ng(r['after'])}{u}"
    lenses = ("More: the same time, more work finished. " if mrows else "") + ("Better: a higher share done well. " if brows else "")
    head(s, "OTHER SUB-CATEGORIES: " + " AND ".join(x for x, y in (("MORE", mrows), ("BETTER", brows)) if y), title, lenses + "Team time and starting points are tool assumptions.")
    table(s, 1850000, cols, data, 420000, 560000, size=msz, acc_col=6, bottom=5420000)
    sh(s, "rect", M, 5440000, CW, 580000, NAVY, text="Each sub-category is read one way, so its capacity is counted once: faster (same work, less time) or more (same time, more work).", size=14, color="FFFFFF")
    src(s, f"Cowork work: usage export{SYN}. Team time: {DAYWK_SHORT} each (illustrative). Starting points: illustrative. Results: scenarios.")
    nl = [("How to read this page: " + (join(r["what"] for r in mrows) + " are read as MORE (same hours, more finished). " if mrows else "")
           + (join(r["kpi"].lower() for r in brows) + " " + ("are" if len(brows) > 1 else "is") + " read as BETTER (a higher share done well)." if brows else "")),
          f"Inputs used: Cowork's hours and users (usage export). {cap1(DAYWK)} of the team's time on each (illustrative). {REC_S} of freed time back in the work ({REC_NOTE}). "
          "Starting points: 100 is a reference count" + ("; " + "; ".join(f"{ng(r['base'])}{sym(r['unit'])} for {r['kpi'].lower()}" for r in brows) + " is illustrative." if brows else "."), ""]
    for r in MR:
        nl += [f"{r['sub']} ({r['kpi']})", f"1. Cowork did {n1(r['h'])} hours. {REC_S} counts: {n1(r['cnt'])} hours.",
               f"2. The {r['u']} people spend {share_words(r['share'])} on it: {r['u']} x {HOURS_MONTH} x {pc(r['share'])} = {n0(r['own'])} hours. {n1(r['cnt'])} on top of {n0(r['own'])} is {n0(r['cap'] * 100)}% more capacity."]
        if r["kind"] == "per 100":
            nl += [f"3. {n0(r['cap'] * 100)}% more capacity finishes {n0(r['cap'] * 100)}% more: for every 100 {r['what']} today, about {n0(r['after'])}." + (" " + r["note"] if r["note"] else ""), ""]
        elif r["lower"]:
            nl += [f"3. Out of every 100, about {ng(r['base'])} have the problem today. {n0(100 + r['cap'] * 100)} get the full check in the time 100 did: {ng(r['base'])} x 100 / {n0(100 + r['cap'] * 100)} = about {ng(r['after'])}.", ""]
        else:
            nl += [f"3. Out of every 100, about {ng(r['base'])} meet the standard today. {n0(r['cap'] * 100)}% more capacity covers {n0(r['cap'] * 100)}% more: {ng(r['base'])} + {n0(r['cap'] * 100)}% of {ng(r['base'])} = about {ng(r['after'])}." + (" Capped at 100." if is_pct(r["unit"]) else ""), ""]
    if OVERFLOW["morebetter"]:
        nl.append("Not shown for space (worked the same way): " + "; ".join(f"{r['sub']}: {n0(r['cap'] * 100)}% more capacity, {ba(r)}" for r in OVERFLOW["morebetter"]) + ".")
    if OTHER: nl.append(f"Other: {usd2(OTHER['c'])} of cost across {n0(OTHER['s'])} sessions with no category and no assisted hours; left out of the model.")
    nl.append("Limit: More holds only while requests or cases are waiting; Better stops at 100%.")
    notes(s, "\n".join(nl))

# ----- other sub-categories: capacity only (Rule 42)
if "others" in POS:
    s = start("others")
    LV = (0.4, 0.2, 0.1)
    def capl(r, sh_): o = own_time(r["u"], sh_); return min(r["h"], o) * REC / o * 100 if o else 0
    def watch(r): return f"{r['kpi']}" + (f" ({r['system']})" if r["system"] else "")
    oth = sorted(OTH, key=lambda r: -r["h"])
    cols = [("Sub-category", 3000000, "left"), ("Cowork did", 1250000, "right"), ("Back in the work", 1250000, "right"),
            ("2 days/wk", 1150000, "right"), ("1 day/wk", 1150000, "right"), ("½ day/wk", 1150000, "right"), ("Where to watch it", CW - 8950000, "left")]
    data = [(r["sub"], f"{n0(r['h'])} hrs", f"{n0(r['h'] * REC)} hrs", f"+{n0(capl(r, LV[0]))}%", f"+{n0(capl(r, LV[1]))}%", f"+{n0(capl(r, LV[2]))}%", r["kpi"]) for r in oth]
    for osz in (13, 12):
        k = fit_rows(cols, data, 1850000, 420000, 380000, osz, 5420000)
        if k == len(data): break
    OVERFLOW["others"] = oth[k:]
    put = kround(sum(r["h"] for r in oth) * REC, "count")
    n_ = len(oth)
    title = f"{cap1(words_n(n_))} other sub-categor{'ies' if n_ != 1 else 'y'} add about {ng(put)} {plural(put, 'hour', 'hours')} of capacity at {REC_S} back in the work"
    sub_ = "Not asked about, so no KPI move is modeled. Extra capacity depends on the team's time on the work."
    if k < len(data): sub_ = f"Not asked about, so no KPI move is modeled. The {words_n(k)} largest are shown; the rest are in the notes."
    head(s, "OTHER SUB-CATEGORIES: EXTRA CAPACITY BY TEAM TIME", title, sub_)
    table(s, 1850000, cols, data[:k], 420000, 380000, size=osz, bottom=5420000)
    sh(s, "rect", M, 5440000, CW, 580000, NAVY, text="A KPI move is modeled only where the team gave today's starting point. These show capacity and where it would show up.", size=14, color="FFFFFF")
    src(s, f"Cowork work: usage export{SYN}. Team time: three illustrative levels. Capacity: derived. Where to watch it: Cowork KPI library.")
    nl = ["Purpose: show the rest of Cowork's work honestly. These sub-categories were not chosen as priorities, so the session asked nothing about them and the deck claims capacity only.", "",
          f"Each row: Cowork's hours from the export; {REC_S} of them back in the work ({REC_NOTE}); extra capacity = hours back in the work ÷ the team's own hours on the work, at three illustrative levels of team time (2 days, 1 day and half a day a week = 40%, 20% and 10% of a {HOURS_MONTH}-hour month). More team time means the same hours add a smaller share.", ""]
    for r in oth:
        a = [f"{pc(x)}: {r['u']} x {HOURS_MONTH} x {pc(x)} = {n0(own_time(r['u'], x))} hrs, so +{n0(capl(r, x))}%" for x in LV]
        nl.append(f"- {r['sub']}: Cowork did {n1(r['h'])} hours; {REC_S} back in the work = {n1(r['h'] * REC)} hours. Team time at " + "; ".join(a) + f". Watch it in: {watch(r)}." + (" " + r["note"] if r["note"] else ""))
    if OVERFLOW["others"]: nl.append("Not shown for space (worked the same way): " + "; ".join(f"{r['sub']}: +{n0(capl(r, LV[0]))}% to +{n0(capl(r, LV[2]))}%" for r in OVERFLOW["others"]) + ".")
    if OTHER: nl.append(f"Other: {usd2(OTHER['c'])} of cost across {n0(OTHER['s'])} sessions with no category; left out of the model.")
    nl.append("To model a KPI for one of these, run the case again with it as a priority sub-category and answer its questions.")
    notes(s, "\n".join(nl))

# ----- skip path: sub-category table
SUGG = []
if PATH == "skip":
    s = start("subcategories")
    allu = sorted(U.values(), key=lambda d: -d["c"])
    def eff(d, sh_): o = own_time(d["u"], sh_); return min(d["h"], o) * REC / o * 100
    cols = [("Sub-category", 2900000, "left"), ("Cowork did", 1150000, "right"), (f"{REC_S} counts", 1150000, "right"), (f"At {pc(SKIP_SHARES[0])} time", 1150000, "right"),
            (f"At {pc(SKIP_SHARES[1])} time", 1150000, "right"), (f"At {pc(SKIP_SHARES[2])} time", 1150000, "right"), ("Suggested KPI and lever", CW - 8650000, "left")]
    def sug(d):
        L = (lib_rows(d) or [None])[0]
        return (L["kpi"] + " (" + L["lens"].lower() + ")") if L else "Items finished a month (more)"
    data = [(d["sub"], f"{n0(d['h'])} hrs", f"{n0(d['h'] * REC)} hrs", f"{n0(eff(d, SKIP_SHARES[0]))}%", f"{n0(eff(d, SKIP_SHARES[1]))}%", f"{n0(eff(d, SKIP_SHARES[2]))}%", sug(d)) for d in allu]
    k = fit_rows(cols, data, 1850000, 420000, 400000, 12, 5420000)
    OVERFLOW["subcategories"] = allu[k:]
    head(s, "SUB-CATEGORIES: EXTRA CAPACITY", f"Cowork added capacity for {n0(eff(allu[0], OTHER_SHARE))}% more {allu[0]['sub']} work at {DAYWK} of team time",
         f"Extra capacity after the share back in the work, capped by the team's own time. Team time is assumed at {SKIP_S}; you were not asked for it.")
    table(s, 1850000, cols, data[:k], 420000, 400000, size=12, bottom=5420000)
    sh(s, "rect", M, 5440000, CW, 580000, NAVY, text=f"Capacity holds only while work is waiting. KPIs are not modeled on this path; the suggested KPI is the library's first KPI for each sub-category.", size=14, color="FFFFFF")
    src(s, f"Cowork work: usage export{SYN}. Team time: {SKIP_S} (illustrative). Suggested KPIs: Cowork KPI library. Capacity: derived.")
    nl = [f"Each row: Cowork's hours, the {REC_S} back in the work, and the extra capacity at three levels of team time. Extra capacity = hours back in the work / the team's own hours.", ""]
    for d in allu:
        o2 = own_time(d["u"], OTHER_SHARE)
        nl.append(f"{d['sub']}: {n1(d['h'])} hours; at {SHARE_S} team time the {d['u']} people spend {d['u']} x {HOURS_MONTH} x {SHARE_S} = {n0(o2)} hours; {n1(min(d['h'], o2))} x {REC_S} = {n1(min(d['h'], o2) * REC)} hours count, {n0(eff(d, OTHER_SHARE))}% more capacity. At {pc(SKIP_SHARES[0])}: {n0(eff(d, SKIP_SHARES[0]))}%. At {pc(SKIP_SHARES[2])}: {n0(eff(d, SKIP_SHARES[2]))}%.")
    if OVERFLOW["subcategories"]: nl.append("Not shown for space: " + "; ".join(d["sub"] for d in OVERFLOW["subcategories"]) + ".")
    if OTHER: nl.append(f"Other: {usd2(OTHER['c'])} of cost across {n0(OTHER['s'])} sessions with no category; left out of the model.")
    notes(s, "\n".join(nl))
    for d in allu[:3]:
        L = (lib_rows(d) or [None])[0]
        SUGG.append(dict(sub=d["sub"], kpi=L["kpi"] if L else "Items finished a month", system=L["system"] if L else "The owner's system",
                         freed=clean_phrase(L["freed_time_goes_to"], "the same work") if L else "the same work", cap=eff(d, OTHER_SHARE)))

# ----- break-even
s = start("breakeven")
if COVERS: bt = f"At {REC_S} back in the work, break-even is {n1(BE_U)} hours per Cowork user a month; the model shows {n0(MOD_U)}"
else: bt = (f"At {REC_S} back in the work, break-even is {n2(BE_U)} hours per Cowork user a month; the model shows {n2(MOD_U)}, below it" if round(BE_U, 1) == round(MOD_U, 1)
           else f"At {REC_S} back in the work, break-even is {n1(BE_U)} hours per Cowork user a month; the model shows {n1(MOD_U)}, below it")
ntop = min(6, len(U))
head(s, "COST CHECK: BREAK-EVEN", bt, f"Break-even = cost ÷ ({usd(RATE)} × {REC_S}) per Cowork user ({USERS}). Modeled today = Cowork's assisted hours per Cowork user. {cap1(words_n(ntop))} largest sub-categories by cost; rows overlap.")
top = sorted(U, key=lambda k: -U[k]["c"])[:ntop]
top = sorted(top, key=lambda k: U[k]["c"] / U[k]["u"])
cols = [("Sub-category", 3100000, "left"), ("Users", 900000, "right"), ("Cost per user", 1500000, "right"), ("Break-even hours per user", 2300000, "right"),
        ("Modeled hours per user", 2100000, "right"), ("Value per user", CW - 9900000, "right")]
data = [(k, n0(U[k]["u"]), usd(U[k]["c"] / U[k]["u"]), n1(U[k]["c"] / VAL / U[k]["u"]), n1(U[k]["h"] / U[k]["u"]), usd(U[k]["h"] / U[k]["u"] * VAL)) for k in top]
data.append((f"All sub-categories, {UQ}{n0(TOT_U)} users", n0(TOT_U), usd(TOT_C / TOT_U), n1(BE_U), n1(MOD_U), usd(MOD_U * VAL)))
table(s, 1850000, cols, data, 560000, 470000, size=14, total=True, bottom=6100000)
src(s, f"Cost and hours: usage export{SYN}. Rate and share back in the work: session inputs. Break-even and value: derived (hours × {usd(RATE)} × {REC_S}).")
k0 = top[-1]; d = U[k0]
nl = [f"Inputs used: {usd(RATE)} an hour ({RATE_NOTE}); {REC_S} of freed time back in the work ({REC_NOTE}); cost, users and Cowork's hours per sub-category (usage export).", "",
      f"Value of one freed hour: {usd(RATE)}, of which {REC_S} gets used = {usd(VAL)}.", "",
      f"Break-even, {k0} as the example:", f"- Cost {usd2(d['c'])} / {usd(VAL)} = {n1(d['c'] / VAL)} freed hours a month cover it.",
      f"- Shared across {d['u']} users: {n1(d['c'] / VAL)} / {d['u']} = {n1(d['c'] / VAL / d['u'])} hours each.",
      f"- Modeled today: {n1(d['h'])} hours / {d['u']} users = {n1(d['h'] / d['u'])} hours each. Value: {n1(d['h'] / d['u'])} x {usd(VAL)} = {usd(d['h'] / d['u'] * VAL)} per user.", "",
      f"All sub-categories: {usd2(TOT_C)} / {usd(VAL)} = {n1(BE_TOT)} hours; across {n0(TOT_U)} users, {n1(BE_U)} hours each. Modeled: {n1(TOT_H)} / {n0(TOT_U)} = {n1(MOD_U)} hours each, worth {n1(MOD_U)} x {usd(VAL)} = {usd(MOD_U * VAL)}. Cost per user: {usd(TOT_C)} / {n0(TOT_U)} = {usd(TOT_C / TOT_U)}.",
      f"At {ALT_WORD}, a freed hour is worth {usd(RATE * ALT)}, so break-even is {usd(TOT_C)} / {n0(RATE * ALT)} / {n0(TOT_U)} = {n1(BE_U_ALT)} hours per user.", ""]
rest = [k for k in U if k not in top]
if rest: nl.append("Sub-categories not shown (cost, users, break-even hours per user): " + "; ".join(f"{k} {usd(U[k]['c'])}, {U[k]['u']}, {n1(U[k]['c'] / VAL / U[k]['u'])}" for k in rest) + ".")
nl.append(f"Rows overlap: one session can count toward several sub-categories and one person can appear in several rows. Sub-category rows show {usd(ROWCOST)} of the {usd(TOT_C)} total, so rows do not add to the total.")
nl.append(f"Users: {USERS}. Source: {USERS_SRC}. Break-even and modeled hours are per Cowork user; the deck states no total group size because the export does not hold one.")
if not COVERS: nl.append(f"The modeled work, {n1(MOD_U)} hours per user, is below the {n1(BE_U)} hours needed, so on these inputs the modeled work does not cover the cost.")
notes(s, "\n".join(nl))

# ----- stress test
s = start("stress")
ROUND = [2, 3, 5, 10, 20, 50, 100, 200, 500, 1000]
under = [m_ for m_ in ROUND if m_ < BP]
if len(under) >= 1 and BP >= 2:
    mults = under[-3:]; mbig = mults[-1]
    st = f"Even if Cowork's modeled hours are {n0(mbig)} times too high, they still cover the cost"
else:
    mults = [1, 2, 5]
    st = (f"Cowork's modeled hours cover the cost only while the model is less than {n1(BP)} times too high" if BP >= 1 else
          (f"Cowork's modeled {n1(TOT_H)} hours fall short of the {n1(BE_TOT)} hours needed to cover the cost" if round(TOT_H) == round(BE_TOT) else f"Cowork's modeled {n0(TOT_H)} hours fall short of the {n0(BE_TOT)} hours needed to cover the cost"))
reg(BP)
head(s, "COST CHECK: STRESS TEST", st, f"Covering the {usd(TOT_C)} takes {n0(BE_TOT)} hours of freed time, with {REC_S} back in the work. Cowork's modeled work this month is {n0(TOT_H)} hours.")
cx0 = M; cy0 = 1850000; cw0 = 7000000; ch0 = 4150000
card(s, cx0, cy0, cw0, ch0)
tb(s, cx0 + 150000, cy0 + 110000, cw0 - 300000, 380000, "Cowork's work this month if the model is too high, hours", 15, INK, True)
labw = 2200000; bx = cx0 + 150000 + labw + 100000; bw = cw0 - (bx - cx0) - 1200000
stb = [(("As modeled" if m_ == 1 else f"If {n0(m_)} times too high"), TOT_H / m_) for m_ in mults]
mx = max([v for _, v in stb] + [BE_TOT * 1.1]); ry0 = cy0 + 1150000; rh = 620000
lx = bx + int(bw * BE_TOT / mx)
tb(s, lx - 900000, cy0 + 620000, 1800000, 330000, f"{n0(BE_TOT)} hrs needed", 12, ACC, True, align="center")
sh(s, "rect", bx, ry0 - 60000, 9525, rh * len(stb) + 60000, "8A94A3")
for j, (lab, v) in enumerate(stb):
    y = ry0 + j * rh
    tb(s, cx0 + 150000, y, labw, rh - 100000, lab, 14, INK, align="right")
    L_ = int(bw * v / mx); sh(s, "rect", bx, y + 130000, max(L_, 12000), rh - 360000, SERIES)
    tb(s, bx + L_ + 60000, y, 1100000, rh - 100000, f"{n0(v)} hrs", 14, INK, True)
sh(s, "rect", lx - 12700, cy0 + 950000, 25400, rh * len(stb) + 260000, ACC)
past = sum(1 for _, v in stb if v >= BE_TOT)
if past == len(stb): ct = f"Every bar reaches past the {n0(BE_TOT)}-hour line, so the cost is covered in each case. The model would have to be {n0(BP)} times too high before it is not."
elif past == 0: ct = f"No bar reaches the {n0(BE_TOT)}-hour line: on these inputs Cowork's modeled work does not cover the cost, even as modeled."
else: ct = f"{cap1(words_n(past))} of {words_n(len(stb))} bars reach the {n0(BE_TOT)}-hour line. The model would have to be {n1(BP)} times too high before the cost is not covered."
tb(s, cx0 + 150000, ry0 + rh * len(stb) + 250000, cw0 - 300000, 700000, ct, 14, INK)
tx = M + cw0 + 200000; twd = CW - cw0 - 200000; th = (ch0 - 400000) / 3
for i, (f, l, hl_) in enumerate([(f"{n0(TOT_H)} hrs", f"Cowork's modeled work this month, {USERS}", False),
                                 (f"{n0(BE_TOT)} hrs", f"Freed time needed to cover {usd(TOT_C)}, with {REC_S} back in the work", False),
                                 ((f"{n0(BP) if BP >= 10 else n1(BP)}x", "How far off the model would have to be before the cost is not covered", True) if BP >= 1 else
                                  (pc(BP), f"Share of the {n0(BE_TOT)} hours needed that the modeled {n0(TOT_H)} hours cover", True))]):
    tile(s, tx, cy0 + i * (th + 200000), twd, th, f, l, hl_)
src(s, f"Modeled hours: Cowork usage export{SYN}. Hours needed = {usd(TOT_C)} ÷ ({usd(RATE)} × {REC_S}): derived from session inputs.")
nl = [f"Inputs used: {usd(RATE)} an hour ({RATE_NOTE}); {REC_S} back in the work ({REC_NOTE}); {n1(TOT_H)} Cowork hours and {usd2(TOT_C)} cost (usage export).", "",
      f"Hours needed: each freed hour is worth {usd(RATE)} x {REC_S} = {usd(VAL)}, so {usd2(TOT_C)} / {usd(VAL)} = {n1(BE_TOT)} freed hours a month cover the cost.", "",
      f"What if the model overstates Cowork's work? Divide {n1(TOT_H)} hours by the error:"]
for lab, v in stb:
    nl.append(f"- {lab}: {n1(TOT_H)} / {n0(TOT_H / v)} = {n0(v)} hours, {'more' if v >= BE_TOT else 'less'} than the {n1(BE_TOT)} needed.")
nl += [f"Break point: {n1(TOT_H)} / {n1(BE_TOT)} = {n1(BP)}. " + (f"Only if the model were about {n0(BP) if BP >= 10 else n1(BP)} times too high would Cowork's real work fall below {n1(BE_TOT)} hours." if BP >= 1 else
                                                                 f"The modeled hours are already below the {n1(BE_TOT)} hours needed."), "",
       f"Check that does not rely on the model: at Day 30, ask each user how many hours Cowork freed last month. If the typical (median) answer is {n1(BE_U)} hours or more ({n1(BE_TOT)} / {n0(TOT_U)}), the cost is covered."]
notes(s, "\n".join(nl))

# ----- measurement plan
s = start("plan")
def systems_phrase(xs):
    xs = list(dict.fromkeys(xs))
    if all(x.lower().endswith(" system") for x in xs) and len(xs) > 1:
        return low1(cap1(join([low1(x[:-7]) if i else x[:-7] for i, x in enumerate(xs)]))) + " systems"
    return join([x if i == 0 else low1(x) for i, x in enumerate(xs)])
# Rule 49: the plan is a concrete first-30-days checklist for the business leader (steps, no asks)
if PATH == "kpi":
    nk = len(PR)
    head(s, "FIRST 30 DAYS", f"Four steps in the first 30 days turn the {words_n(nk)} KPI estimate{'s' if nk != 1 else ''} into measured figures",
         "Each step is done by the business leader or the KPI owner. Day 60 and Day 90 readouts follow.")
    sysp = systems_phrase([p["w"]["lib_system"] for p in PR])
    q_ = join(low1(p["w"]["queue"]) for p in PR)
    ms = [("WEEK 1", "Name owners", pick([f"One owner each for {join(low1(p['w']['cover']) for p in PR)}", f"One owner for each of the {words_n(nk)} KPIs"], 14, 2600000, maxl=4)),
          ("WEEK 2", "Pull baselines", pick([f"Today's level from the {low1(sysp)}", "Today's level from each owner's report"], 14, 2600000, maxl=4)),
          ("WEEK 3", "Point the time", pick([f"Freed time goes to {q_}", "Freed time goes to the work waiting on each KPI"], 14, 2600000, maxl=4)),
          ("DAY 30", "Re-run this case", "A fresh 30-day export, compared with the baselines")]
    btxt = "Day 60: midpoint check with a short pulse. Day 90: measured KPI change replaces the scenarios in this deck."
else:
    head(s, "FIRST 30 DAYS", "Four steps in the first 30 days add KPIs to this capacity case",
         "Each step is done by the business leader or whoever owns the work in each sub-category. Day 60 and Day 90 readouts follow.")
    ms = [("WEEK 1", "Send the pulse", "Ask hours freed and time spent on each sub-category"),
          ("WEEK 2", "Pick KPIs", pick([f"One KPI each for the top sub-categories, read from {systems_phrase([x['system'] for x in SUGG])}", "One KPI each for the top sub-categories"], 14, 2600000, maxl=4)),
          ("WEEK 3", "Name owners", "One owner per KPI, with today's level"),
          ("DAY 30", "Re-run this case", "A fresh 30-day export, with KPIs added")]
    btxt = "Day 60: pulse answers replace the assumed team time. Day 90: measured KPI change from each owner's system."
ry = 3350000
sh(s, "rect", M + 300000, ry, CW - 600000, 19050, NAVY)
seg = (CW - 600000) / 3
for i, (dd, nm, desc) in enumerate(ms):
    cx_ = M + 300000 + i * seg
    sh(s, "ellipse", cx_ - 130000, ry - 120000, 260000, 260000, ACC if i == 3 else NAVY)
    bw_ = 2600000; bx_ = min(max(cx_ - bw_ / 2, M), M + CW - bw_)
    al = "left" if i == 0 else ("right" if i == 3 else "center")
    tb(s, bx_, ry - 1000000, bw_, 320000, dd, 14, EYE if i == 3 else NAVY, True, align=al, ls=2)
    tb(s, bx_, ry - 640000, bw_, 400000, nm, 18, INK, True, HF, align=al)
    tb(s, bx_, ry + 300000, bw_, 1300000, desc, 14, INK, align=al)
sh(s, "rect", M, 5050000, CW, 850000, NAVY, paras=[{"text": "After the first 30 days", "sizePt": 14, "bold": True, "color": GOLD},
                                                  {"text": btxt, "sizePt": 16, "bold": True, "color": "FFFFFF"}])
src(s, "Systems of record: Cowork KPI library. Readouts re-run the Cowork business value tool on a fresh 30-day export.")
nl = ["A first-30-days checklist for the business leader. It names systems of record and leaves owner names blank, because no names were given in this session; fill them in before sharing.",
      f"Pulse questions (Day 0, 30, 60): How many hours of work did Cowork free up for you last month? Of those, roughly what share went into other productive work? The second answer tests the {REC_S} share back in the work. "
      "Also ask: roughly what share of your time goes to the work in each sub-category, named in plain words (Rule 8)?"]
if PATH == "kpi":
    nl.append("Day 30 baselines: " + "; ".join(f"{p['kpi']['name'].lower() if not p['kpi']['custom'] else p['w']['kpi']} from the {low1(p['w']['lib_system'])}" for p in PR) + ".")
    nl.append("Day 90: measured change replaces every scenario figure in this deck.")
else:
    nl.append("Suggested KPIs: " + "; ".join(f"{x['sub']}: {x['kpi']} ({x['system']})" for x in SUGG) + ".")
notes(s, "\n".join(nl))

# ----- appendix
s = start("appendix")
head(s, "APPENDIX", "How the figures in this case were produced", "Every figure carries one of six labels; inputs and assumptions are listed below.")
labs = [("Billed", "Cost from the usage export, USD"), ("Assisted", "Hours of work a person would otherwise have done; modeled"),
        ("Customer estimate", "Given by the group in this session"), ("Derived", "Arithmetic on the figures to the left"),
        ("Scenario", "Modeled KPI change at a stated input"), ("Illustrative", "An assumption the tool chose")]
lw = (CW - 5 * 120000) / 6
for i, (a, b) in enumerate(labs):
    x = M + i * (lw + 120000); dark = i in (0, 1)
    sh(s, "rect", x, 1850000, lw, 1050000, NAVY if dark else CARD, paras=[{"text": a, "sizePt": 14 if fits(a, 14, lw, True) else 13, "bold": True, "color": "FFFFFF" if dark else NAVY},
                                                                      {"text": b, "sizePt": 12, "color": "FFFFFF" if dark else INK}], shadow=SHD, line=None if dark else HAIR, lw=12700)
card(s, M, 3080000, CW, 2950000)
tb(s, M + 200000, 3180000, CW - 400000, 380000, "Inputs and assumptions", 15, INK, True)
def p_inputs_short(p):
    W = p["w"]; xs = []
    for nm, sl in p["slots"].items():
        v = sl["value"]
        if nm == "effort": t = f"{eff_str(p, True)} per {W['item']}"
        elif nm == "waiting": t = f"{ng(v)} {W['waiting_word']}"
        elif nm == "volume": t = (f"{ng(sl['each'])} each x {p['u']} people = {ng(kround(p['V'], 'count'))} a month" if sl.get("each") is not None else f"{ng(kround(p['V'], 'count'))} a month")
        elif nm == "cycle": t = f"{nu(v, p['unit'])} per {W['item']}"
        elif nm == "hands_on": t = f"{ng(v)} hands-on hrs"
        elif nm == "rate": t = f"{ng(v)}{sym(p['unit'])} today"
        elif nm == "target": t = f"target {ng(v)}{sym(p['unit'])}"
        elif nm == "outside_cost": t = f"{usd(v)} outside per {W['item']}"
        else: t = f"{ng(v)} sent outside"
        xs.append(t + asm(sl))
    return ", ".join(xs)
items = ["Assisted hours: modeled by the product from task completion signals, estimated human minutes and Cowork's share of the work.",
         f"Freed time counts only up to the team's own time on the work, and {REC_S} of it goes back into the work. More: hours ÷ hours per item. Faster: each item takes less time, 1 − 100 ÷ (100 + % more capacity). Better: rate rises by the same share, up to 100%.",
         (f"Session inputs (slide {INPUTS_NO}): {usd(RATE)} an hour; {REC_S} back in the work; " + "; ".join(p_inputs_short(p) for p in PR) + ".") if PATH == "kpi" else
         f"Session inputs (slide {INPUTS_NO}): {usd(RATE)} an hour; {REC_S} back in the work; skip-KPIs path; team time assumed at {SKIP_S}.",
         "Not claimed: cash savings, headcount change, or that KPI movement is caused by Cowork alone.",
         (f"Rows overlap and some are withheld for privacy: {usd(ROWCOST)} of {usd(TOT_C)} shows by sub-category." if src_c != "rows" else "The export gave no period totals, so cost and hours are the sum of its rows; rows can overlap.")]
isz = 13
while isz > 11 and sum(lines_of("• " + t, isz, CW - 400000) for t in items) * isz * 12700 * 1.2 > 2400000: isz -= 1
tb(s, M + 200000, 3560000, CW - 400000, 2400000, None, isz, INK, paras=[{"text": "• " + t, "sizePt": isz, "color": INK} for t in items])
src(s, f"Source: Cowork usage export{SYN} and data notes; session inputs, {SESS_DATE}.")
nl = ["Label definitions: Billed = cost from the usage export. Assisted = modeled human-equivalent hours from the export. Customer estimate = an answer given in this session. "
      f"Derived = arithmetic on other figures. Scenario = a modeled KPI change at a stated input. Illustrative = an assumption the tool chose ({DAYWK_SHORT} of team time where a priority sub-category's team time was not answered, and the three team-time levels on the other sub-categories page; 160-hour month is a convention). "
      "Library defaults used where a question was not answered are marked 'assumed'.",
      f"Totals: {usd2(TOT_C)} billed, {n1(TOT_H)} assisted hours, {SESS_TXT}, {USERS}, {PERIOD_TO}. Cowork users: {USERS_SRC}. Sub-category rows show {usd2(ROWCOST)}; the remaining {usd2(max(TOT_C - ROWCOST, 0))} is withheld or overlapping."]
if PERIOD_SRC == "assumed":
    nl.append(f"Period: the export carries no dates, so it is read as the {DAYS} days to {dfmt(D1)}, the window the A365 Business Analytics prompt asks for.")
elif PERIOD_SRC == "a365 pull":
    nl.append("Source: the usage table was pulled from A365 Analytics through its Cowork plugin (preview)"
              + (f" on {dfmt(datetime.date.fromisoformat(PULLED))}" if PULLED else "")
              + f", in the columns the A365 export gives, for {PERIOD_TO}.")
if TOTALS_NOTE: nl.append(TOTALS_NOTE)
else: nl.append("Totals source: " + ("the answers file" if "answers" in (src_s, src_u, src_h, src_c) else "the period totals file for this export") + ".")
if PATH == "kpi":
    for p in PR:
        for x in p["notes"]: nl.append(f"{p['w']['label']}: {x}")
notes(s, "\n".join(nl))

# ----- shared pages
if PATH == "kpi":
    prc = []
    for p in PR:
        W = p["w"]; v = p["val"](REC)
        if p["lens"] == "More":
            base = (f"{ng(p['W'])} {W['waiting_word']} ({'assumed' if p['slots']['waiting']['assumed'] else 'your estimate'})" if p["headline"] != "level" else
                    f"{ng(p['V'])} a month ({'assumed' if p['slots']['volume']['assumed'] else 'your estimate'})")
            tgt = (f"+{ng(v)} {W['items']} a month; cleared in about {n0(p['W'] / v)} months" if p["headline"] != "level" else f"About {n0(p['V'] + v)} a month")
            move = f"+{ng(v)} {W['items']}"
        elif p["lens"] == "Faster":
            base = f"{nu(p['before'], p['unit'])} per {W['item']} ({'assumed' if p['slots']['cycle']['assumed'] else 'your estimate'})"
            tgt = f"About {nu(v, p['unit'])} per {W['item']}"; move = f"{ng(p['before'])} → {nu(v, p['unit'])}"
        elif p["lens"] == "Better":
            u = sym(p["unit"])
            base = f"{ng(p['rate'])}{u} ({'assumed' if p['slots']['rate']['assumed'] else 'your estimate'})"
            tgt = f"About {ng(v)}{u}"; move = f"{ng(p['rate'])}{u} → {ng(v)}{u}"
        else:
            base = f"{ng(p['ovm'])} {W['items']} a month sent outside"
            tgt = f"+{ng(v)} {W['items']} in-house a month"; move = f"+{ng(v)} in-house"
        move = p_delta(p)   # Rule 45: KPI moves read as a change from today
        prc.append(dict(use=W["use"], short=W["short"], kpi=W["kpi"], move=move, system=W["system"], baseline=base, target=tgt, queue=W["queue"], objective=W["objective"], outcome=W["outcome"],
                        hours=reg(p["h"]), put=reg(p["counted"] * REC)))
else:
    prc = [dict(use=x["sub"], short=x["sub"], kpi=low1(x["kpi"]), move=f"+{n0(x['cap'])}% capacity", system=x["system"],
                baseline="Read at Day 30", target=f"Set by the owner; capacity +{n0(x['cap'])}% at {DAYWK_SHORT}", queue=cap1(x["freed"]), objective=x["freed"]) for x in SUGG]
MONTHLY = False   # moves carry their own unit and window (Rule 45)
CASE = dict(move_suffix=" a month" if MONTHLY else "", industry=INDUSTRY, total_hours=reg(TOT_H), sub_category_count=len(U), users=TOT_U, users_label=USERS, recapture=REC, rate=RATE, path=PATH,
            kpi_slides=(FIRST_KPI, LAST_KPI), priorities=prc,
            other_count=len(OTH) if PATH == "kpi" else 0, other_hours=reg(sum(r["h"] for r in OTH)) if PATH == "kpi" and OTH else 0,
            others_slide=slide_no("others") if "others" in POS else None)
reg(TOT_H * REC); reg(len(U)); reg(TOT_U)
start("intro"); intro_slide(POS["intro"], CASE)
start("modeled"); modeled_gains_slide(POS["modeled"], CASE)
start("realization"); realization_slide(POS["realization"], CASE)

# ---------------------------------------------------------------- checks
N = len(ORDER)
allp = [x for k in ORDER for x in SL[k]]

def fitcheck(patches):
    for p in patches:
        if p.get("op") not in ("add_text_box", "add_shape"): continue
        if p["x"] + p["cx"] > 12192000 + 1000 or p["y"] + p["cy"] > 6858000 + 1000:
            ERR.append(f"slide {p['slide'] + 1}: element runs off the slide at y={p['y'] + p['cy']}")
        if p.get("text") is None and not p.get("paragraphs"): continue
        paras = p.get("paragraphs") or [{"text": p["text"]}]
        ls_ = p.get("letterSpacingPt") or 0
        need = sum(lines_of(q["text"], q.get("sizePt", p["sizePt"]), p["cx"], p.get("fontFamily", BF), q.get("bold", p.get("bold", False)), ls_)
                   * q.get("sizePt", p["sizePt"]) * 12700 * 1.2 for q in paras)
        if need > p["cy"] + FIT_TOL:
            ERR.append(f"slide {p['slide'] + 1}: text needs {int(need)} EMU, box has {p['cy']}: {paras[0]['text'][:70]!r}")
fitcheck(allp)

def rule45_check():
    """Rule 45 in code: KPI moves read as changes from today; no takeaway band; one intro row per KPI;
    inputs 'Used for' names the slide and the job; the no-Cowork bar is grey."""
    if PATH != "kpi": return
    sgn = ("+", MINUS, "<")
    tiles = [q for q in SL["summary"] if q.get("op") == "add_shape" and q.get("paragraphs") and len(q["paragraphs"]) == 2 and q["paragraphs"][0].get("sizePt", 0) >= 24]
    kt = [q["paragraphs"][0]["text"] for q in tiles if not q["paragraphs"][0]["text"].startswith("$")]
    if len(kt) != len(PR) or not all(t.startswith(sgn) for t in kt): ERR.append(f"Rule 45: summary tiles must show a signed change for each KPI, got {kt}")
    if any(q.get("op") == "add_shape" and q.get("fill") == NAVY and str(q.get("text", "")).startswith("The share of freed time") for q in SL["summary"]):
        ERR.append("Rule 45: the summary still carries the takeaway band")
    nf = sum(1 for q in SL["summary"] if q.get("op") == "add_text_box" and q.get("sizePt") == 22 and str(q.get("text", "")).isdigit())
    if nf > 3: ERR.append(f"Rule 45: the summary has {nf} findings; explain at most two KPIs, then cost")
    rows = [q for q in SL["intro"] if q.get("op") == "add_shape" and q.get("fill") == ACC]
    if len(rows) != len(PR) or not all(q["paragraphs"][0]["text"].startswith(sgn) or q["paragraphs"][0]["text"].lower().startswith("less than one") for q in rows):
        ERR.append(f"Rule 45: the intro needs one KPI-move cell per priority, each a signed change ({len(rows)} for {len(PR)})")
    cells = [r[3] for r in INPUT_ROWS if r[4] != "hands_on" and (r[4] == "kpi" or not INPUT_GROUPED)]
    if not all(re.match(r"Slide \d+: \S", c) for c in cells): ERR.append(f"Rule 45: every inputs 'Used for' cell must read 'Slide N: what it does', got {[c for c in cells if not re.match(r'Slide \d+: ', c)]}")
    if INPUT_GROUPED:
        if sum(1 for r in INPUT_ROWS if r[4] == "kpi") != len(PR): ERR.append("Rule 45: the grouped inputs table needs one KPI row per sub-category")
        if not all(r[3].strip() for r in INPUT_ROWS): ERR.append("Rule 45: every grouped input needs what it does in 'Used for'")
    for p in PR:
        k = SL[f"kpi{p['i']}"]
        if p["lens"] != "More" or p["headline"] == "level":
            if not any(q.get("op") == "add_shape" and q.get("fill") == BASE for q in k): ERR.append(f"Rule 45: slide {slide_no('kpi%d' % p['i'])} has no grey no-Cowork bar")
rule45_check()

def rule46_check():
    """Rule 46: the intro's last column is the hedged outcome from the KPI library, never an objective the user did not state."""
    if PATH != "kpi": return
    hd = [q["paragraphs"][0]["text"] for q in SL["intro"] if q.get("paragraphs")]
    if "CAN LEAD TO" not in hd or "OBJECTIVE" in hd: ERR.append("Rule 46: the intro's last column must be headed CAN LEAD TO")
    last = [q["paragraphs"][0]["text"] for q in SL["intro"] if q.get("op") == "add_shape" and q.get("preset") == "rect" and q.get("fill") == NAVY and q.get("paragraphs")]
    want = [cap1(p["w"]["outcome"]) for p in PR]
    if last != want: ERR.append(f"Rule 46: intro outcomes must come from the KPI library ({last} vs {want})")
rule46_check()
if ERR:
    print("Layout errors:"); [print("  " + e) for e in ERR]; sys.exit(2)

# Rule 54: library or user text that names the work itself ("AI use cases assessed") may say use case
LEVEL_EXEMPT = [ANS_TEXT] + [d["sub"] for d in U.values()] + [str(v) for d in U.values() for r in (LIB.get((d["dom"], d["cat"], d["sub"])) or []) for v in r.values() if v]
hits, warns = lint.lint(allp, -1, exempt=LEVEL_EXEMPT); lint.report(hits, warns)
if hits: sys.exit("lint failed: rewrite the lines above")

# number trace (Rule 32): every number on a slide must come from the registry or from the case's own words
text_sources = ANS_TEXT + " " + " ".join(f"{d['sub']} {d['cat']}" for d in U.values())
for p in PR: text_sources += " " + " ".join(str(v) for v in (p["ref"] or {}).values())
for r in OTH: text_sources += f" {r['kpi']} {r['item']} {r['items']} {r['sub']}"
ext = [float(x.replace(",", "")) for x in re.findall(r"\d[\d,]*\.?\d*", text_sources) if x.replace(",", "").replace(".", "").isdigit()]
STRUCT = {str(i) for i in range(0, 7)} | {"10", "20", "40", "100", "160", "50", "30", "60", "90"}
bad = lint.numcheck(allp, list(NUMS) + ext, STRUCT)
if bad:
    print("Number trace failed:"); [print("  slide %s: %s in %r" % (b[0] + 1, b[1], b[2])) for b in bad]; sys.exit(3)

# ---------------------------------------------------------------- assemble
INIT = [{"op": "set_slide_size", "preset": "16:9"}] + [{"op": "add_slide"} for _ in range(N - 1)] + [
    {"op": "set_slide_background", "fill": GROUND}, {"op": "set_slide_background", "fill": NAVY, "slides": [0]}]
# The live engine re-centres shapes added in the same batch as set_slide_size (4:3 seed -> 16:9 shifts them 1,524,000 EMU right),
# so b1 carries only the slide size, the slides and their grounds; content starts in b2.
batches = [INIT[:], []]
for k in ORDER:
    if len(SL[k]) > PATCH_CAP: sys.exit(f"slide {POS[k] + 1} has {len(SL[k])} patches, over the batch cap")
    if len(batches[-1]) + len(SL[k]) > PATCH_CAP: batches.append([])
    batches[-1] += SL[k]
for f in glob.glob(os.path.join(args.out, "b*.json")): os.remove(f)
for j, b in enumerate(batches): json.dump(b, open(os.path.join(args.out, f"b{j + 1}.json"), "w"), ensure_ascii=False)

def title_of(key):
    for p in SL[key]:
        if p.get("op") in ("add_text_box",) and p.get("fontFamily") == HF and p.get("sizePt") in (24, 30): return p["text"]
    return ""
def scen(p): return {pc(r): round(p["val"](r), 2) for r in SCEN}
calc = dict(export=os.path.basename(args.export), period=[D0.isoformat(), D1.isoformat()], period_source=PERIOD_SRC, days=DAYS, industry=INDUSTRY, users_label=USERS, users_source=src_u,
            totals=dict(sessions=TOT_S, users=TOT_U, hours=TOT_H, cost=TOT_C, source=dict(sessions=src_s, users=src_u, hours=src_h, cost=src_c)),
            rowcost=round(ROWCOST, 2), labor_rate=RATE, recapture=REC, value_per_hour=VAL, path=PATH,
            break_even=dict(hours=round(BE_TOT, 2), per_user=round(BE_U, 2), per_user_alt=round(BE_U_ALT, 2), alt_rate=ALT,
                            modeled_per_user=round(MOD_U, 2), break_point=round(BP, 2), covers=COVERS, stress_multiples=mults),
            priorities=[dict(sub=p["sub"], kpi=p["kpi"]["name"], custom=p["kpi"]["custom"], lens=p["lens"], hours=p["h"], users=p["u"], cost=p["c"],
                             share=p["share"]["value"], share_assumed=p["share"]["assumed"], own_hours=p["own"], counted=p["counted"],
                             capacity_pct=round(p["cap"](REC) * 100, 2),
                             slots={k: dict(answer=v["answer"], value=v["value"], unit=v["unit"], assumed=v["assumed"]) for k, v in p["slots"].items()},
                             scenarios=scen(p), headline=p.get("headline"),
                             months_to_clear=round(p["W"] / p["val"](REC), 2) if p["lens"] == "More" and "W" in p else None) for p in PR],
            others=[dict(sub=r["sub"], lens=r["lens"], kpi=r["kpi"], hours=r["h"], users=r["u"], own_hours=r["own"], counted=round(r["cnt"], 2),
                         capacity_pct=round(r["cap"] * 100, 2), before=r.get("before", r.get("base")), after=round(r["after"], 2), unit=r.get("unit"),
                         source=r["src"], shown=r not in sum(OVERFLOW.values(), [])) for r in OTH],
            other_bucket=OTHER)
json.dump(calc, open(os.path.join(args.out, "calc.json"), "w"), indent=1, default=str)
manifest = dict(slides=[dict(n=POS[k] + 1, key=k, role=ROLES[POS[k]], title=title_of(k), patches=len(SL[k])) for k in ORDER],
                slide_count=N, batches=[len(b) for b in batches], patches=sum(len(b) for b in batches),
                batch_slides=[sorted({q["slide"] + 1 for q in b if "slide" in q}) for b in batches],
                checks=dict(lint_blocking=len(hits), lint_warnings=len(warns), layout_errors=0, required_pages="pass", number_trace="pass"),
                overflow={k: [r["sub"] for r in v] for k, v in OVERFLOW.items() if v})
manifest["inputs_layout"] = dict(grouped=INPUT_GROUPED, compact_title=COMPACT_IN, size=sz, rows=len(INPUT_ROWS),
                                 in_notes=len(OFF_TABLE), short_labels=any(r[4] == "names" for r in moved_rows))
json.dump(manifest, open(os.path.join(args.out, "manifest.json"), "w"), indent=1, ensure_ascii=False)
# Rule 50: a plain-text fallback, shown in chat only if the deck cannot be created or verified
_fb = [f"# {title_of('summary')}", "", f"Cowork usage export, {PERIOD_TO}: {n0(TOT_H)} hours of Cowork work, {usd(TOT_C)} cost, {USERS}.",
       f"Your inputs: {usd(RATE)} an hour; {REC_S} of freed time back in the work.", ""]
if PATH == "kpi":
    for p in PR:
        t = p_tile(p); _fb.append(f"- **{p['w']['label']}:** {t[0]}. {t[1]}")
else:
    _fb.append(f"- {n0(TOT_H * REC)} hours go back into the same work across {words_n(len(U))} sub-categories.")
_fb += [f"- **Cost:** {usd(TOT_C)} for {DAYS} days is covered if each Cowork user gets back {n1(BE_U)} hours a month; Cowork's modeled work is {n0(MOD_U)} hours per Cowork user.", "",
        "Figures are estimates until each KPI owner measures them."]
open(os.path.join(args.out, "summary.md"), "w").write("\n".join(_fb) + "\n")
print(f"built {N} slides in {len(batches)} batches {[len(b) for b in batches]} -> {args.out}")
for x in manifest["slides"]: print(f"  {x['n']:>2} {x['role']:<11} {x['title']}")
