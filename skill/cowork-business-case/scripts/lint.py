"""Writing lint for Cowork business case decks.
Runs on every patch that carries visible text or speaker notes.
Blocking hits stop the build; warnings are reported for review."""
import re, json, sys

BANNED = ("unlock|unleash|leverage|empower|transform|transformative|journey|seamless|robust|game-changer|"
          "supercharge|harness|elevate|delve|landscape|paradigm|synergy|holistic|cutting-edge|best-in-class|"
          "world-class|next-level|drive value|it's worth noting|importantly|crucially|ultimately|simply put|"
          "at the end of the day|north star|move the needle|low-hanging fruit")
BLOCK = {
    "contrast frame": r"\bnot (just|only|merely)\b|,\s*not\s+(the\s+)?\w+|\b(isn't|is not|aren't|are not)\b.{0,40}\b(it's|they're|but)\b|\bmore than (just )?(a|an)\b",
    "setup and reveal": r"^(the )?(result|bottom line|takeaway|catch|answer|truth|here's the thing)\s*[:?]",
    "floor/ceiling metaphor": r"\b((?<!shop )(?<!factory )(?<!production )(?<!plant )(?<!trading )floor(?! (plan|space|layout|control|area|staff))|ceiling|table stakes|tip of the iceberg)\b",
    "banned word": r"\b(" + BANNED + r")\b",
    "unsupported claim of savings": r"\btime saved\b|\bhours returned\b|\bwill save\b|\bguaranteed\b",
    "ask or recommendation": r"\b(approve|we recommend|recommendation|we ask|decision needed|release the|fund the)\b",
    "time as a share of before": r"\b\d+%\s+as\s+long\b",
    "percent faster on a slide": r"\b\d+(\.\d+)?%\s+(sooner|faster|quicker)\b",
    "model jargon on a slide": r"\beffective capacity\b|\brecapture case\b|\bshare-of-time case\b",
    "dot label (Rule 46)": r"\S\s·\s\S",
    "unsaid source (Rule 46)": r"\bstated by (the group|you|the team)\b|\(yours\)",
    "outcome claimed (Rule 46)": r"\b(will|drives?|delivers?|guarantees?) (better|higher|lower|fewer|faster) (quality|time|retention|offer|repeat|legal|account|revenue)",
    "generic model phrase (Rule 48)": r"\bput to use\b|\bput through\b|\brecapture\b",
    "role named": r"\b(sellers?|account executives?|product managers?|PMs|analysts? team|sales reps?)\b",
}
NOTES_ALLOWED = {"generic model phrase (Rule 48)", "dot label (Rule 46)", "model jargon on a slide", "percent faster on a slide", "time as a share of before"}   # model terms may appear in speaker notes
WARN = {
    "short fragment": None,       # sentence of 6 words or fewer, no digit, ends with a period
    "title without a number": None,
    "more than one em dash": None,
}
# Rule 28: notes math must be followable. These patterns only apply to speaker notes.
NOTES_ONLY = {
    "unexplained multiplier": r"[x×/÷*]\s*\(?1\.\d{2,}\b|\(1\s*\+",
    "math with no plain-words step": r"^Math:",
}
TITLE_EXEMPT_EYEBROWS = {"APPENDIX", "YOUR INPUTS", "HOW THE SCENARIOS ARE BUILT"}
# Rule 54: the rows are sub-categories, A365's name for the level the export is grouped by. "Use case" is
# A365's level below; it may appear only in the chain "sub-category > use case" and in library or user text
# that names the work itself ("AI use cases assessed"). Kept out of BLOCK, which also screens library text.
LEVEL_NAME = "old level name (Rule 54)"
LEVEL_RX = re.compile(r"\buse[ -]cases?\b", re.I)
LEVEL_OK = re.compile(r"sub-categor(y|ies)\s*>\s*use[ -]cases?", re.I)
def level_hits(t, exempt=()):
    """Spans of "use case" that are neither the A365 level chain nor inside exempt text (same-length blanking keeps positions)."""
    low = LEVEL_OK.sub(lambda m: " " * len(m.group()), t.lower())
    for e in sorted({" ".join(str(x).lower().split()) for x in exempt if x}, key=len, reverse=True):
        if LEVEL_RX.search(e): low = low.replace(e, " " * len(e))
    return [(m.start(), m.end()) for m in LEVEL_RX.finditer(low)]

