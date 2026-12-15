#!/usr/bin/env python3
"""Rough local preview of a patch deck: draws every slide to PNG with metric-compatible fonts
(Liberation Sans for Arial, Gelasio for Georgia) and reports text that wraps past its box.

    python3 preview.py <out_dir> [slide numbers...]

Writes <out_dir>/preview/slide_NN.png and a contact sheet. A QA aid only; the deck engine renders the real slides."""
import glob, json, os, sys
from PIL import Image, ImageDraw, ImageFont

FD = "/usr/share/fonts/metric-compat/"
FONTS = {("Arial", False): "LiberationSans-Regular.ttf", ("Arial", True): "LiberationSans-Bold.ttf",
         ("Georgia", False): "Gelasio-Regular.ttf", ("Georgia", True): "Gelasio-Bold.ttf"}
SC = 1280 / 12192000  # px per EMU
_cache = {}
def font(fam, bold, pt):
    k = (fam if fam in ("Arial", "Georgia") else "Arial", bool(bold), pt)
    if k not in _cache: _cache[k] = ImageFont.truetype(FD + FONTS[k[:2]], max(1, round(pt * 12700 * SC)))
    return _cache[k]

def wrap(text, f, width):
    lines = []
    for para in str(text).split("\n"):
        cur = ""
        for w in para.split(" "):
            t = (cur + " " + w) if cur else w
            if f.getlength(t) <= width or not cur: cur = t
            else: lines.append(cur); cur = w
        lines.append(cur)
    return lines

def render(patches, n, out):
    slides = {i: [] for i in range(n)}
    bg = {i: "F6F4EF" for i in range(n)}
    for p in patches:
        if p.get("op") == "set_slide_background":
            for i in (p.get("slides") or range(n)): bg[i] = p["fill"]
        elif "slide" in p: slides[p["slide"]].append(p)
    issues = []
    for i in range(n):
        im = Image.new("RGB", (1280, 720), "#" + bg[i]); d = ImageDraw.Draw(im)
        for p in slides[i]:
            if p["op"] not in ("add_text_box", "add_shape"): continue
            x, y, cx, cy = p["x"] * SC, p["y"] * SC, p["cx"] * SC, p["cy"] * SC
            if p["op"] == "add_shape":
                box = [x, y, x + cx, y + cy]
                if p["preset"] == "ellipse": d.ellipse(box, fill="#" + p["fill"])
                elif p["preset"] == "homePlate": d.polygon([(x, y), (x + cx - cy / 3, y), (x + cx, y + cy / 2), (x + cx - cy / 3, y + cy), (x, y + cy)], fill="#" + p["fill"])
                else: d.rectangle(box, fill="#" + p["fill"], outline=("#" + p["line"]) if p.get("line") else None)
            paras = p.get("paragraphs") or ([{"text": p["text"]}] if p.get("text") is not None else [])
            if not paras: continue
            ins = 0.1 * 914400 * SC; tw = cx - 2 * ins; ty = y + 0.05 * 914400 * SC; total = 0; rows = []
            for q in paras:
                pt = q.get("sizePt", p.get("sizePt", 14)); b = q.get("bold", p.get("bold", False))
                f = font(p.get("fontFamily", "Arial"), b, pt)
                for ln in wrap(q["text"], f, tw):
                    rows.append((ln, f, q.get("color", p.get("color", "14213D")), pt)); total += pt * 12700 * SC * 1.2
            if p["op"] == "add_shape" and p.get("preset") in ("rect", "roundRect", "homePlate"):
                ty = y + max(0, (cy - total) / 2)
            if total > cy + 4 and p["op"] == "add_text_box":
                issues.append((i + 1, round(total / SC), p["cy"], paras[0]["text"][:60]))
            for ln, f, col, pt in rows:
                al = p.get("align", "left"); w = f.getlength(ln)
                xx = x + ins if al == "left" else (x + cx - ins - w if al == "right" else x + (cx - w) / 2)
                d.text((xx, ty), ln, font=f, fill="#" + col); ty += pt * 12700 * SC * 1.2
        im.save(os.path.join(out, f"slide_{i + 1:02d}.png"))
    return issues

if __name__ == "__main__":
    od = sys.argv[1]; P = []
    for f in sorted(glob.glob(os.path.join(od, "b*.json")), key=lambda s: int(os.path.basename(s)[1:-5])): P += json.load(open(f))
    n = 1 + sum(1 for p in P if p.get("op") == "add_slide")
    out = os.path.join(od, "preview"); os.makedirs(out, exist_ok=True)
    iss = render(P, n, out)
    ims = [Image.open(os.path.join(out, f"slide_{i + 1:02d}.png")).resize((640, 360)) for i in range(n)]
    sheet = Image.new("RGB", (1280, 360 * ((n + 1) // 2)), "white")
    for i, im in enumerate(ims): sheet.paste(im, ((i % 2) * 640, (i // 2) * 360))
    sheet.save(os.path.join(out, "sheet.png"))
    for x in iss: print("wraps past box: slide %s needs %s EMU, has %s: %r" % x)
    print(f"{n} slides drawn to {out}; {len(iss)} wrap issues")
