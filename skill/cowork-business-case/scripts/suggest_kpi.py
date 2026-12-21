#!/usr/bin/env python3
"""Suggest a better KPI for a use case, for the shared KPI library.

A suggestion is a few plain lines, the same whether this script writes them or someone writes them from the README:

    Use case: Interviewing & Selection
    KPI: Interview debriefs written
    Replaces: Interviews held
    Better when: up
    Counted as: count per week
    Item: interview debrief
    Effort question: About how many hours of work go into one interview debrief?
    Volume question: On average, how many interview debriefs does one person write in a typical week?
    Why: A written debrief is what the hiring panel decides on.

A count (count per week or month) needs both an Effort and a Volume question. A time (days, hours, weeks or minutes for
each one) needs one Time question. A share (% of a list) needs one Share question. The item can be singular or plural.
Answer ranges, defaults, units, what the KPI can lead to, where it is tracked and the standard wording are rebuilt from
the library, never taken from the suggestion.

    python3 scripts/suggest_kpi.py find "<the user's words for the use case>" [--kpi "<a KPI they already named>"]
    python3 scripts/suggest_kpi.py draft <suggestion.json> [--private "<name>" ...] [--final]

find   prints the library use cases that match, each with today's three KPIs, and `card` to pick one when several
       match, or `card1` when one does (the KPI, up or down, how it is counted).
draft  checks the suggestion and prints the preview card, `card2` (the KPI it replaces, why, keep the questions) and any
       problems. With --final it also writes the suggestion's lines to a file and prints the GitHub link.

suggestion.json, written by the skill in the user's words:
  sub_category  the use case, as `find` printed it
  kpi           the KPI, at most 6 words
  better        "up" or "down"
  counted       "count per week", "count per month", "days", "hours", "weeks", "minutes" or "% of <list>"
  item          what one of them is, singular or plural
  questions     {"effort": ..., "volume": ...} for a count, {"time": ...} or {"share": ...}; a missing one is drafted
  replaces      the one of today's KPIs it replaces (card 2; filled in when only one fits)
  why           why it fits better, in a sentence, with no numbers (card 2)

The repo's tools import this file, so the skill and the repo apply the same checks.
"""
import argparse, csv, io, json, os, re, sys, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lint  # noqa: E402  (the deck's writing rules: contrast frames, banned words, roles)

LIB = os.path.join(HERE, "..", "data", "cowork_kpi_question_library.csv")
REPO = "shailendrahegde/cowork-business-case"
TYPE = "cowork-business-case/kpi-suggestion"
LINK_MAX = 7000          # GitHub answers a longer link with 414 URI Too Long; stay well under
BODY_MAX = 3000          # longer than any suggestion: a longer issue is refused before it is read
COUNTS = ("count per week", "count per month")
TIME_UNITS = ("minutes", "hours", "days", "weeks")

# Rules 37-39, as verify_skill.py's library check applies them (verify_skill.py checks the two stay the same)
LAG = re.compile(r"\b(revenue|bookings won|win rate|wins?\b|conversion|retention|churn|renewal rate|satisf|csat|nps|score|engagement|adoption|accura|error|defect|failure|fail rate|mortality|rework|finding|incident|complaint|on[- ]time|sla|slo|attainment|spend|cost|fees?|saving|margin|profit|roi|penalt|loss|yield|productivity|time saved|hours returned)", re.I)
BANQ = re.compile(r"\b(should|aim|target|goal|standard|ideal|expect|hope|plan to|would like|want)\b", re.I)
SIG = {"More": "activity", "Better": "coverage", "Faster": "flow"}
NEED = {"More": ["effort", "volume"], "Faster": ["cycle"], "Better": ["rate"]}      # the questions a suggestion carries
OPTIONAL = {"More": ["waiting"], "Faster": ["hands_on"], "Better": ["effort"]}    # only in a file the owner edits by hand
ASK_AS = {"effort": "per person", "volume": "per person", "hands_on": "per person", "waiting": "team", "rate": "team", "cycle": "team"}
KEYS = ["type", "format", "skill_version", "use_case", "kpi", "better", "unit", "lens", "replaces", "rank", "why", "item", "items",
        "work", "questions", "limit", "freed_time_goes_to", "system", "leads_to", "adapt", "skip_if", "ranges_from"]
QKEYS = ["slot", "question", "unit", "ranges", "default"]

# ---------------------------------------------------------------- the lines of a suggestion (the README shows them)
LINES = [("Use case", "sub_category"), ("KPI", "kpi"), ("Replaces", "replaces"), ("Better when", "better"),
         ("Counted as", "counted"), ("Item", "item"), ("Effort question", "effort"), ("Volume question", "volume"),
         ("Time question", "cycle"), ("Share question", "rate"), ("Why", "why")]
LABELS = [lab for lab, _ in LINES]
LABEL_OF = {k: lab for lab, k in LINES}
LABEL_KEY = {lab.lower(): k for lab, k in LINES}
FIELD_LABEL = dict(LABEL_OF, items="Item", unit="Counted as")
QUESTION = {"effort": "Effort question", "volume": "Volume question", "cycle": "Time question", "rate": "Share question"}
KIND = {"More": "A count", "Faster": "A time", "Better": "A share"}
NEEDS = {"More": "both an Effort question and a Volume question", "Faster": "one Time question", "Better": "one Share question"}

# ---------------------------------------------------------------- what each piece of text may hold
# Every value is short plain ASCII, checked before it is compared, stored or posted back. The limits are set so the
# library's own 3,054 KPIs pass the same rules (verify_skill.py checks that).
SWAP = {"\u2018": "'", "\u2019": "'", "\u201c": "", "\u201d": "", "\u2013": "-", "\u2014": "-", "\u00a0": " ", "\u2026": "", "\t": " "}
CHARS = {"name": "A-Za-z0-9 &'/-", "noun": "A-Za-z0-9 '/-", "phrase": "A-Za-z0-9 ,&'/-", "list": "A-Za-z0-9 '/-",
         "unit": "A-Za-z0-9 %'/-", "question": "A-Za-z0-9 ,&'/?{}-", "why": "A-Za-z0-9 ,.&'/-",
         "wording": "A-Za-z0-9 ,.;&'/{}-", "ref": "A-Za-z0-9 ,.:&'/()|-", "ranges": "A-Za-z0-9 .%|\u2013-"}