def _texts(patches):
    """Yield (slide, kind, text). kind is 'notes', 'title' or 'slide'."""
    for p in patches:
        s = p.get("slide")
        if p.get("op") == "set_notes":
            yield s, "notes", p["text"]; continue
        if p.get("op") not in ("add_text_box", "add_shape"): continue
        if p.get("text"):
            kind = "title" if (p.get("fontFamily") == "Georgia" and p.get("sizePt") in (24, 30)) else "slide"
            yield s, kind, p["text"]
        for para in p.get("paragraphs") or []:
            yield s, "slide", para["text"]

def lint(patches, offset=0, exempt=()):
    hits, warns = [], []
    eyebrow = {}
    for p in patches:
        if p.get("op") == "add_text_box" and p.get("letterSpacingPt") == 2 and p.get("y", 0) < 400000:
            eyebrow.setdefault(p["slide"], p["text"])
    for s, kind, t in _texts(patches):
        n = (s - offset) if s is not None else None
        for name, rx in BLOCK.items():
            if kind == "notes" and name in NOTES_ALLOWED: continue
            for m in re.finditer(rx, t, re.I | re.M):
                hits.append((n, kind, name, t[max(0, m.start()-50):m.end()+50].replace("\n", " ")))
        for a, b in level_hits(t, exempt):
            hits.append((n, kind, LEVEL_NAME, t[max(0, a-50):b+50].replace("\n", " ")))
        if kind == "notes":
            for name, rx in NOTES_ONLY.items():
                for m in re.finditer(rx, t, re.I | re.M):
                    hits.append((n, kind, name, t[max(0, m.start()-50):m.end()+50].replace("\n", " ")))
        if t.count("—") > 1: warns.append((n, kind, "more than one em dash", t[:80]))
        if kind != "notes":
            for sent in re.split(r"(?<=[.!?])\s+", t.strip()):
                w = sent.split()
                if sent.endswith(".") and 0 < len(w) <= 6 and not re.search(r"\d", sent) and not re.match(r"^[^:]{1,40}:\s", sent):
                    warns.append((n, kind, "short fragment", sent))
        if kind == "title" and not re.search(r"\d", t) and eyebrow.get(s) not in TITLE_EXEMPT_EYEBROWS and n not in (0,):
            warns.append((n, kind, "title without a number", t))
    return hits, warns

def report(hits, warns):
    for h in hits: print("BLOCK  slide %s [%s] %s: ...%s..." % h)
    for w in warns: print("warn   slide %s [%s] %s: %s" % w)
    print("lint: %d blocking, %d warnings" % (len(hits), len(warns)))

if __name__ == "__main__":
    pats = []
    for f in sys.argv[2:]: pats += json.load(open(f))
    h, w = lint(pats, int(sys.argv[1])); report(h, w); sys.exit(1 if h else 0)


# ---- number trace (Rule 32): flag numbers on slides that do not trace to this case's export, inputs or computed results
import re as _re
def variants(v):
    out=set()
    for d in (0,1,2):
        s=f"{v:,.{d}f}"; out|={s,s.replace(",",""),s.rstrip('0').rstrip('.') if '.' in s else s}
    return out
def allowed_set(values):
    A=set()
    for v in values: A|=variants(v)
    return A
PRODUCT_NAMES=_re.compile(r'\b(A365|M365|Microsoft 365)\b')
def numcheck(patches,values,structural=()):
    A=allowed_set(values)|set(structural)
    bad=[]
    for p in patches:
        if p.get('op') not in ('add_text_box','add_shape'): continue
        texts=[p.get('text') or '']+[q['text'] for q in p.get('paragraphs') or []]
        for t in texts:
            t=PRODUCT_NAMES.sub('',t)   # product names carry digits that are not figures (A365)
            for m in _re.finditer(r'\d[\d,]*\.?\d*',t):
                tok=m.group().rstrip('.,')
                if tok not in A: bad.append((p['slide'],tok,t[:70]))
    return bad
