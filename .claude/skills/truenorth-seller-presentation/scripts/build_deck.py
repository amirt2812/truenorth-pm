#!/usr/bin/env python3
"""
Build the TrueNorth Brokerage Group seller presentation (.pptx) from a data file.

    python3 build_deck.py listing.json                 # writes <slug>-seller-presentation.pptx next to the json
    python3 build_deck.py listing.json -o out.pptx

Page size is US Letter landscape (11 x 8.5 in) because the deck is printed and
handed to the seller in a folder. Everything numeric on the pages (price per
square foot, medians, implied value range, net proceeds) is computed here from
the data file, so the json only carries facts and decisions.

The data file format is documented in references/data-schema.md.
Requires python-pptx and Pillow.
"""
import argparse
import datetime as dt
import io
import json
import pathlib
import re
import statistics
import sys
import zipfile

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt
from lxml import etree

SKILL = pathlib.Path(__file__).resolve().parents[1]
ASSETS = SKILL / "assets"
BRAND = json.loads((ASSETS / "brand.json").read_text())
C = {k: RGBColor.from_string(v) for k, v in BRAND["colors"].items()}
DISPLAY, BODY = BRAND["fonts"]["display"], BRAND["fonts"]["body"]

PAGE_W, PAGE_H = 11.0, 8.5
M = 0.65                      # page margin
CW = PAGE_W - 2 * M           # content width
TOP = 1.72                    # where content starts under the title block
FOOT_Y = PAGE_H - 0.52

ALIGN = {"l": PP_ALIGN.LEFT, "c": PP_ALIGN.CENTER, "r": PP_ALIGN.RIGHT}
ANCHOR = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE, "b": MSO_ANCHOR.BOTTOM}


# ── formatting helpers ───────────────────────────────────────────────────────
def money(v, dash="n/a"):
    if v is None:
        return dash
    return f"(${abs(v):,.0f})" if v < 0 else f"${v:,.0f}"


def money_k(v):
    return f"${v / 1000:,.0f}K"


def num(v, dash="n/a"):
    return dash if v is None else f"{v:,.0f}"


def fmt_date(s, long=False):
    """Accepts YYYY-MM-DD or YYYY-MM; anything else is printed as given."""
    if not s:
        return "n/a"
    for pat, out in (("%Y-%m-%d", "%b %-d, %Y" if long else "%b %Y"), ("%Y-%m", "%b %Y")):
        try:
            return dt.datetime.strptime(s, pat).strftime(out)
        except ValueError:
            pass
    return s


def baths(v):
    if v is None:
        return "n/a"
    return f"{v:g}"


def ppsf(price, sqft):
    return price / sqft if price and sqft else None


def median(vals):
    vals = [v for v in vals if v is not None]
    return statistics.median(vals) if vals else None


def mean(vals):
    vals = [v for v in vals if v is not None]
    return statistics.fmean(vals) if vals else None


def title_premium(price):
    """Florida promulgated owner's title insurance rate (Rule 69O-186.003, F.A.C.)."""
    tiers = ((100_000, 5.75), (1_000_000, 5.00), (5_000_000, 2.50), (10_000_000, 2.25), (float("inf"), 2.00))
    prem, floor = 0.0, 0
    for cap, rate in tiers:
        if price > floor:
            prem += (min(price, cap) - floor) / 1000 * rate
        floor = cap
    return prem


# ── drawing helpers ──────────────────────────────────────────────────────────
def In(v):
    return Inches(v)


def _no_shadow(shape):
    """Flat shapes print cleaner. Dropping the theme style reference removes the default shadow everywhere."""
    shape.shadow.inherit = False
    style = shape._element.find(qn("p:style"))
    if style is not None:
        shape._element.remove(style)


def rect(slide, x, y, w, h, fill=None, line=None, radius=None, line_w=0.75, name=None):
    kind = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
    s = slide.shapes.add_shape(kind, In(x), In(y), In(w), In(h))
    if radius:
        s.adjustments[0] = min(0.5, radius / min(w, h))
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid()
        s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(line_w)
    _no_shadow(s)
    if name:
        s.name = name
    return s


def oval(slide, x, y, d, fill=None, line=None, line_w=1.25, name=None):
    s = slide.shapes.add_shape(MSO_SHAPE.OVAL, In(x), In(y), In(d), In(d))
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid()
        s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(line_w)
    _no_shadow(s)
    if name:
        s.name = name
    return s


def diamond(slide, x, y, d, fill):
    s = slide.shapes.add_shape(MSO_SHAPE.DIAMOND, In(x), In(y), In(d), In(d))
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    s.line.fill.background()
    _no_shadow(s)
    return s


def hline(slide, x, y, w, color, weight=0.75):
    ln = slide.shapes.add_connector(1, In(x), In(y), In(x + w), In(y))
    ln.line.color.rgb = color
    ln.line.width = Pt(weight)
    return ln


def vline(slide, x, y, h, color, weight=0.75):
    ln = slide.shapes.add_connector(1, In(x), In(y), In(x), In(y + h))
    ln.line.color.rgb = color
    ln.line.width = Pt(weight)
    return ln


def _apply_run(run, o, base):
    f = run.font
    f.name = o.get("font", base["font"])
    f.size = Pt(o.get("size", base["size"]))
    f.bold = o.get("bold", base["bold"])
    f.italic = o.get("italic", base["italic"])
    f.color.rgb = o.get("color", base["color"])
    spacing = o.get("spacing", base["spacing"])
    if spacing:
        run._r.get_or_add_rPr().set("spc", str(int(spacing * 100)))


def _bullet(p, color, indent_pt):
    pPr = p._p.get_or_add_pPr()
    pPr.set("marL", str(int(Pt(indent_pt))))
    pPr.set("indent", str(-int(Pt(indent_pt))))
    for tag, attrs in (
        ("a:buClr", None),
        ("a:buSzPct", {"val": "70000"}),
        ("a:buFont", {"typeface": "Wingdings", "pitchFamily": "2", "charset": "2"}),
        ("a:buChar", {"char": "u"}),   # Wingdings "u" is a solid diamond, the brand bullet
    ):
        el = etree.SubElement(pPr, qn(tag))
        if tag == "a:buClr":
            clr = etree.SubElement(el, qn("a:srgbClr"))
            clr.set("val", str(color))
        else:
            for k, v in attrs.items():
                el.set(k, v)