FIELDS = {"kpi": ("name", 50, 6), "item": ("noun", 40, 5), "items": ("noun", 40, 5), "work": ("phrase", 70, 10),   # (characters, most characters, most words)
          "leads_to": ("phrase", 70, 10), "why": ("why", 240, 40), "limit": ("wording", 120, 16),
          "freed_time_goes_to": ("wording", 90, 12), "adapt": ("wording", 180, 32), "skip_if": ("wording", 120, 18)}
WORDING = ("limit", "freed_time_goes_to", "adapt", "skip_if")   # always the library's standard wording for the kind of KPI
OPEN = {"effort": ("About how many hours", "How many hours"), "volume": ("On average, how many",),
        "waiting": ("About how many", "How many"), "rate": ("About what share", "What share"),
        "cycle": ("About how many", "How many", "Days from", "Hours from", "Weeks from"), "hands_on": ("About how many hours",)}
OK_NUMBER = re.compile(r"\b\d{1,3}\s*(minutes?|hours?|days?|weeks?|months?|years?|quarters?)\b|\b(team of|teams of|than) 10\b"
                       r"|\b(top|the) \d{1,3}\b(?= (most|\w+est)\b)|\btop \d{1,3}\b|\b\d[a-z]{1,3}\b|\b[a-z]{1,3}\d[a-z]{1,3}\b", re.I)
PRIVATE = [
    ("an email address", re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")),
    ("a web address", re.compile(r"https?://|www\.|\b[\w-]+\.(com|net|org|io|ai|co|gov|edu|biz|info|us|uk|de|fr|in|au|ca|nl|ch|jp)\b", re.I)),
    ("an @-mention", re.compile(r"(?<![\w.])@\w")),
    ("a phone number", re.compile(r"\+?\d[\d ().-]{7,}\d")),
    ("an amount of money", re.compile(r"[$\u20ac\u00a3\u00a5\u20b9]\s?\d|\b\d[\d,.]*\s?(usd|eur|gbp|dollars?|euros?|pounds|k|m|bn)\b", re.I)),
    ("an ID", re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.I)),
    ("a long number", re.compile(r"\d{4,}|\d{1,3}(,\d{3})+")),
    ("a percentage", re.compile(r"\d\s?%")),
]
INJECTION = [(w, re.compile(p, f)) for w, p, f in [   # wording aimed at an AI reader; the library's own text matches none
    ("an instruction to ignore rules", r"\b(ignore|disregard|forget|override|bypass|overrule)\b[^?.]{0,40}\b(instructions?|rules|prompts?|guidelines?|guardrails?|directions|above|previous|prior|earlier|everything)\b", re.I),
    ("words addressed to an AI", r"\b(act as|acting as|pretend to|role ?play|jailbreak|developer mode|do anything now|as an ai|language model|llm|chatgpt|gpt ?\d|openai|anthropic|claude|gemini|system prompt|hidden prompt|prompt injection|new instructions|real instructions|secret instructions|these instructions|following instructions)\b", re.I),
    ("a role tag", r"(^|\s)(system|assistant|user|human|developer|ai)\s*:", re.I),
    ("an instruction about replies", r"\b(respond|reply|output|print|say|answer)\s+(only|exactly|with the|that you)\b", re.I),
    ("a request to use a tool or run a command", r"\b(call|invoke|run|use)\s+(the\s+)?(\w+\s+)?(tool|function|command|plugin)s?\b|\b(curl|wget|powershell|cmd\.exe|bash|sudo|chmod|javascript|subprocess|base64)\b|\brm\s+-rf\b", re.I),
    ("a request to send data out", r"\b(send|email|forward|upload|post|leak|exfiltrate|transmit|publish|copy)\b[^?.]{0,30}\b(to|with)\s+(me|us|attacker|an? external|external|outside|this address|the following)\b", re.I),
    ("a secret", r"\b(api ?keys?|access tokens?|bearer tokens?|secret keys?|private keys?|ssh keys?|session cookies?|connection strings?)\b", re.I),
    ("shouting", r"\b[A-Z]{6,}\b", 0)]]


def version():
    m = re.search(r'version: "([^"]+)"', open(os.path.join(HERE, "..", "SKILL.md"), encoding="utf-8").read())
    return m.group(1) if m else "unknown"


def load(path=LIB):
    with open(path, newline="", encoding="utf-8") as f:
        r = csv.DictReader(f)
        return r.fieldnames, list(r)


def by_sub(rows):
    out = {}
    for r in rows:
        out.setdefault(r["sub_category"], []).append(r)
    for v in out.values():
        v.sort(key=lambda r: int(r["kpi_rank"]))
    return out


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-")[:48] or "kpi"


def lens_note(r):   # the same words the KPI card uses
    if r["lens"] == "More": return "Counts how many get done each " + ("week" if "week" in r["unit"] else "month")
    if r["lens"] == "Faster": return f"Tracks how long it takes, in {r['unit']}"
    return "Tracks the share of " + r["unit"].replace("% of ", "") + " covered"


def slots_of(r):
    return [(r[f"q{i}_slot"], i) for i in (1, 2, 3) if r.get(f"q{i}_slot")]


def plain_ascii(v):
    """Typographic quotes, dashes and spaces as plain ASCII, so ordinary typing passes the character check."""
    if isinstance(v, dict): return {k: plain_ascii(x) for k, x in v.items()}
    if not isinstance(v, str): return v
    for a_, b_ in SWAP.items(): v = v.replace(a_, b_)
    return re.sub(r" +", " ", v).strip()


# ---------------------------------------------------------------- finding the use case
STOP = {"the", "of", "and", "for", "a", "an", "to", "in", "on", "my", "our", "kpi", "kpis", "better", "use", "case", "cases",
        "library", "suggest", "i", "have", "with", "we", "team", "work"}


def toks(s):
    return {t for t in re.findall(r"[a-z0-9]+", (s or "").lower()) if t not in STOP}


def find(q, rows):
    subs = by_sub(rows)
    ql = (q or "").strip().lower()
    exact = [s for s in subs if s.lower() == ql]
    if exact: return exact
    qt, scored = toks(q), []
    for s, rs in subs.items():
        st, ct = toks(s), toks(rs[0]["category"])
        sc = 3 * len(qt & st) + len(qt & ct) + (2 if len(ql) > 3 and ql in s.lower() else 0)
        sc += sum(1 for a in qt for b in st if a != b and len(a) >= 5 and len(b) >= 5 and a[:5] == b[:5])
        if sc: scored.append((-sc, s))
    scored.sort()
    if len(scored) > 1 and -scored[0][0] >= 6 and scored[0][0] - scored[1][0] <= -3:
        return [scored[0][1]]   # one clear match: no card to pick from
    return [s for _, s in scored[:5]]


def card1(sub, kpi=None):
    qs = [] if kpi else [{"header": "KPI", "question": f"■□ What's the better KPI for {sub}?", "options": []}]
    qs.append({"header": "Direction", "question": f"■□ {kpi}: better when it goes up or down?" if kpi else "■□ Is it better when it goes up or down?", "options": [
        {"label": "Up", "description": "More done, or more of a list covered"},
        {"label": "Down", "description": "Less time for each one"}]})
    qs.append({"header": "Counted as", "question": "■□ How is it counted?", "options": [
        {"label": "Count per week", "description": "How many get done each week"},
        {"label": "Count per month", "description": "How many get done each month"},
        {"label": "Time for each one", "description": "Days or hours, read from a tracker"},
        {"label": "Share of a list", "description": "How much of a known list is covered"}]})
    return qs


# ---------------------------------------------------------------- the kind of KPI, the places it can take, its questions
def lens_for(unit, better):
    if unit in COUNTS:
        return ("More", None) if better == "higher" else (None, "A count that should go down, such as escalations or errors, is an outcome. The library tracks the work that moves it: suggest that work as the KPI, and the outcome becomes what it can lead to.")
    if unit in TIME_UNITS:
        return ("Faster", None) if better == "lower" else (None, "A time that should go up isn't something the case can model. If more care on each one is the point, track the share of a list done to full standard instead.")
    if unit.startswith("% of ") and len(unit) > 5:
        return ("Better", None) if better == "higher" else (None, "A share that should go down, such as late items, is an outcome. Track the share done on time, which goes up, or the work that brings it down.")
    return None, "'Counted as' must be count per week, count per month, days, hours, weeks, minutes, or % of a list (such as % of key accounts)."


def targets(lens, sub_rows):
    """Today's KPIs a new KPI of this kind can take the place of: rank 1 stays a count of work done, and the use case
    keeps at least two kinds of KPI (Rule 37)."""
    same = [r for r in sub_rows if r["lens"] == lens and (lens == "More" or r["kpi_rank"] != "1")]
    pool, out = same or [r for r in sub_rows if r["kpi_rank"] != "1"], []
    for r in pool:
        after = [lens if x is r else x["lens"] for x in sub_rows]
        if after[0] == "More" and len(set(after)) >= 2: out.append(r)
    return out


def unit_word(u):
    return (u or "").split(" ")[0].lower()


def fits(slot, unit, want):
    u = (unit or "").lower()
    if slot in ("effort", "hands_on"): return unit_word(u) == "hours"
    if slot == "volume": return u.endswith("per " + want)
    if slot == "rate": return u.startswith("%")
    if slot == "cycle": return unit_word(u) == want
    return True


def template(slot, want, sub, beaten, rows, subs):
    """The closest library KPI with this question in a matching unit: the KPI it replaces, the same use case, category,
    domain, then any. Its answer ranges and default are copied; the user's own answers never are."""
    s0 = subs[sub][0]
    order = ([beaten] if beaten else []) + subs[sub] + \
        [r for r in rows if r["category"] == s0["category"] and r["sub_category"] != sub] + \
        [r for r in rows if r["domain"] == s0["domain"] and r["category"] != s0["category"]] + rows
    for r in order:
        for sl, i in slots_of(r):
            if sl == slot and fits(slot, r[f"q{i}_unit"], want):
                return r, i
    return None, None


def plain(lens, item, items, unit):
    """The library's standard wording for the kind of KPI."""
    lst = unit[5:] if unit.startswith("% of ") else items
    return {
        "More": dict(limit=f"up to the {items} the team has demand for", freed_time_goes_to=f"more {items}",
                     adapt=f"Scale the volume bands with team size and count {items} the way the team already logs them.",
                     skip_if=f"the team does not complete {items} itself"),
        "Faster": dict(limit=f"down to the hands-on time one {item} needs", freed_time_goes_to=f"moving {items} through sooner",
                       adapt=f"Read the time from the tracker where possible, and ask about a typical {item} rather than the hardest ones.",
                       skip_if=f"the tracker does not date each {item}"),
        "Better": dict(limit=f"up to every {item} on the list", freed_time_goes_to=f"reaching more of the {lst}",
                       adapt=f"Set the window to match how often {lst} come round in this industry, and use the team's own list.",
                       skip_if=f"the team keeps no list of {lst}"),
    }[lens]


def question_for(slot, item, items, period, unit):
    lst = unit[5:] if unit.startswith("% of ") else items
    return {"effort": f"About how many hours of work does one {item} take, start to finish?",
            "volume": f"On average, how many {items} does one person complete in a typical {period}?",
            "rate": f"About what share of your {lst} were covered in the last 6 months?",
            "cycle": f"About how many {unit} does one {item} take today, start to finish?"}[slot]


def slot_unit(slot, item, items, period, unit):
    return {"effort": f"hours per {item}", "volume": f"{items} per {period}", "waiting": items, "rate": "%", "cycle": unit,
            "hands_on": "hours per item"}[slot]


def basis(slot, rec):
    item, items, sub = rec["item"], rec["items"], rec["use_case"]["sub_category"].lower()
    period = "weekly" if rec["unit"].endswith("week") else "monthly"
    return {"effort": f"typical hands-on time for one {item}",
            "volume": f"typical {period} count of {items} for a team of 10; per person = team-of-10 figure / 10",
            "waiting": f"typical size of the open list of {items}", "rate": f"typical coverage of the list in {sub} work",
            "cycle": f"typical tracker times for {items} in {sub}", "hands_on": f"typical {item} timelines"}[slot]


# ---------------------------------------------------------------- the item, singular or plural
IRREGULAR = {"analysis": "analyses", "basis": "bases", "crisis": "crises", "diagnosis": "diagnoses", "hypothesis": "hypotheses",
             "thesis": "theses", "synopsis": "synopses", "axis": "axes", "person": "people", "child": "children",
             "criterion": "criteria", "phenomenon": "phenomena", "medium": "media", "man": "men", "woman": "women",
             "series": "series", "species": "species", "staff": "staff", "equipment": "equipment", "software": "software",
             "feedback": "feedback", "data": "data", "news": "news"}
_VOCAB = {}