def fill_text(tf, paras, *, size=11, color=None, font=BODY, bold=False, italic=False, align="l",
              line=None, after=0, spacing=0, bullet=False, bullet_color=None):
    """paras: a string, or a list whose items are strings, run-dicts, or lists of run-dicts.
    A run-dict is {"t": text, ...overrides}. A paragraph may carry "after", "align" and "bullet" on its first run."""
    base = dict(size=size, color=color or C["slate"], font=font, bold=bold, italic=italic, spacing=spacing)
    if isinstance(paras, (str, dict)):
        paras = [paras]
    tf.word_wrap = True
    first = True
    for para in paras:
        runs = para if isinstance(para, list) else [para]
        runs = [r if isinstance(r, dict) else {"t": r} for r in runs]
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        head = runs[0]
        p.alignment = ALIGN[head.get("align", align)]
        if line or head.get("line"):
            p.line_spacing = head.get("line", line)
        p.space_after = Pt(head.get("after", after))
        if head.get("bullet", bullet):
            _bullet(p, bullet_color or C["gold"], head.get("size", size) * 1.35)
        for r in runs:
            run = p.add_run()
            run.text = r["t"]
            _apply_run(run, r, base)
    return tf


def text(slide, x, y, w, h, paras, *, anchor="t", name=None, **kw):
    tb = slide.shapes.add_textbox(In(x), In(y), In(w), In(h))
    tf = tb.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = ANCHOR[anchor]
    fill_text(tf, paras, **kw)
    if name:
        tb.name = name
    return tb


def picture(slide, path, x, y, w=None, h=None, name=None):
    pic = slide.shapes.add_picture(str(path), In(x), In(y), In(w) if w else None, In(h) if h else None)
    if name:
        pic.name = name
    return pic


def picture_cover(slide, path, x, y, w, h, name=None):
    """Place a photo so it fills the frame, cropping the overflow evenly."""
    with Image.open(path) as im:
        iw, ih = im.size
    frame, img = w / h, iw / ih
    pic = slide.shapes.add_picture(str(path), In(x), In(y), In(w), In(h))
    if img > frame:
        cut = (1 - frame / img) / 2
        pic.crop_left = pic.crop_right = cut
    else:
        cut = (1 - img / frame) / 2
        pic.crop_top = pic.crop_bottom = cut
    if name:
        pic.name = name
    return pic