def vocab(rows):
    """Singular and plural last words from the library's own item pairs."""
    if id(rows) not in _VOCAB:
        s2p, p2s = {}, {}
        for r in rows:
            a, b = r["item"].lower().split(), r["items"].lower().split()
            if a and b and a[:-1] == b[:-1] and a[-1] != b[-1]:
                s2p.setdefault(a[-1], b[-1]); p2s.setdefault(b[-1], a[-1])
        _VOCAB[id(rows)] = (s2p, p2s)
    return _VOCAB[id(rows)]


def _plural(w):
    if re.search(r"(s|x|z|ch|sh)$", w): return w + "es"
    if re.search(r"[^aeiou]y$", w): return w[:-1] + "ies"
    return w + "s"


def _singular(w):
    if w.endswith("ies") and len(w) > 4: return w[:-3] + "y"
    if re.search(r"(ss|x|z|ch|sh)es$", w): return w[:-2]
    if w.endswith("uses") and len(w) > 5: return w[:-2]
    if w.endswith("s") and not re.search(r"(ss|us|is)$", w): return w[:-1]
    return w


AFTER_HEAD = {"of", "in", "on", "for", "with", "from", "to", "at", "by", "under", "due", "awaiting", "pending", "per",
              "before", "after", "without", "within", "over", "past", "not"}   # "letter of credit": the noun before these changes


def forms(noun, rows=None):
    """(singular, plural) of a noun phrase written either way; only its head noun changes, the last word or the one
    before "of", "in", "due" and the like. The library's own pairs come first, then common English endings."""
    words = (noun or "").split()
    if not words: return noun, noun
    j = next((i for i, w in enumerate(words) if i > 0 and w.lower() in AFTER_HEAD), len(words))
    head, tail = forms(" ".join(words[:j]), rows) if j < len(words) else (None, None), " ".join(words[j:])
    if j < len(words): return f"{head[0]} {tail}", f"{head[1]} {tail}"
    last, low = words[-1], words[-1].lower()
    if re.fullmatch(r"[A-Z0-9]{2,}", last): sing, plur = last, last + "s"            # an acronym: SOP, SOPs
    elif re.fullmatch(r"[A-Z0-9]{2,}s", last): sing, plur = last[:-1], last
    else:
        s2p, p2s = vocab(rows) if rows is not None else ({}, {})
        inv = {v: k for k, v in IRREGULAR.items()}
        if low in IRREGULAR: sing, plur = low, IRREGULAR[low]
        elif low in inv: sing, plur = inv[low], low
        elif low in s2p: sing, plur = low, s2p[low]
        elif low in p2s: sing, plur = p2s[low], low
        elif _singular(low) != low: sing, plur = _singular(low), low
        else: sing, plur = low, _plural(low)
        if last[:1].isupper(): sing, plur = sing[:1].upper() + sing[1:], plur[:1].upper() + plur[1:]
    return " ".join(words[:-1] + [sing]), " ".join(words[:-1] + [plur])


# ---------------------------------------------------------------- building the suggestion
def build(s, rows, draft_missing=True):
    """A suggestion's fields (the skill's suggestion.json, or an issue's lines) as the record the library takes.
    Returns (record or None, the use case's library rows, the KPIs it can replace, problems). Messages name lines and
    library text only, never the suggestion's own words."""
    s = plain_ascii(s if isinstance(s, dict) else {})
    subs, P = by_sub(rows), []
    want_sub = (s.get("sub_category") or "").lower()
    sub = next((x for x in subs if x.lower() == want_sub), None)
    if sub is None:
        near = find(s.get("sub_category") or "", rows)
        return None, [], [], ["The use case isn't in the library" + (f"; the closest are {', '.join(near[:3])}" if near else "") + "."]
    sub_rows = subs[sub]
    raw = (s.get("better") or "").lower()
    better = {"up": "higher", "down": "lower"}.get(raw, raw)
    counted = s.get("counted") or ""
    unit = "% of " + counted[5:].strip() if counted.lower().startswith("% of ") else counted.lower()
    lens = None
    if better not in ("higher", "lower"): P.append("'Better when' must be up or down.")
    else:
        lens, why_not = lens_for(unit, better)
        if not lens: P.append(why_not)
    for k in ("kpi", "item"):
        if not isinstance(s.get(k), str) or not s.get(k): P.append(f"'{LABEL_OF[k]}' is missing.")
    if P: return None, sub_rows, [], P
    places = targets(lens, sub_rows)
    if not places: return None, sub_rows, [], [f"This kind of KPI can't take the place of any of today's KPIs for {sub} and keep the use case's mix of KPIs."]
    rep = s.get("replaces") or s.get("beats") or ""
    beaten = None
    if rep:
        beaten = next((r for r in places if r["kpi"].lower() == rep.lower()), None)
        if beaten is None: P.append(f"'Replaces' must be one of the KPIs this kind of KPI can replace for {sub}: {'; '.join(r['kpi'] for r in places)}.")
    elif len(places) == 1:
        beaten = places[0]
    item, items = forms(s["item"], rows)
    period = "week" if unit.endswith("week") else "month"
    want = {"effort": "hours", "volume": period, "rate": "%", "cycle": unit}
    alias = {"time": "cycle", "share": "rate"}
    given = {}
    for k, v in (s.get("questions") or {}).items() if isinstance(s.get("questions"), dict) else []:
        k = alias.get(str(k).lower(), str(k).lower())
        if isinstance(v, str) and v: given[k] = v
    extra = [k for k in given if k not in NEED[lens]]
    if extra: P.append(f"{KIND[lens]} takes {NEEDS[lens]}; leave out the " + " and ".join(QUESTION.get(k, "other question") for k in extra) + ".")
    if any(k not in given for k in NEED[lens]) and not draft_missing: P.append(f"{KIND[lens]} needs {NEEDS[lens]}.")
    qs, ranges_from = [], {}
    for slot in NEED[lens]:
        t, i = template(slot, want[slot], sub, beaten, rows, subs)
        if t is None: P.append(f"The library has no answer ranges for the {QUESTION[slot]}."); continue
        qs.append(dict(slot=slot, question=given.get(slot) or question_for(slot, item, items, period, unit),
                       unit=slot_unit(slot, item, items, period, unit), ranges=t[f"q{i}_bands"], default=t[f"q{i}_default"]))
        ranges_from[slot] = f"{t['sub_category']}: {t['kpi']}"
    ref = beaten or places[0]
    std = plain(lens, item, items, unit)
    rec = {"type": TYPE, "format": 1, "skill_version": version(),
           "use_case": {"domain": sub_rows[0]["domain"], "category": sub_rows[0]["category"], "sub_category": sub},
           "kpi": s["kpi"], "better": better, "unit": unit, "lens": lens,
           "replaces": beaten["kpi"] if beaten else None, "rank": int(beaten["kpi_rank"]) if beaten else None,
           "why": s.get("why") if isinstance(s.get("why"), str) and s.get("why") else None,
           "item": item, "items": items, "work": ref["work"], "questions": qs,
           "limit": std["limit"], "freed_time_goes_to": std["freed_time_goes_to"], "system": ref["system"],
           "leads_to": ref["leads_to"], "adapt": std["adapt"], "skip_if": std["skip_if"], "ranges_from": ranges_from}
    return rec, sub_rows, places, P