def est_lines(s, width_in, size):
    """Rough wrapped-line count for body text, used to size panels to their content."""
    per_line = max(8, int(width_in * 72 / (size * 0.5)))
    return sum(max(1, -(-len(par) // per_line)) for par in ([s] if isinstance(s, str) else s))


def compass(slide, cx, cy, d, opacity, clip=None):
    """Brand compass ring centred at (cx, cy) with diameter d. clip=(x, y, w, h) trims it to a panel."""
    im = Image.open(ASSETS / "compass-gold.png").convert("RGBA")
    im.putalpha(im.getchannel("A").point(lambda v: int(v * opacity)))
    x, y = cx - d / 2, cy - d / 2
    if clip:
        px, py, pw, ph = clip
        x0, y0, x1, y1 = max(x, px), max(y, py), min(x + d, px + pw), min(y + d, py + ph)
        k = im.width / d
        im = im.crop((int((x0 - x) * k), int((y0 - y) * k), int((x1 - x) * k), int((y1 - y) * k)))
        x, y, w, h = x0, y0, x1 - x0, y1 - y0
    else:
        w = h = d
    buf = io.BytesIO()
    im.save(buf, "PNG")
    buf.seek(0)
    pic = slide.shapes.add_picture(buf, In(x), In(y), In(w), In(h))
    pic.name = "Compass"
    return pic


def _cell_border(cell, **sides):
    tcPr = cell._tc.get_or_add_tcPr()
    for side in ("L", "R", "T", "B"):
        tag = qn(f"a:ln{side}")
        for old in tcPr.findall(tag):
            tcPr.remove(old)
        ln = etree.SubElement(tcPr, tag)
        spec = sides.get(side)
        if spec:
            color, width = spec
            ln.set("w", str(int(Pt(width))))
            ln.set("cap", "flat")
            ln.set("cmpd", "sng")
            sf = etree.SubElement(ln, qn("a:solidFill"))
            etree.SubElement(sf, qn("a:srgbClr")).set("val", str(color))
        else:
            ln.set("w", "0")
            etree.SubElement(ln, qn("a:noFill"))
    # schema order inside tcPr: borders first, then fill
    for fill_tag in ("a:solidFill", "a:noFill"):
        for el in tcPr.findall(qn(fill_tag)):
            tcPr.remove(el)
            tcPr.append(el)


def table(slide, x, y, w, col_w, header, rows, *, row_h=0.36, head_h=0.34, size=9, aligns=None,
          highlight=None, bold_cols=(), name="Table"):
    """A quiet table: caps header with a navy rule, hairline row rules, optional highlighted rows."""
    n_rows, n_cols = len(rows) + 1, len(header)
    scale = w / sum(col_w)
    gf = slide.shapes.add_table(n_rows, n_cols, In(x), In(y), In(w), In(head_h + row_h * len(rows)))
    gf.name = name
    tbl = gf.table
    tblPr = tbl._tbl.tblPr
    for attr in ("firstRow", "bandRow"):
        tblPr.set(attr, "0")
    style = tblPr.find(qn("a:tableStyleId"))
    if style is not None:
        style.text = "{5940675A-B579-460E-94D1-54222C63F5DA}"   # "No Style, Table Grid"; borders set per cell below
    for i, cw in enumerate(col_w):
        tbl.columns[i].width = In(cw * scale)
    aligns = aligns or ["l"] * n_cols
    highlight = highlight or {}
    for r in range(n_rows):
        tbl.rows[r].height = In(head_h if r == 0 else row_h)
        for c in range(n_cols):
            cell = tbl.cell(r, c)
            cell.margin_left = cell.margin_right = In(0.07)
            cell.margin_top = cell.margin_bottom = In(0.03)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf = cell.text_frame
            tf.word_wrap = True
            if r == 0:
                cell.fill.background()
                fill_text(tf, header[c].upper(), size=7.5, color=C["slate"], bold=True, align=aligns[c], spacing=0.8)
                _cell_border(cell, B=(C["navy"], 1.25))
            else:
                hl = highlight.get(r - 1)
                if hl:
                    cell.fill.solid()
                    cell.fill.fore_color.rgb = hl
                else:
                    cell.fill.background()
                val = rows[r - 1][c]
                strong = c in bold_cols or bool(hl)
                fill_text(tf, val, size=size, color=C["navy"] if strong else C["slate"], bold=strong, align=aligns[c])
                _cell_border(cell, B=(C["slate_200"], 0.75))
    return gf


# ── page furniture ───────────────────────────────────────────────────────────
class Deck:
    def __init__(self, data):
        self.d = data
        self.prs = Presentation()
        self.prs.slide_width, self.prs.slide_height = In(PAGE_W), In(PAGE_H)
        self.layout = self.prs.slide_layouts[5]   # Title Only: keeps a real title on every page for the outline
        self.n = 0
        subj = data["subject"]
        self.address = subj["address"]
        self.full_address = f'{subj["address"]}, {subj["city_state_zip"]}'
        self.draft = bool(data.get("draft"))

    def _slide(self, bg):
        s = self.prs.slides.add_slide(self.layout)
        s.background.fill.solid()
        s.background.fill.fore_color.rgb = bg
        self.n += 1
        return s

    def _title(self, s, x, y, w, h, paras, **kw):
        t = s.shapes.title
        t.left, t.top, t.width, t.height = In(x), In(y), In(w), In(h)
        tf = t.text_frame
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        tf.vertical_anchor = ANCHOR[kw.pop("anchor", "t")]
        fill_text(tf, paras, **kw)
        return t

    def page(self, eyebrow, title, lede=None):
        """A light content page: gold caps eyebrow, serif title, optional one-line lede, footer."""
        s = self._slide(C["white"])
        text(s, M, 0.62, CW, 0.22, eyebrow.upper(), size=8.5, color=C["gold_dark"], bold=True, spacing=2.2, name="Eyebrow")
        self._title(s, M, 0.86, CW, 0.5, title, size=27, color=C["navy"], font=DISPLAY)
        if lede:
            text(s, M, 1.36, CW, 0.26, lede, size=10.5, color=C["slate"], name="Lede")
        self.footer(s)
        return s

    def footer(self, s):
        picture(s, ASSETS / "mark-navy.png", M, FOOT_Y + 0.015, h=0.19, name="Footer mark")
        text(s, M + 0.3, FOOT_Y, 3.2, 0.22, BRAND["sales_brand"], size=7.5, color=C["navy"], bold=True, anchor="m")
        mid = ("DRAFT: verify comparables in the MLS before client use" if self.draft else self.full_address)
        text(s, 3.2, FOOT_Y, PAGE_W - 6.4, 0.22, mid, size=7.5, align="c", anchor="m",
             color=C["gold_dark"] if self.draft else C["slate_400"], bold=self.draft)
        text(s, PAGE_W - M - 1.5, FOOT_Y, 1.5, 0.22, str(self.n), size=7.5, color=C["slate_400"], align="r", anchor="m")

    def dark(self):
        s = self._slide(C["navy"])
        return s

    def source_note(self, s, note):
        if note:
            text(s, M, FOOT_Y - 0.3, CW, 0.2, note, size=7, color=C["slate_400"], italic=True, name="Source")

    # ── 1. Cover ────────────────────────────────────────────────────────────
    def cover(self):
        d, subj = self.d, self.d["subject"]
        s = self.dark()
        photo = subj.get("photo")
        if photo and pathlib.Path(photo).exists():
            picture_cover(s, photo, PAGE_W - 4.75, 0, 4.75, PAGE_H, name="Cover photo")
            copy_w = PAGE_W - 4.75 - M - 0.45
        else:
            compass(s, PAGE_W - 1.8, 2.15, 6.6, 0.38, clip=(0, 0, PAGE_W, PAGE_H))
            copy_w = 6.6
        picture(s, ASSETS / "logo-sales-white.png", M, 0.7, w=2.95, name="Logo")
        text(s, M, 3.05, copy_w, 0.25, "SELLER PRESENTATION  ·  COMPARATIVE MARKET ANALYSIS", size=9, color=C["gold_light"], bold=True, spacing=2.4)
        self._title(s, M, 3.4, copy_w, 1.1, subj["address"], size=46, color=C["white"], font=DISPLAY)
        text(s, M, 4.42, copy_w, 0.4, subj["city_state_zip"], size=17, color=C["navy_200"], font=DISPLAY)
        lines = []
        if d.get("prepared_for"):
            lines.append([{"t": "Prepared for  ", "color": C["navy_200"]}, {"t": d["prepared_for"], "color": C["white"], "bold": True}])
        lines.append([{"t": "Prepared by  ", "color": C["navy_200"]},
                      {"t": f'{BRAND["broker"]["name"]}, {BRAND["broker"]["title"]}', "color": C["white"], "bold": True}])
        lines.append({"t": d.get("prepared_date") or dt.date.today().strftime("%B %-d, %Y"), "color": C["navy_200"]})
        text(s, M, 5.35, copy_w, 1.0, lines, size=11, after=5)
        b = BRAND["broker"]
        text(s, M, PAGE_H - 0.95, copy_w, 0.25, f'{b["phone"]}   ·   {b["email"]}   ·   {b["web"]}', size=9.5, color=C["navy_200"])
        if self.draft:
            text(s, M, PAGE_H - 0.62, copy_w, 0.2, "DRAFT: verify comparables in the MLS before client use", size=7.5, color=C["gold_light"], bold=True)

    # ── 2. Subject ──────────────────────────────────────────────────────────
    def subject(self):
        subj = self.d["subject"]
        s = self.page("Your home", "Your home at a glance", subj.get("lede"))
        left_w, gap = 4.35, 0.4
        ph = 4.9
        photo = subj.get("photo")
        if photo and pathlib.Path(photo).exists():
            picture_cover(s, photo, M, TOP, left_w, ph, name="Home photo")
        else:
            rect(s, M, TOP, left_w, ph, fill=C["navy"], name="Address panel")
            compass(s, M + left_w - 0.9, TOP + 1.2, 4.2, 0.32, clip=(M, TOP, left_w, ph))
            text(s, M + 0.35, TOP + ph - 1.75, left_w - 0.7, 0.9, subj["address"], size=24, color=C["white"], font=DISPLAY, anchor="b")
            text(s, M + 0.35, TOP + ph - 0.78, left_w - 0.7, 0.3, subj["city_state_zip"], size=11, color=C["navy_200"])
            if subj.get("community"):
                text(s, M + 0.35, TOP + ph - 0.48, left_w - 0.7, 0.25, subj["community"].upper(), size=7.5, color=C["gold_light"], bold=True, spacing=1.8)
        # fact tiles, 2 columns
        rx = M + left_w + gap
        rw = CW - left_w - gap
        facts = [f for f in subj.get("facts", []) if f and f[1] not in (None, "")]
        cols, tgap = 2, 0.14
        tw = (rw - tgap * (cols - 1)) / cols
        th = 0.66
        for i, (label, value) in enumerate(facts[:8]):
            cx = rx + (i % cols) * (tw + tgap)
            cy = TOP + (i // cols) * (th + tgap)
            rect(s, cx, cy, tw, th, fill=C["sand"], radius=0.07, name=f"Fact {label}")
            text(s, cx + 0.16, cy + 0.09, tw - 0.3, 0.18, str(label).upper(), size=7, color=C["slate"], bold=True, spacing=1.2)
            text(s, cx + 0.16, cy + 0.27, tw - 0.3, 0.34, str(value), size=14.5, color=C["navy"], font=DISPLAY)
        rows_used = (min(len(facts), 8) + 1) // 2
        y = TOP + rows_used * (th + tgap) + 0.12
        hi = subj.get("highlights") or []
        if hi:
            text(s, rx, y, rw, 0.2, "WHAT BUYERS WILL NOTICE", size=7.5, color=C["gold_dark"], bold=True, spacing=1.8)
            text(s, rx, y + 0.27, rw, TOP + ph - y - 0.27, hi, size=10, color=C["slate"], bullet=True, after=4, line=1.08)
        hist = subj.get("history") or []
        if hist:
            line = "   ·   ".join(f'{h.get("event", "Sold")} {fmt_date(h.get("date"))}: {money(h.get("price"))}' for h in hist)
            text(s, M, TOP + ph + 0.2, CW, 0.22, [[{"t": "SALE HISTORY   ", "bold": True, "color": C["gold_dark"], "size": 7.5, "spacing": 1.8},
                                                    {"t": line}]], size=9.5, color=C["slate"])
        self.source_note(s, subj.get("source"))

    # ── 3. Market ───────────────────────────────────────────────────────────
    def market(self):
        m = self.d.get("market")
        if not m:
            return
        s = self.page("The market", m.get("title") or "The market you are selling into",
                      "  ·  ".join(x for x in (m.get("area"), m.get("as_of")) if x))
        stats = m.get("stats", [])[:4]
        n = max(len(stats), 1)
        gap = 0.22
        tw = (CW - gap * (n - 1)) / n
        th = 2.3
        for i, st in enumerate(stats):
            x = M + i * (tw + gap)
            dark = i == 0
            rect(s, x, TOP + 0.1, tw, th, fill=C["navy"] if dark else C["sand"], radius=0.09, name=f'Stat {st["label"]}')
            text(s, x + 0.24, TOP + 0.38, tw - 0.48, 0.2, st["label"].upper(), size=7.5, bold=True, spacing=1.5,
                 color=C["gold_light"] if dark else C["slate"])
            text(s, x + 0.24, TOP + 0.74, tw - 0.48, 0.75, st["value"], size=38, font=DISPLAY, color=C["white"] if dark else C["navy"])
            if st.get("note"):
                text(s, x + 0.24, TOP + 1.66, tw - 0.48, 0.55, st["note"], size=9, color=C["navy_200"] if dark else C["slate"], line=1.05)
        y = TOP + th + 0.62
        tk = m.get("takeaways") or []
        if tk:
            text(s, M, y, CW, 0.35, "What it means for your sale", size=18, color=C["navy"], font=DISPLAY)
            text(s, M, y + 0.58, CW * 0.84, FOOT_Y - 0.45 - (y + 0.58), tk, size=12, color=C["slate"], bullet=True, after=11, line=1.12)
        self.source_note(s, m.get("source"))

    def _takeaways(self, s, y, heading, items, fill):
        """A panel sized to its bullets. Skipped when the page has no room left for it."""
        if not items:
            return
        tw = CW - 3.3
        lines = est_lines(items, tw, 10.5)
        h = max(1.0, 0.44 + lines * 0.185 + (len(items) - 1) * 0.09)
        if y + h > FOOT_Y - 0.36:
            return
        rect(s, M, y, CW, h, fill=fill, radius=0.08, name="Takeaways")
        text(s, M + 0.3, y + 0.22, 2.5, 0.6, heading, size=14, color=C["navy"], font=DISPLAY)
        text(s, M + 3.0, y + 0.24, tw, h - 0.4, items, size=10.5, color=C["slate"], bullet=True, after=6, line=1.08)

    COMP_COLS = [1.9, 0.8, 0.98, 0.98, 0.64, 0.8, 0.58, 0.52, 2.6]
    COMP_ALIGN = ["l", "l", "r", "c", "r", "r", "c", "r", "l"]

    # ── 4. Sold comps ───────────────────────────────────────────────────────
    def sold(self):
        subj, comps = self.d["subject"], self.d.get("sold_comps", [])
        if not comps:
            return
        st = self.stats
        s = self.page("Comparable sales", "What homes like yours have sold for", self.d.get("sold_lede"))
        header = ["Address", "Sold", "Sold price", "Bed / bath", "Sq ft", "$ / sq ft", "Built", "Days", "Notes"]
        rows = [[f'{subj["address"]}  (your home)', "", "", f'{subj.get("beds", "")} / {baths(subj.get("baths"))}', num(subj.get("sqft")), "",
                 str(subj.get("year_built") or ""), "", subj.get("comp_note", "")]]
        for c in comps:
            rows.append([c["address"], fmt_date(c.get("sold_date")), money(c.get("sold_price")),
                         f'{c.get("beds", "")} / {baths(c.get("baths"))}', num(c.get("sqft")),
                         money(ppsf(c.get("sold_price"), c.get("sqft"))), str(c.get("year_built") or ""),
                         num(c.get("dom"), ""), c.get("note", "")])
        row_h = 0.38 if len(rows) <= 8 else 0.33
        table(s, M, TOP, CW, self.COMP_COLS, header, rows, aligns=self.COMP_ALIGN, row_h=row_h, highlight={0: C["sand"]},
              bold_cols=(2,), name="Sold comparables")
        y = TOP + 0.34 + row_h * len(rows) + 0.3
        tiles = [("Sold range", f'{money_k(st["sold_low"])} \u2013 {money_k(st["sold_high"])}'),
                 ("Median sold price", money(st["sold_median"])),
                 ("Median $ / sq ft", money(st["ppsf_median"]))]
        if st["dom_avg"] is not None:
            tiles.append(("Avg. days on market", num(st["dom_avg"])))
        if st["sale_to_list"] is not None:
            tiles.append(("Sold vs. list price", f'{st["sale_to_list"]:.1%}'))
        gap = 0.16
        tw = (CW - gap * (len(tiles) - 1)) / len(tiles)
        th = 0.9
        for i, (label, value) in enumerate(tiles):
            x = M + i * (tw + gap)
            rect(s, x, y, tw, th, fill=C["navy_50"], radius=0.07, name=f"Summary {label}")
            text(s, x + 0.16, y + 0.14, tw - 0.3, 0.18, label.upper(), size=7, color=C["slate"], bold=True, spacing=1.2)
            text(s, x + 0.16, y + 0.38, tw - 0.3, 0.4, value, size=16.5, color=C["navy"], font=DISPLAY)
        self._takeaways(s, y + th + 0.3, "Reading the sales", self.d.get("sold_takeaways"), C["sand"])
        self.source_note(s, self.d.get("comps_source"))

    # ── 5. Competition ──────────────────────────────────────────────────────
    def active(self):
        comps = self.d.get("active_comps", [])
        if not comps:
            return
        s = self.page("Your competition", "What buyers will compare you against", self.d.get("active_lede"))
        header = ["Address", "Status", "List price", "Bed / bath", "Sq ft", "$ / sq ft", "Built", "Days", "Notes"]
        rows = []
        for c in comps:
            rows.append([c["address"], c.get("status", "Active"), money(c.get("list_price")),
                         f'{c.get("beds", "")} / {baths(c.get("baths"))}', num(c.get("sqft")),
                         money(ppsf(c.get("list_price"), c.get("sqft"))), str(c.get("year_built") or ""),
                         num(c.get("dom"), ""), c.get("note", "")])
        row_h = 0.38 if len(rows) <= 8 else 0.33
        table(s, M, TOP, CW, self.COMP_COLS, header, rows, aligns=self.COMP_ALIGN, row_h=row_h, bold_cols=(2,), name="Active and pending")
        y = TOP + 0.34 + row_h * len(rows) + 0.35
        self._takeaways(s, y, "Reading the competition", self.d.get("active_takeaways"), C["sand"])
        self.source_note(s, self.d.get("active_source") or self.d.get("comps_source"))

    # ── 6. Pricing ──────────────────────────────────────────────────────────
    def pricing(self):
        d, p = self.d, self.d["pricing"]
        subj = d["subject"]
        s = self.page("Pricing strategy", p.get("title") or "Where your home fits, and where we would list it", p.get("lede"))
        opts = p["options"]
        rec = self.recommended
        sold = sorted(c["sold_price"] for c in d.get("sold_comps", []) if c.get("sold_price"))
        act = sorted(c["list_price"] for c in d.get("active_comps", []) if c.get("list_price"))
        pts = sold + act + [o["price"] for o in opts] + ([p["ceiling"]] if p.get("ceiling") else [])
        spread = max(pts) - min(pts)
        step = 10_000 if spread <= 90_000 else 25_000 if spread <= 250_000 else 50_000 if spread <= 500_000 else 100_000
        lo = (min(pts) - step * 0.3) // step * step
        hi = -(-(max(pts) + step * 0.3) // step) * step

        # price scale: sold and active lanes over a shared axis, with the recommended range shaded
        ax_x, ax_w = M + 1.5, CW - 1.5 - 0.3
        y0 = TOP + 0.05
        sx = lambda v: ax_x + (v - lo) / (hi - lo) * ax_w   # noqa: E731
        lane_sold, lane_act, axis_y = y0 + 0.52, y0 + 0.92, y0 + 1.24
        band_lo, band_hi = p.get("range_low", opts[0]["price"]), p.get("range_high", opts[-1]["price"])
        rect(s, sx(band_lo), y0 + 0.28, sx(band_hi) - sx(band_lo), axis_y - y0 - 0.28, fill=C["gold_100"], radius=0.05, name="Recommended range")
        text(s, M, lane_sold - 0.11, 1.4, 0.22, "SOLD", size=7.5, color=C["navy"], bold=True, spacing=1.5, anchor="m")
        text(s, M, lane_act - 0.11, 1.4, 0.22, "ACTIVE / PENDING", size=7.5, color=C["gold_dark"], bold=True, spacing=1.5, anchor="m")
        hline(s, ax_x, axis_y, ax_w, C["slate_400"], 0.75)
        t = lo
        while t <= hi + 1:
            vline(s, sx(t), axis_y, 0.06, C["slate_400"], 0.75)
            text(s, sx(t) - 0.4, axis_y + 0.09, 0.8, 0.18, money_k(t), size=7.5, color=C["slate"], align="c")
            t += step
        dot = 0.15

        def lane(values, y, **style):
            last_x, bump = None, False
            for v in values:
                x = sx(v)
                bump = (not bump) if last_x is not None and x - last_x < dot * 0.95 else False   # lift near-ties so both show
                oval(s, x - dot / 2, y - dot / 2 - (dot * 1.1 if bump else 0), dot, **style)
                last_x = x

        lane(sold, lane_sold, fill=C["navy"], name="Sold comp")
        lane(act, lane_act, fill=C["white"], line=C["gold"], line_w=1.5, name="Active comp")
        vline(s, sx(rec["price"]), y0 + 0.28, axis_y - y0 - 0.28, C["navy"], 1.5)
        lab_w = 2.6
        lx = min(max(sx(rec["price"]) - lab_w / 2, ax_x), ax_x + ax_w - lab_w)
        text(s, lx, y0, lab_w, 0.22, [[{"t": "Recommended list  ", "color": C["slate"]},
                                         {"t": money(rec["price"]), "bold": True, "color": C["navy"]}]], size=9.5, align="c")

        # option cards
        cy = axis_y + 0.5
        n = len(opts)
        gap = 0.2
        cw = (CW - gap * (n - 1)) / n
        ch = 2.5
        for i, o in enumerate(opts):
            x = M + i * (cw + gap)
            on = o is rec
            rect(s, x, cy, cw, ch, fill=C["navy"] if on else C["sand"], radius=0.09, name=f'Option {o["label"]}')
            text(s, x + 0.24, cy + 0.2, cw - 0.48, 0.2, o["label"].upper(), size=7.5, bold=True, spacing=1.5,
                 color=C["gold_light"] if on else C["gold_dark"])
            if on:
                rect(s, x + cw - 1.38, cy + 0.16, 1.14, 0.26, fill=C["gold"], radius=0.13, name="Recommended tag")
                text(s, x + cw - 1.38, cy + 0.16, 1.14, 0.26, "RECOMMENDED", size=6.5, bold=True, spacing=1.0, color=C["navy"], align="c", anchor="m")
            text(s, x + 0.24, cy + 0.46, cw - 0.48, 0.5, money(o["price"]), size=27, font=DISPLAY, color=C["white"] if on else C["navy"])
            sub = f'{money(ppsf(o["price"], subj.get("sqft")))} per sq ft' if subj.get("sqft") else ""
            text(s, x + 0.24, cy + 0.98, cw - 0.48, 0.2, sub, size=8.5, color=C["navy_200"] if on else C["slate"])
            text(s, x + 0.24, cy + 1.3, cw - 0.48, ch - 1.4, o.get("points", []), size=9.5, bullet=True, after=4, line=1.05,
                 color=C["white"] if on else C["slate"], bullet_color=C["gold_light"] if on else C["gold"])

        # rationale strip
        ry = cy + ch + 0.3
        rh = FOOT_Y - 0.22 - ry
        why = p.get("rationale") or []
        side_w = 3.05 if p.get("ceiling") else 0
        if why:
            text(s, M, ry, 1.6, 0.3, "Why this number", size=13.5, color=C["navy"], font=DISPLAY)
            text(s, M + 1.75, ry + 0.03, CW - 1.75 - side_w - (0.3 if side_w else 0), rh, why, size=9.5, bullet=True, after=3, line=1.05)
        if p.get("ceiling"):
            x = M + CW - side_w
            rect(s, x, ry - 0.05, side_w, rh, fill=C["navy_50"], radius=0.08, name="Ceiling")
            text(s, x + 0.2, ry + 0.08, side_w - 0.4, 0.2, "THE NUMBER WE WOULD NOT GO ABOVE", size=7, bold=True, spacing=1.2, color=C["slate"])
            text(s, x + 0.2, ry + 0.33, 1.35, 0.4, money(p["ceiling"]), size=18, font=DISPLAY, color=C["navy"])
            if p.get("ceiling_note"):
                text(s, x + 1.52, ry + 0.36, side_w - 1.7, rh - 0.5, p["ceiling_note"], size=8, color=C["slate"], line=1.05)

    # ── 7. Net proceeds ─────────────────────────────────────────────────────
    def net(self):
        d, p = self.d, self.d["pricing"]
        nd = d.get("net") or {}
        if nd.get("skip"):
            return
        fee = nd.get("listing_fee_pct", BRAND["listing_fee_pct"])
        closing = nd.get("closing_fees", 1250)
        extras = nd.get("other_costs") or []          # [[label, amount], ...]
        payoff = nd.get("mortgage_payoff")
        s = self.page("Your bottom line", "What you take home",
                      "An estimate at each price, before " + ("" if payoff else "your mortgage payoff and ") + "prorated taxes.")
        opts, rec = p["options"], self.recommended
        prices = [o["price"] for o in opts]
        costs = [
            (f"Listing fee ({fee:g}%)", [-pr * fee / 100 for pr in prices]),
            ("Documentary stamps on the deed ($0.70 per $100)", [-pr * 0.007 for pr in prices]),
        ]
        if nd.get("seller_pays_title", True):   # customary for the seller in Hernando County; the contract decides
            costs.append(("Owner's title insurance (Florida promulgated rate)", [-title_premium(pr) for pr in prices]))
        costs.append(("Settlement, title search and recording (estimate)", [-closing for _ in prices]))
        for label, amt in extras:
            costs.append((label, [-amt for _ in prices]))
        nets = [pr + sum(c[1][i] for c in costs) for i, pr in enumerate(prices)]
        rows = [["Sale price"] + [money(v) for v in prices]]
        rows += [[label] + [money(v) for v in vals] for label, vals in costs]
        rows.append(["Estimated net before payoff"] + [money(v) for v in nets])
        if payoff:
            rows.append(["Mortgage payoff (your figure)"] + [money(-payoff) for _ in prices])
            rows.append(["Estimated cash to you"] + [money(v - payoff) for v in nets])
        header = [""] + [o["label"] for o in opts]
        rec_col = 1 + opts.index(rec)
        # what the table leaves out; measured first so the table can give up row height to fit the page
        one_pct = rec["price"] * 0.01
        notes = nd.get("not_included") or [n for n in (
            None if payoff else "Your mortgage payoff",
            "Property taxes and any HOA or CDD dues prorated to the closing date",
            f"Buyer-agent compensation or concessions you choose to offer. Each 1% is {money(one_pct)} at the recommended price",
            "Repairs or credits agreed after inspection",
        ) if n]
        half = -(-len(notes) // 2)
        col_w = (CW - 0.6 - 0.4) / 2
        lines = max(est_lines(notes[:half], col_w, 9.5), est_lines(notes[half:], col_w, 9.5) if notes[half:] else 0)
        h = 0.62 + lines * 0.17 + (half - 1) * 0.1 + 0.22
        head_h, fine_h = 0.4, 0.36
        room = FOOT_Y - 0.2 - fine_h - 0.2 - h - 0.3 - head_h - TOP
        row_h = max(0.3, min(0.44, room / len(rows)))
        table(s, M, TOP, CW, [4.4] + [1.8] * len(opts), header, rows, aligns=["l"] + ["r"] * len(opts), row_h=row_h, head_h=head_h,
              size=10.5 if row_h >= 0.38 else 9.5, highlight={len(rows) - 1: C["sand"]}, bold_cols=(rec_col,), name="Net proceeds")
        y = TOP + head_h + row_h * len(rows) + 0.3
        rect(s, M, y, CW, h, fill=C["navy"], radius=0.09, name="Not included")
        text(s, M + 0.3, y + 0.22, CW - 0.6, 0.2, "NOT IN THESE FIGURES", size=7.5, bold=True, spacing=1.5, color=C["gold_light"])
        for k, chunk in enumerate((notes[:half], notes[half:])):
            if chunk:
                text(s, M + 0.3 + k * (col_w + 0.4), y + 0.54, col_w, h - 0.66, chunk, size=9.5, color=C["white"], bullet=True,
                     bullet_color=C["gold_light"], after=6, line=1.08)
        text(s, M, y + h + 0.2, CW, fine_h, BRAND["disclosures"]["net"] + " " + BRAND["disclosures"]["commission"],
             size=8, color=C["slate_400"], italic=True, line=1.1)

    # ── 8. Why TrueNorth ────────────────────────────────────────────────────
    def why(self):
        w = BRAND["why_truenorth"]
        s = self.page("Why TrueNorth", w["title"], w["lede"])
        lw = 3.3
        ph = FOOT_Y - 0.35 - TOP
        rect(s, M, TOP, lw, ph, fill=C["navy"], radius=0.1, name="Fee card")
        compass(s, M + lw - 0.5, TOP + 0.9, 3.2, 0.26, clip=(M, TOP, lw, ph))
        text(s, M + 0.3, TOP + 0.38, lw - 0.6, 1.0, w["fee_headline"], size=58, font=DISPLAY, color=C["gold_light"])
        text(s, M + 0.3, TOP + 1.42, lw - 0.6, 0.3, w["fee_caption"], size=12.5, color=C["white"], bold=True)
        text(s, M + 0.3, TOP + 2.0, lw - 0.6, ph - 2.2, w["fee_points"], size=9.5, color=C["white"], bullet=True,
             bullet_color=C["gold_light"], after=8, line=1.1)
        gx = M + lw + 0.4
        gw = CW - lw - 0.4
        text(s, gx, TOP, gw, 0.2, "INCLUDED ON EVERY LISTING", size=7.5, bold=True, spacing=1.8, color=C["gold_dark"])
        cols, rows_n = 3, 3
        cg = 0.18
        cw = (gw - cg * (cols - 1)) / cols
        top = TOP + 0.34
        chh = (ph - 0.34 - cg * (rows_n - 1)) / rows_n
        for i, (title, body) in enumerate(w["included"][: cols * rows_n]):
            x = gx + (i % cols) * (cw + cg)
            y = top + (i // cols) * (chh + cg)
            rect(s, x, y, cw, chh, fill=C["sand"], radius=0.08, name=f"Included {title}")
            diamond(s, x + 0.18, y + 0.22, 0.13, C["gold"])
            text(s, x + 0.18, y + 0.47, cw - 0.34, 0.42, title, size=10.5, color=C["navy"], bold=True, line=1.0)
            text(s, x + 0.18, y + 0.9, cw - 0.34, chh - 0.98, body, size=8.5, color=C["slate"], line=1.08)

    # ── 9. Process ──────────────────────────────────────────────────────────
    def process(self):
        steps = BRAND["process"]
        s = self.page("The plan", "What selling with us looks like", "Six steps, and you hear from us every week along the way.")
        cols = 3
        gap = 0.3
        cw = (CW - gap * (cols - 1)) / cols
        chh = (FOOT_Y - 0.4 - (TOP + 0.1) - gap) / 2
        for i, (title, body) in enumerate(steps[:6]):
            x = M + (i % cols) * (cw + gap)
            y = TOP + 0.1 + (i // cols) * (chh + gap)
            rect(s, x, y, cw, chh, fill=C["sand"], radius=0.09, name=f"Step {i + 1}")
            oval(s, x + 0.28, y + 0.3, 0.52, fill=C["navy"], name="Step number")
            text(s, x + 0.28, y + 0.3, 0.52, 0.52, str(i + 1), size=17, font=DISPLAY, color=C["gold_light"], align="c", anchor="m")
            text(s, x + 0.28, y + 1.08, cw - 0.56, 0.32, title, size=15, font=DISPLAY, color=C["navy"])
            text(s, x + 0.28, y + 1.5, cw - 0.56, chh - 1.6, body, size=10, color=C["slate"], line=1.12)

    # ── 10. Close ───────────────────────────────────────────────────────────
    def close(self):
        s = self.dark()
        b = BRAND["broker"]
        compass(s, PAGE_W - 1.7, 1.4, 5.8, 0.32, clip=(0, 0, PAGE_W, PAGE_H))
        text(s, M, 0.75, 6, 0.22, "NEXT STEPS", size=9, color=C["gold_light"], bold=True, spacing=2.4)
        self._title(s, M, 1.05, 7.0, 1.0, "Ready when you are", size=38, color=C["white"], font=DISPLAY)
        y = 2.35
        for i, (title, body) in enumerate(BRAND["next_steps"]):
            oval(s, M, y + 0.02, 0.44, line=C["gold_light"], line_w=1.25, name="Step ring")
            text(s, M, y + 0.02, 0.44, 0.44, str(i + 1), size=14, font=DISPLAY, color=C["gold_light"], align="c", anchor="m")
            text(s, M + 0.65, y, 4.9, 0.28, title, size=14, font=DISPLAY, color=C["white"])
            text(s, M + 0.65, y + 0.33, 4.9, 0.45, body, size=9.5, color=C["navy_200"], line=1.1)
            y += 1.0
        # contact card
        cw_, ch = 3.75, 2.75
        cx, cy = PAGE_W - M - cw_, 2.95
        rect(s, cx, cy, cw_, ch, fill=C["navy_600"], radius=0.1, name="Contact card")
        tx = cx + 0.3
        head = ASSETS / "broker.jpg"
        if head.exists():
            pic = picture_cover(s, head, cx + 0.3, cy + 0.3, 0.95, 0.95, name="Broker photo")
            pic.auto_shape_type = MSO_SHAPE.OVAL
            pic.line.color.rgb = C["gold_light"]
            pic.line.width = Pt(1.25)
            tx = cx + 1.45
        text(s, tx, cy + 0.36, cx + cw_ - tx - 0.2, 0.2, "YOUR BROKER", size=7.5, bold=True, spacing=1.8, color=C["gold_light"])
        text(s, tx, cy + 0.6, cx + cw_ - tx - 0.2, 0.4, b["name"], size=20, font=DISPLAY, color=C["white"])
        text(s, cx + 0.3, cy + 1.45, cw_ - 0.6, 0.22, f'{b["title"]}, {BRAND["sales_brand"]}', size=9, color=C["navy_200"])
        text(s, cx + 0.3, cy + 1.78, cw_ - 0.6, 0.8, [{"t": b["phone"], "bold": True, "color": C["white"]}, b["email"], b["web"]],
             size=10.5, color=C["navy_200"], after=2)
        # disclosures
        picture(s, ASSETS / "logo-sales-white.png", M, PAGE_H - 2.1, w=2.3, name="Logo")
        dz = BRAND["disclosures"]
        src = self.d.get("data_statement") or ""
        fine = " ".join(x for x in (dz["license"], dz["cma"], src, dz["commission"], dz["eho"]) if x)
        text(s, M, PAGE_H - 1.25, CW, 0.75, fine, size=7.5, color=C["navy_200"], line=1.12)

    @property
    def recommended(self):
        opts = self.d["pricing"]["options"]
        return next((o for o in opts if o.get("recommended")), opts[len(opts) // 2])

    # ── stats shared by pages ───────────────────────────────────────────────
    @property
    def stats(self):
        comps = self.d.get("sold_comps", [])
        prices = [c.get("sold_price") for c in comps if c.get("sold_price")]
        pps = [ppsf(c.get("sold_price"), c.get("sqft")) for c in comps]
        ratios = [c["sold_price"] / c["list_price"] for c in comps if c.get("sold_price") and c.get("list_price")]
        doms = [c["dom"] for c in comps if c.get("dom") is not None]
        need = max(2, -(-len(comps) * 2 // 3))
        return dict(
            sold_low=min(prices) if prices else None, sold_high=max(prices) if prices else None,
            sold_median=median(prices), ppsf_median=median(pps),
            ppsf_low=min([v for v in pps if v] or [None]), ppsf_high=max([v for v in pps if v] or [None]),
            # averages only when most comps carry the figure, so two data points never pose as a market stat
            dom_avg=mean(doms) if len(doms) >= need else None,
            sale_to_list=mean(ratios) if len(ratios) >= need else None,
        )

    def build(self, out):
        self.cover()
        self.subject()
        self.market()
        self.sold()
        self.active()
        self.pricing()
        self.net()
        self.why()
        self.process()
        self.close()
        cp = self.prs.core_properties
        cp.title = f"Seller presentation: {self.full_address}"
        cp.author = cp.last_modified_by = BRAND["broker"]["name"]
        cp.subject = "Comparative market analysis and pricing strategy"
        cp.keywords = ""
        self.prs.save(out)
        patch_theme(out)
        return self.n


def patch_theme(path):
    """Write the brand fonts and palette into the deck theme so PowerPoint's pickers show them."""
    col = BRAND["colors"]
    scheme = {"dk2": col["navy"], "lt2": col["sand"], "accent1": col["navy"], "accent2": col["gold"], "accent3": col["slate"],
              "accent4": col["navy_200"], "accent5": col["gold_light"], "accent6": col["navy_600"], "hlink": col["gold_dark"]}
    src = zipfile.ZipFile(path)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as dst:
        for item in src.infolist():
            data = src.read(item.filename)
            if re.fullmatch(r"ppt/theme/theme\d+\.xml", item.filename):
                x = data.decode("utf-8")
                for tag, val in scheme.items():
                    x = re.sub(rf"(<a:{tag}>\s*<a:srgbClr val=\")[0-9A-Fa-f]{{6}}", rf"\g<1>{val}", x)
                x = re.sub(r"(<a:majorFont>\s*<a:latin typeface=\")[^\"]*", rf"\g<1>{DISPLAY}", x)
                x = re.sub(r"(<a:minorFont>\s*<a:latin typeface=\")[^\"]*", rf"\g<1>{BODY}", x)
                x = re.sub(r'(<a:theme [^>]*name=")[^"]*', r"\g<1>TrueNorth", x)
                data = x.encode("utf-8")
            if item.filename == "docProps/app.xml":
                x = data.decode("utf-8")
                if "<Company>" in x:
                    x = re.sub(r"<Company>[^<]*</Company>", f'<Company>{BRAND["sales_brand"]}</Company>', x)
                else:
                    x = x.replace("</Properties>", f'<Company>{BRAND["sales_brand"]}</Company></Properties>')
                data = x.encode("utf-8")
            dst.writestr(item, data)
    src.close()
    pathlib.Path(path).write_bytes(buf.getvalue())


def check(d):
    """Stop on missing essentials; warn on the gaps a seller would notice."""
    errs, warns = [], []
    subj = d.get("subject") or {}
    for k in ("address", "city_state_zip"):
        if not subj.get(k):
            errs.append(f"subject.{k} is required")
    if not subj.get("sqft"):
        warns.append("subject.sqft missing: price per square foot will not be shown")
    sold = d.get("sold_comps") or []
    if len(sold) < 3:
        warns.append(f"only {len(sold)} sold comps: a CMA normally rests on at least 3")
    for c in sold:
        for k in ("address", "sold_price", "sold_date", "sqft"):
            if not c.get(k):
                warns.append(f'sold comp {c.get("address", "?")}: {k} missing')
        if not c.get("source"):
            warns.append(f'sold comp {c.get("address", "?")}: no source recorded')
    p = d.get("pricing") or {}
    if not p.get("options"):
        errs.append("pricing.options is required (usually three price points)")
    elif sum(1 for o in p["options"] if o.get("recommended")) != 1:
        warns.append("mark exactly one pricing option as recommended")
    return errs, warns


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("data", help="listing data json")
    ap.add_argument("-o", "--out", help="output .pptx path")
    a = ap.parse_args()
    src = pathlib.Path(a.data).resolve()
    d = json.loads(src.read_text())
    photo = (d.get("subject") or {}).get("photo")
    if photo and not pathlib.Path(photo).is_absolute():
        d["subject"]["photo"] = str(src.parent / photo)
    errs, warns = check(d)
    for w in warns:
        print("warning:", w, file=sys.stderr)
    if errs:
        sys.exit("error: " + "; ".join(errs))
    slug = re.sub(r"[^a-z0-9]+", "-", d["subject"]["address"].lower()).strip("-")
    out = pathlib.Path(a.out) if a.out else src.parent / f"{slug}-seller-presentation.pptx"
    n = Deck(d).build(out)
    print(f"wrote {out} ({n} pages{', DRAFT' if d.get('draft') else ''})")


if __name__ == "__main__":
    main()