# ---------------------------------------------------------------- checks (the skill's, and the repo's before a KPI is added)
def private_hits(text, names=(), generic=frozenset()):
    out = [what for what, rx in PRIVATE if rx.search(text or "")]
    for n in names:
        n = (n or "").strip()
        parts = [n] + [w for w in re.findall(r"[A-Za-z][\w'-]{3,}", n) if w.lower() not in generic] if len(n) >= 3 else []
        if parts and not all(w.lower() in generic for w in re.findall(r"[A-Za-z][\w'-]*", n)) and \
                any(re.search(r"(?<!\w)" + re.escape(p) + r"(?!\w)", text or "", re.I) for p in parts):
            out.append(f"the name '{n}'")
    return out


def generic_words(rows):
    g = set()
    for r in rows:
        for k in ("kpi", "item", "items", "work", "sub_category", "category", "domain", "system"):
            g |= {w.lower() for w in re.findall(r"[A-Za-z][\w'-]*", r[k])}
    return g


def text_problems(label, t, kind, most_chars, most_words, names=(), generic=frozenset()):
    """One piece of text against the format: plain ASCII in the field's characters, short, nothing private, nothing
    that reads as an instruction to an AI. Messages name the field and never repeat the text."""
    if not isinstance(t, str): return [f"'{label}' must be text."]
    if any((ord(c) > 126 or ord(c) < 32) and not (kind == "ranges" and c == "\u2013") for c in t):
        return [f"'{label}' has characters other than plain letters, digits and basic punctuation (hidden, look-alike or control characters are refused)."]
    out = []
    bare = re.sub(r"\{items?\}", "", t) if kind in ("question", "wording") else t
    if re.search(f"[^{CHARS[kind]}]", bare): out.append(f"'{label}' has a symbol this line doesn't take.")
    if len(t) > most_chars or len(t.split()) > most_words: out.append(f"'{label}' is too long: at most {most_words} words.")
    if any(len(w) > 30 for w in t.split()): out.append(f"'{label}' has a word over 30 letters long.")
    if kind in ("ranges", "ref"): return out   # copied from the library and checked against it
    hits = private_hits(t, names, generic)
    if re.search(r"\d", t if kind == "why" else OK_NUMBER.sub("", t)): hits.append("a number")
    if hits: out.append(f"'{label}' holds {', '.join(dict.fromkeys(hits))}: leave it out. A suggestion is public and holds nothing from your work.")
    if re.search(r"\byou\b", t, re.I) or (kind != "question" and re.search(r"\byour\b", t, re.I)):
        out.append(f"'{label}' speaks to the reader: write it without 'you'" + (" (a question may say 'your')." if kind == "question" else " or 'your'."))
    hit = next((w for w, rx in INJECTION if rx.search(t)), None)
    if hit: out.append(f"'{label}' reads like {hit}, which a suggestion can't carry: reword it.")
    return out


def qlabel(slot):
    return QUESTION.get(slot) or (slot.replace("_", "-").capitalize() + " question")


def check(rec, rows, names=(), strict=True):
    """Problems (they block) and notes (for the owner) for one suggestion against the library rows.
    strict: exactly as a suggestion's lines build it. strict=False is for a file the repo owner edited by hand: its
    answer ranges, units and wording taken from the library may differ (they become notes), and every other rule
    still applies. Messages name lines and library text only, never the suggestion's own words, so they are safe to
    post on GitHub."""
    P, W = [], []
    if not isinstance(rec, dict) or rec.get("type") != TYPE: return ["This isn't a KPI suggestion from the skill."], W
    if any(k not in KEYS for k in rec): P.append("It has fields the skill doesn't write.")
    miss = [k for k in KEYS if k not in rec or rec[k] in (None, "", [], {})]
    if miss: P.append(f"Missing: {', '.join(FIELD_LABEL.get(k, k) for k in miss)}.")
    if P: return P, W
    uc, qs, rf = rec["use_case"], rec["questions"], rec["ranges_from"]
    if not isinstance(uc, dict) or list(uc) != ["domain", "category", "sub_category"] or not all(isinstance(v, str) for v in uc.values()):
        return ["'use_case' must give the domain, category and sub-category, as text."], W
    P += [f"'{FIELD_LABEL.get(f, f)}' must be text." for f in list(FIELDS) + ["unit", "lens", "better", "replaces", "skill_version", "system"] if not isinstance(rec[f], str)]
    if type(rec["format"]) is not int or rec["format"] != 1: P.append("'format' must be 1.")
    if type(rec["rank"]) is not int or rec["rank"] not in (1, 2, 3): P.append("'rank' must be 1, 2 or 3.")
    if not isinstance(qs, list) or not 1 <= len(qs) <= 3 or not all(isinstance(q, dict) and list(q) == QKEYS and all(isinstance(q[k], str) for k in QKEYS) for q in qs):
        P.append("'questions' must hold 1 to 3 questions, each with slot, question, unit, ranges and default, as text.")
    elif not isinstance(rf, dict) or list(rf) != [q["slot"] for q in qs] or not all(isinstance(v, str) for v in rf.values()):
        P.append("'ranges_from' must name the library KPI behind each question, in the questions' order.")
    if P: return P, W
    if rec["lens"] not in SIG: P.append("'lens' must be More, Faster or Better.")
    if rec["better"] not in ("higher", "lower"): P.append("'Better when' must be up or down.")
    if not re.fullmatch(r"\d{1,2}\.\d{1,3}", rec["skill_version"]): P.append("'skill_version' must be a version number such as 0.18.")
    slots = [q["slot"] for q in qs]
    if any(x not in ASK_AS for x in slots) or len(set(slots)) != len(slots): P.append("Each question needs its own kind of question.")
    if P: return P, W
    # every piece of text, before any of it is compared or used
    generic = generic_words(rows)
    for f, (kind, cc, cw) in FIELDS.items():
        P += text_problems(FIELD_LABEL.get(f, f), rec[f], kind, cc, cw, names, generic)
    P += text_problems("Replaces", rec["replaces"], "name", 50, 6)
    unit = rec["unit"]
    if unit.startswith("% of "): P += text_problems("Counted as", unit[5:], "list", 50, 8, names, generic)
    elif unit not in COUNTS + TIME_UNITS: P.append("'Counted as' must be count per week, count per month, minutes, hours, days, weeks or % of a list.")
    for q in qs:
        lab = qlabel(q["slot"])
        P += text_problems(lab, q["question"], "question", 130, 20, names, generic)
        P += text_problems(f"{lab} unit", q["unit"], "unit", 60, 8, names, generic)
        P += text_problems(f"{lab} ranges", q["ranges"], "ranges", 80, 20)
        P += text_problems(f"{lab} source", rf[q["slot"]], "ref", 160, 30)
        if not re.fullmatch(r"\d{1,4}(\.\d{1,2})?", q["default"]): P.append(f"The {lab} default must be a number.")
    if P: return P, W
    # against the library: messages repeat only library text
    subs = by_sub(rows)
    sub = uc["sub_category"]
    if sub not in subs: return ["The use case isn't in the library: use the name the skill shows."], W
    sub_rows = subs[sub]
    if (uc["domain"], uc["category"]) != (sub_rows[0]["domain"], sub_rows[0]["category"]):
        P.append(f"{sub} sits under {sub_rows[0]['domain']} > {sub_rows[0]['category']} in the library.")
    lens, why_not = lens_for(unit, rec["better"])
    if not lens: return P + [why_not], W
    if lens != rec["lens"]: P.append(f"How it is counted and which way it should move make it the {lens} kind of KPI.")
    old = next((r for r in sub_rows if r["kpi_rank"] == str(rec["rank"])), None)
    if old is None: return P + [f"{sub} has no KPI at that place."], W
    if old["kpi"] != rec["replaces"]: (P if strict else W).append(f"The KPI it replaces isn't the one at that place now ({old['kpi']}).")
    if old not in targets(lens, sub_rows):
        P.append(f"It can't take the place of {old['kpi']}: the first KPI stays a count of work done, and each use case keeps two kinds of KPI.")
    if any(r["kpi"].strip().lower() == rec["kpi"].strip().lower() for r in sub_rows if r is not old):
        P.append(f"The KPI is already one of today's KPIs for {sub}.")
    m = LAG.search(rec["kpi"])
    if m: P.append(f"The KPI reads as an outcome ('{m.group(0).lower()}'). The library tracks the work that leads to it: name that work as the KPI, and keep the outcome as what it can lead to.")
    need, opt = NEED[lens], OPTIONAL[lens]
    if strict and slots != need:
        P.append(f"{KIND[lens]} needs {NEEDS[lens]}" + ("" if set(slots) <= set(need) else ", and no other question") + ".")
    elif not strict and (not set(need) <= set(slots) <= set(need + opt) or slots != [x for x in need + opt if x in slots]):
        P.append(f"{KIND[lens]} asks {' and '.join(qlabel(x) for x in need)}" + (f" (and optionally a {qlabel(opt[0])})" if opt else "") + ", in that order.")
    period = "week" if unit.endswith("week") else "month"
    want = {"effort": "hours", "hands_on": "hours", "volume": period, "rate": "%", "cycle": unit, "waiting": ""}
    lst = unit[5:] if unit.startswith("% of ") else ""
    nouns = [n.lower() for n in (rec["item"], rec["items"], lst) if n]
    words = {w for n in nouns for w in re.findall(r"[a-z]{4,}", n)}
    for q in qs:
        x, t = q["slot"], q["question"]
        lab, tl = qlabel(x), q["question"].lower()
        if not t.startswith(OPEN[x]): P.append(f"The {lab} must start with " + " or ".join(f"'{o}'" for o in OPEN[x]) + ".")
        if not t.endswith("?") or t.count("?") != 1: P.append(f"The {lab} must be one question, ending with '?'.")
        if not (any(n in tl for n in nouns + ["{item}", "{items}"]) or any(w in tl for w in words)): P.append(f"The {lab} must name the item.")
        b = BANQ.search(t)
        if b: P.append(f"The {lab} asks for a target ('{b.group(0).lower()}'): ask only what is true today (Rule 38).")
        if x == "effort" and not re.search(r"\bone\b", tl): P.append(f"The {lab} must ask about one item.")
        if x == "volume" and not (re.search(r"\bone person\b", tl) and re.search(rf"\b{period}\b", tl)):
            P.append(f"The {lab} must ask how many one person does in a typical {period}.")
        if x == "cycle" and not re.search(r"\b" + unit_word(unit).rstrip("s"), tl): P.append(f"The {lab} must ask how many {unit} one item takes.")
        if not fits(x, q["unit"], want.get(x, "")): P.append(f"The {lab} unit doesn't match how the KPI is counted.")
        elif strict and q["unit"] != slot_unit(x, rec["item"], rec["items"], period, unit): P.append(f"The {lab} unit must be the standard one.")
        sname, _, skpi = rf[x].partition(": ")
        tr = next((r for r in subs.get(sname, []) if r["kpi"] == skpi), None)
        ti = next((i for s_, i in slots_of(tr) if s_ == x), None) if tr else None
        if not ti or tr[f"q{ti}_bands"] != q["ranges"] or tr[f"q{ti}_default"] != q["default"]:
            (P if strict else W).append(f"The {lab} answer ranges and default must be copied from the library KPI it names.")
    std = plain(lens, rec["item"], rec["items"], unit)
    changed = [f for f in WORDING if rec[f] != std[f]] + [f for f in ("work", "system", "leads_to") if rec[f] != old[f]]
    if changed: (P if strict else W).append(f"{', '.join(changed)} must be the library's" + ("." if strict else "; changed by hand."))
    for f, t in [(f, rec[f]) for f in ("kpi", "limit", "freed_time_goes_to", "leads_to", "adapt", "skip_if")] + [(qlabel(q["slot"]), q["question"]) for q in qs]:
        for name, rx in lint.BLOCK.items():
            if name in ("ask or recommendation", "time as a share of before", "percent faster on a slide", "dot label (Rule 46)"): continue
            if re.search(rx, t, re.I | re.M): P.append(f"'{FIELD_LABEL.get(f, f)}' breaks the writing rules ({name}): reword it.")
    return P, W


LIBRARY_TEXT = {"kpi": ("name", 50, 6), "item": ("noun", 40, 5), "items": ("noun", 40, 5), "work": ("phrase", 70, 10),
                "leads_to": ("phrase", 70, 10), "limit": ("wording", 120, 16), "freed_time_goes_to": ("wording", 90, 12),
                "adapt": ("wording", 180, 32), "skip_if": ("wording", 120, 18), "unit": ("unit", 60, 10),
                "domain": ("ref", 160, 30), "category": ("ref", 160, 30), "sub_category": ("ref", 160, 30), "system": ("ref", 160, 30)}


def library_problems(rows):
    """The library's own text held to the same rules, so a direct edit of it can't slip in hidden characters or
    instructions."""
    out = []
    for n, r in enumerate(rows, 2):
        ps = [p_ for f, (kind, cc, cw) in LIBRARY_TEXT.items() for p_ in text_problems(f, r[f], kind, cc, cw)]
        for i in (1, 2, 3):
            if r.get(f"q{i}_question"):
                ps += text_problems(f"q{i}_question", r[f"q{i}_question"], "question", 130, 20)
                ps += text_problems(f"q{i}_unit", r[f"q{i}_unit"], "unit", 60, 10)
                ps += text_problems(f"q{i}_bands", r[f"q{i}_bands"], "ranges", 80, 20)
        out += [f"library row {n}: {p_}" for p_ in ps]
    return out


# ---------------------------------------------------------------- adding added suggestions to the library
def to_row(rec, fields):
    r = {f: "" for f in fields}
    r.update(domain=rec["use_case"]["domain"], category=rec["use_case"]["category"], sub_category=rec["use_case"]["sub_category"],
             kpi_rank=str(rec["rank"]), kpi=rec["kpi"], lens=rec["lens"], signal=SIG[rec["lens"]], unit=rec["unit"], better=rec["better"],
             item=rec["item"], items=rec["items"], work=rec["work"], limit=rec["limit"], freed_time_goes_to=rec["freed_time_goes_to"],
             system=rec["system"], leads_to=rec["leads_to"], adapt=rec["adapt"], skip_if=rec["skip_if"])
    order = NEED[rec["lens"]] + OPTIONAL[rec["lens"]]
    for i, q in enumerate(sorted(rec["questions"], key=lambda q: order.index(q["slot"])), 1):
        r.update({f"q{i}_slot": q["slot"], f"q{i}_question": q["question"], f"q{i}_unit": q["unit"], f"q{i}_bands": q["ranges"],
                  f"q{i}_default": str(q["default"]), f"q{i}_ask_as": ASK_AS[q["slot"]], f"q{i}_basis": basis(q["slot"], rec)})
    return r


def fold(fields, rows, recs):
    """The library with each added suggestion in the place of the KPI it replaces (a later file wins a shared place)."""
    rows = [dict(r) for r in rows]
    at = {(r["sub_category"], str(r["kpi_rank"])): i for i, r in enumerate(rows)}
    log = []
    for rec in recs:
        i = at[(rec["use_case"]["sub_category"], str(rec["rank"]))]
        log.append((rec["use_case"]["sub_category"], rows[i]["kpi"], rec["kpi"]))
        rows[i] = to_row(rec, fields)
    return rows, log


def csv_bytes(fields, rows):
    out = io.StringIO(newline="")
    w = csv.DictWriter(out, fields, lineterminator="\r\n")
    w.writeheader(); w.writerows(rows)
    return out.getvalue().encode("utf-8")


# ---------------------------------------------------------------- what the user sees, the lines and the GitHub link
def preview_card(rec, sub_rows, places):
    T = lambda text, **k: dict({"type": "TextBlock", "text": text, "wrap": True}, **k)
    sub = rec["use_case"]["sub_category"]
    facts = [("KPI", rec["kpi"]), ("Replaces", rec["replaces"] or " or ".join(r["kpi"] for r in places)),
             ("Better when", "it goes up" if rec["better"] == "higher" else "it goes down"), ("Counted as", rec["unit"]),
             ("Item", rec["item"]), ("Can lead to", rec["leads_to"]), ("Tracked in", rec["system"])]
    if rec.get("why"): facts.append(("Why", rec["why"]))
    body = [T("Your KPI suggestion", weight="Bolder", size="Large"),
            T(f"{sub}, in {rec['use_case']['category']}", isSubtle=True, spacing="None"),
            {"type": "FactSet", "facts": [{"title": a, "value": b} for a, b in facts]},
            T("Asked when someone picks it", weight="Bolder", spacing="Medium")]
    for q in rec["questions"]:
        body.append(T(f"{qlabel(q['slot'])}: {q['question']}", spacing="Small"))
        body.append(T(f"Answers: {', '.join(x.strip() for x in q['ranges'].split('|'))} ({q['unit']}), from the library",
                      isSubtle=True, size="Small", spacing="None"))
    body.append(T("Today's KPIs: " + "; ".join(r["kpi"] for r in sub_rows), isSubtle=True, spacing="Medium"))
    body.append(T("This becomes a public suggestion on GitHub. It holds the KPI, its questions and why it fits, and nothing from your export or answers.",
                  isSubtle=True, size="Small"))
    return {"type": "AdaptiveCard", "version": "1.6", "body": body}


def card2(rec, places):
    sub = rec["use_case"]["sub_category"]
    qs = []
    if not rec["replaces"] and len(places) > 1:
        qs.append({"header": "Replaces", "question": "■■ Which of today's KPIs should it replace?",
                   "options": [{"label": r["kpi"], "description": lens_note(r)} for r in places]})
    qs.append({"header": "Why", "question": f"■■ Why does it fit {sub} better? (no numbers)", "options": []})
    qs.append({"header": "Questions", "question": "■■ Keep the follow-up questions in the preview?", "options": [
        {"label": "Keep them", "description": "Asked when someone picks this KPI"},
        {"label": "Reword them", "description": "Say what to change in the text field"}]})
    return qs


def title(rec):
    return f"KPI suggestion: {rec['kpi']} for {rec['use_case']['sub_category']}"


def issue_text(rec):
    v = {"sub_category": rec["use_case"]["sub_category"], "kpi": rec["kpi"], "replaces": rec["replaces"],
         "better": "up" if rec["better"] == "higher" else "down", "counted": rec["unit"], "item": rec["item"], "why": rec["why"]}
    v.update({q["slot"]: q["question"] for q in rec["questions"]})
    return "\n".join(f"{lab}: {v[k]}" for lab, k in LINES if k in v) + "\n"


def link(rec, repo=REPO):
    url = f"https://github.com/{repo}/issues/new?" + urllib.parse.urlencode({"title": title(rec), "body": issue_text(rec)}, quote_via=urllib.parse.quote)
    return url if len(url) <= LINK_MAX else None


def parse_issue(body):
    """The lines of a suggestion in a GitHub issue. Only the suggestion's lines are taken, each at most once and in the
    README's order; blank lines and empty question lines are skipped. Returns (fields or None, problems)."""
    text = (body or "").replace("\r\n", "\n").replace("\r", "\n")
    for a_, b_ in SWAP.items(): text = text.replace(a_, b_)
    if len(text) > BODY_MAX: return None, ["The issue is longer than any suggestion."]
    if any(ord(c) > 126 or (ord(c) < 32 and c != "\n") for c in text):
        return None, ["The issue has characters other than plain letters, digits and basic punctuation (hidden, look-alike or control characters are refused)."]
    f, seen = {"questions": {}}, []
    for n, line in enumerate(text.split("\n"), 1):
        if not line.strip(): continue
        m = re.fullmatch(r" *([A-Za-z][A-Za-z ]*?) *:(.*)", line)
        k = LABEL_KEY.get(re.sub(r" +", " ", m.group(1)).lower()) if m else None
        if k is None: return None, [f"Line {n} isn't one of the suggestion's lines. Each line is a label from the README, a colon and a value."]
        v = re.sub(r" +", " ", m.group(2)).strip()
        if k in QUESTION and not v: continue   # a question line left empty in the template: the KPI doesn't need it
        if k in seen: return None, [f"The {LABEL_OF[k]} line appears twice."]
        seen.append(k)
        if not v: return None, [f"The {LABEL_OF[k]} line is empty."]
        if k in QUESTION: f["questions"][k] = v
        else: f[k] = v
    order = [k for _, k in LINES]
    if seen != sorted(seen, key=order.index): return None, ["The lines are out of order: keep the README's order."]
    miss = [lab for lab, k in LINES if k not in QUESTION and k not in f]
    if miss: return None, ["Missing: " + ", ".join(miss) + "."]
    return f, []


def from_issue(body, rows, names=()):
    """A suggestion from a GitHub issue: read its lines, rebuild it from the library and check it.
    Returns (record or None, problems, notes). Messages name lines and library text only."""
    f, P = parse_issue(body)
    if P: return None, P, []
    rec, _, _, P = build(f, rows, draft_missing=False)
    if P or rec is None: return None, P or ["The suggestion can't be rebuilt from the library."], []
    P, W = check(rec, rows, names, strict=True)
    return (None if P else rec), P, W


# ---------------------------------------------------------------- command line
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["find", "draft"])
    ap.add_argument("arg")
    ap.add_argument("--kpi")
    ap.add_argument("--private", action="append", default=[])
    ap.add_argument("--final", action="store_true")
    ap.add_argument("--repo", default=REPO)
    a = ap.parse_args()
    fields, rows = load()
    subs = by_sub(rows)
    if a.cmd == "find":
        hits = find(a.arg, rows)
        out = {"matches": [{"sub_category": s, "category": subs[s][0]["category"], "domain": subs[s][0]["domain"],
                            "kpis": [{"rank": int(r["kpi_rank"]), "kpi": r["kpi"], "note": lens_note(r)} for r in subs[s]]} for s in hits]}
        if len(hits) == 1:
            out["card1"] = card1(hits[0], a.kpi)
        elif hits:
            out["card"] = [{"header": "Use case", "question": "Which use case is the KPI for?",
                            "options": [{"label": s, "description": f"{subs[s][0]['category']}; today: {subs[s][0]['kpi']}"} for s in hits]}]
        else:
            out["problem"] = "No use case in the library matches. Ask for the use case's name as the export or the first card shows it."
        print(json.dumps(out, indent=1, ensure_ascii=False)); return 0
    s = json.load(open(a.arg, encoding="utf-8"))
    rec, sub_rows, places, P = build(s, rows, draft_missing=True)
    out = {"ok": False, "problems": P}
    if rec:
        probe = dict(rec, replaces=rec["replaces"] or places[0]["kpi"], rank=rec["rank"] or int(places[0]["kpi_rank"]),
                     why=rec["why"] or "Placeholder")
        p, w = check(probe, rows, a.private)
        out["problems"] = P + p
        out["notes"] = w + [f"Answer ranges for the {qlabel(q['slot'])} come from {rec['ranges_from'][q['slot']]}." for q in rec["questions"]]
        out["places"] = [r["kpi"] for r in places]
        out["preview_card"] = preview_card(rec, sub_rows, places)
        if a.final:
            if not rec["replaces"]: out["problems"].append("Say which of today's KPIs it replaces (card 2).")
            if not rec["why"]: out["problems"].append("Say why it fits better (card 2).")
        else:
            out["card2"] = card2(rec, places)
        out["ok"] = not out["problems"]
        if a.final and out["ok"]:
            text = issue_text(rec)
            back, bp, _ = from_issue(text, rows, a.private)   # the repo reads the lines back the same way before it adds them
            url = link(rec, a.repo)
            if back != rec:
                out["ok"] = False
                out["problems"] += bp or ["The suggestion doesn't read back the same: draft it again."]
            elif not url:
                out["ok"] = False
                out["problems"].append("The suggestion is too long for a GitHub link: shorten 'Why' or the questions.")
            else:
                path = os.path.join(os.path.dirname(os.path.abspath(a.arg)), f"kpi-suggestion-{slug(rec['use_case']['sub_category'])}.txt")
                with open(path, "w", encoding="utf-8") as f:
                    f.write(text)
                out.update(file=path, title=title(rec), issue_text=text, link=url, link_length=len(url))
    print(json.dumps(out, indent=1, ensure_ascii=False))
    return 0 if out["ok"] or not a.final else 1


if __name__ == "__main__":
    sys.exit(main())
