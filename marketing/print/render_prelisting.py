"""
Pre-listing checklist: what gets checked before a rental is listed, published,
and opened for showings.

  pre-listing-checklist.pdf   Blank template. Sections 1 to 8 are the
                              walk-through, 9 and 10 are finished at the desk,
                              and the last page is the deficiency report.

    python3 marketing/print/render_prelisting.py

A property report is the same checklist filled in from a findings file. The
deficiency report moves to the front, so the reader sees what needs fixing
before the full checklist:

    python3 marketing/print/render_prelisting.py inspections/6439-spring-hill-dr.json

    {
      "address": "6439 Spring Hill Dr, Spring Hill, FL",
      "prepared_for": "Dylan",
      "inspected_by": "Alfredo Mirt",
      "date": "December 10, 2026",
      "decision": "conditional",              ready | conditional | not-ready
      "summary": "One or two sentences.",
      "items": {
        "1.3": {"status": "fix", "priority": "A", "note": "What was found.",
                "who": "Roofer", "cost": "$450", "due": "Dec 18"},
        "1.4": {"status": "ok"},
        "3.11": {"status": "na"},
        "6.2": {"status": "check", "priority": "B", "note": "Could not be tested."}
      },
      "extra": [{"area": "Other", "note": "...", "priority": "C"}],
      "omit": ["1.12", "9", "10"],            items or whole sections left off this report
      "decision_label": "..."                 replaces the wording of the conditional decision
    }

Every "fix" item lands on the deficiency report automatically, and so does every
"check" item, which is one that could not be verified on site. Findings files
name a client's property, so they live in /inspections, which is gitignored.

Item numbers are positional. Add new items at the end of a section so saved
findings files keep pointing at the right line.

Set CHROME to the browser binary when it is not the macOS default.
"""
import html
import json
import math
import os
import pathlib
import shutil
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from render_print import BROKER_LICENSE, BROKERAGE_LICENSE, EMAIL, PHONE, ROOT, URL, chrome  # noqa: E402
from render_agreement import LEGAL_NAME, OFFICE, TRADE_NAME  # noqa: E402
from render import BASE_CSS, GOLD, NAVY, SAND, SLATE  # noqa: E402

LOGO = pathlib.Path(ROOT, "public", "logo-horizontal.png").as_uri()
TITLE = "Pre-Listing Checklist"
REPORT = "Pre-Listing Deficiency Report"

# (section, where it is done, [(item, standard)])
SECTIONS = [
    ("Exterior and curb appeal", "walk", [
        ("Lawn and beds", "Mowed, edged, weeded; shrubs trimmed off the house"),
        ("Trees", "No limbs over the roof or on service lines; no dead trees"),
        ("Roof", "No missing, lifted, or damaged shingles or tiles; no sagging; age noted"),
        ("Gutters, soffit, fascia", "Attached and clear; no rot or pest entry points"),
        ("Exterior walls and paint", "No peeling, rot, or gaps; flag stair-step or widening cracks"),
        ("Driveway and walks", "No trip hazards; pressure washed"),
        ("Front entry", "Clean door, working doorbell and light, visible house numbers"),
        ("Exterior lighting", "Every fixture works"),
        ("Mailbox", "Standing and numbered; key located if it locks"),
        ("Fence and gates", "Sound; gates swing and latch"),
        ("Hose bibs and irrigation", "No leaks; timer runs every zone; no broken heads"),
        ("Debris and storage", "Nothing left in the yard, beside the house, or in the shed"),
        ("Storm protection", "Shutters or panels on site with hardware, if equipped"),
    ]),
    ("Doors, windows, locks, and keys", "walk", [
        ("Locks rekeyed", "Rekeyed since last occupant; deadbolt on every exterior door"),
        ("Exterior doors", "Close, latch, and seal; weatherstripping intact"),
        ("Sliding doors", "Roll freely and lock; screen door present"),
        ("Windows", "Open, stay up, close, and lock; no cracked or fogged glass"),
        ("Screens", "On every window that opens, no tears. Required at move-in, s. 83.51"),
        ("Garage door", "Opens and closes; auto-reverse works; remotes counted"),
        ("Interior doors", "Latch and swing clear; closet doors on track; doorstops on"),
        ("Keys counted and tagged", "Door, mailbox, garage remotes, gate; counts recorded for the lease"),
        ("Lockbox", "Installed; code recorded in the property file"),
    ]),
    ("Life safety", "walk", [
        ("Smoke alarms", "Every bedroom and hall outside them; tested; under 10 years old. s. 83.51"),
        ("Carbon monoxide alarm", "Tested, where there is gas, a fireplace, or an attached garage"),
        ("GFCI outlets", "Kitchen, baths, garage, laundry, and exterior all trip and reset"),
        ("Electrical panel", "Cover on, breakers labeled, no open slots or scorch marks"),
        ("Outlets and switches", "Cover plates on all; no exposed wiring anywhere"),
        ("Water heater safety", "Relief valve and discharge pipe on; no leak or rust"),
        ("Dryer vent", "Connected, clear of lint, and vented outside"),
        ("Steps, rails, and floors", "Handrails solid; no loose treads, soft spots, or trip edges"),
        ("Moisture and mold", "No active leaks, ceiling stains, musty odor, or visible growth"),
        ("Pests", "No live activity, droppings, or signs of termites"),
        ("Pool or spa safety", "Barrier, self-latching gate, and drain covers in place"),
    ]),
    ("Mechanical, plumbing, and electrical", "walk", [
        ("Air conditioning", "Cools to setpoint; outdoor unit clean; last service date noted"),
        ("Heat", "Runs on demand"),
        ("Filter and thermostat", "New filter in and size recorded; thermostat responds"),
        ("Condensate drain", "Line clear, pan dry, no stains under the air handler"),
        ("Hot water", "Reaches every fixture; age of the tank noted"),
        ("Faucets and supply", "Hot and cold at every fixture, good pressure, no drips"),
        ("Drains", "Every sink, tub, and shower drains fast; no gurgling"),
        ("Under every sink", "No leaks, stains, or swollen cabinet floors; shutoff valves turn"),
        ("Toilets", "Flush fully, stop running, sit solid, no leak at the base"),
        ("Main water shutoff", "Found and working; location recorded"),
        ("Well, softener, septic", "Runs; septic or sewer confirmed; last pump-out noted"),
        ("Lights and fans", "Every fixture and ceiling fan works; all bulbs in and matching"),
        ("Outlets", "Every outlet live, checked with a tester"),
        ("Utilities on", "Power and water active in the owner's name through leasing"),
    ]),
    ("Interior, every room", "walk", [
        ("Deep clean", "Floors, baseboards, cabinets inside and out, fans, vents, blinds, tracks"),
        ("Paint", "One color and sheen; patches painted; no nail holes"),
        ("Walls and ceilings", "No holes, stains, or cracks"),
        ("Flooring", "No stains, tears, lifted edges, or cracked tile; carpet cleaned"),
        ("Window coverings", "Blinds on every window, working, none broken"),
        ("Closets", "Shelves and rods secure"),
        ("Odor", "No smoke, pet, or mildew smell"),
        ("Personal property", "Home, attic, and garage fully emptied; no trash left"),
    ]),
    ("Kitchen", "walk", [
        ("Refrigerator", "Cold and clean inside; ice maker and water line work; no leak"),
        ("Range and oven", "Every burner and the oven heat; knobs on; clean inside"),
        ("Hood or microwave", "Fan and light work; filter clean"),
        ("Dishwasher", "Runs a full cycle and drains; no leak"),
        ("Disposal", "Runs clear; no leak"),
        ("Sink and faucet", "Sprayer works; caulked at the counter"),
        ("Cabinets and counters", "Doors and drawers aligned, pulls on, counters sound"),
    ]),
    ("Bathrooms", "walk", [
        ("Tub and shower", "Diverter and shower head work; no cracked tile or chips"),
        ("Caulk and grout", "Clean, continuous, and free of mildew"),
        ("Exhaust fan", "Works, or the bath has a window that opens"),
        ("Vanity and mirror", "Secure; drawers and sink stopper work"),
        ("Hardware", "Towel bars, paper holder, and shower rod all solid"),
        ("Floor at toilet and tub", "Firm, with no soft spots or staining"),
    ]),
    ("Laundry, garage, and outdoor living", "walk", [
        ("Laundry hookups", "Valves, drain, and dryer outlet work; machines tested if included"),
        ("Garage", "Empty and swept; attic access closes"),
        ("Lanai and screen enclosure", "Screens whole, door latches, slab clean"),
        ("Pool and equipment", "Water clear; pump and filter run; service scheduled"),
        ("Shed and outbuildings", "Empty, sound, and lockable"),
    ]),
    ("Owner file and compliance", "desk", [
        ("Management agreement", "Signed by every owner on title"),
        ("Owner documents", "W-9 and landlord insurance certificate on file"),
        ("Association rules", "Rentals allowed; approval process, fees, and timing known"),
        ("Year built", "Confirmed; lead-based paint disclosure ready if built before 1978"),
        ("Permits and code", "No open permits, liens, or code cases in county records"),
        ("Rent terms approved", "Rent, deposit, term, available date, pet and smoking policy"),
        ("Who pays what", "Utilities, lawn, pool, pest control, and filters decided"),
        ("What stays", "Appliance list with model numbers; warranties collected"),
        ("Repair approvals", "Owner's vendors noted; approval threshold confirmed"),
    ]),
    ("Listing and showing readiness", "desk", [
        ("Facts verified", "Beds, baths, square feet, and year match the property appraiser"),
        ("Photos", "After cleaning, daylight, lights on: front, every room, garage, lanai, yard"),
        ("Listing copy", "Accurate, complete, and reviewed for fair housing"),
        ("Brokerage name", "The licensed brokerage name appears on every ad"),
        ("Published", "Live on truenorthpm.co and RentRedi; syndication confirmed"),
        ("Application link", "Tested end to end; screening criteria posted"),
        ("Showing setup", "Showing instructions, thermostat set, lights and blinds staged"),
        ("Yard sign", "Placed where permitted"),
        ("Vacancy checks", "Weekly walk-through scheduled until move-in"),
    ]),
]

PRIORITY = {
    "A": "Safety or habitability. Fix before the listing goes live.",
    "B": "Affects showings or move-in. Fix before a tenant takes possession.",
    "C": "Cosmetic or owner's choice. Recommended, not required.",
}
DECISION = [
    ("ready", "Ready to list"),
    ("conditional", "Ready once priority A items are complete"),
    ("not-ready", "Not ready to list"),
]

CSS = f"""{BASE_CSS}
@page{{size:8.5in 11in;margin:0}}
html,body{{width:8.5in;background:#fff;-webkit-print-color-adjust:exact;print-color-adjust:exact;overflow:visible}}
body{{color:#1F2937;font-size:7.9pt;line-height:1.36}}
.sheet{{position:relative;width:8.5in;height:11in;padding:.45in .55in .5in;display:flex;flex-direction:column;
  page-break-after:always;overflow:hidden}}
.sheet:last-child{{page-break-after:auto}}
header{{display:flex;justify-content:space-between;align-items:flex-start;gap:.3in}}
.hmeta{{text-align:right;font-size:6.4pt;line-height:1.5;color:{SLATE}}}
.rule{{height:1.5pt;background:{GOLD};margin:.08in 0 .13in}}
.body{{flex:1}}
h1{{font-family:'Fraunces',Georgia,serif;font-size:15.5pt;font-weight:500;color:{NAVY};letter-spacing:-.01em}}
h2{{font-family:'Fraunces',Georgia,serif;font-size:9.5pt;font-weight:600;color:{NAVY};margin:.11in 0 .04in}}
h2 .n{{color:{GOLD};margin-right:3pt}}
p{{margin-bottom:.06in}}
.note{{font-size:7.3pt;color:{SLATE}}}
b{{font-weight:600;color:{NAVY}}}
.art{{color:{SLATE};font-size:7pt;font-family:'Plus Jakarta Sans',system-ui,sans-serif;font-weight:400}}
.fill{{display:inline-block;border-bottom:.7pt solid #9CA3AF;min-height:11pt;vertical-align:-3pt;color:#111827;
  font-size:8.2pt;white-space:nowrap;overflow:hidden}}
.cb{{position:relative;display:inline-block;width:9pt;height:9pt;border:.9pt solid #6B7280;border-radius:1.5pt;
  vertical-align:-1.5pt}}
.cb.on{{background:{NAVY};border-color:{NAVY}}}
.cb.on.fix{{background:#A57F37;border-color:#A57F37}}
.cb.on::after{{content:"";position:absolute;left:2.4pt;top:.4pt;width:2.4pt;height:5pt;border:solid #fff;
  border-width:0 1.2pt 1.2pt 0;transform:rotate(45deg)}}
table{{width:100%;border-collapse:collapse}}
.tbl td{{border:.5pt solid #D7DEE7;padding:2.5pt 3.6pt;vertical-align:top}}
.tbl .hd td{{background:{SAND};font-weight:600;color:{NAVY};font-size:7.1pt;vertical-align:bottom}}
.tbl .ref{{color:{SLATE};font-size:7pt;white-space:nowrap}}
.tbl .std{{color:{SLATE}}}
.tbl tr.isfix td{{background:#FBF7EE}}
.tbl .pri{{font-weight:700;color:{NAVY};text-align:center}}
.c{{text-align:center}}
.form td{{padding:2pt 8pt 4pt 0;vertical-align:top;font-size:7.2pt;color:{SLATE}}}
.form td div{{margin-top:1pt}}
.key{{display:flex;gap:.2in;font-size:7.2pt;color:{SLATE};border:.5pt solid #D7DEE7;border-left:2pt solid {GOLD};
  padding:4pt 7pt;margin:.05in 0 .02in}}
.key div{{flex:1}}
.opts{{display:flex;gap:.22in;margin:.03in 0 .07in}}
.opts span{{white-space:nowrap}}
.opts .cb{{margin-right:2pt}}
.opts span+span .cb,.opts .cb+.cb{{margin-left:0}}
.lines div{{border-bottom:.5pt solid #9CA3AF;height:15pt}}
footer{{display:flex;justify-content:space-between;border-top:.5pt solid #D7DEE7;padding-top:4pt;
  font-size:6.4pt;color:{SLATE}}}
.sheet.over::after{{content:"CONTENT OVERFLOWS THIS PAGE";position:absolute;top:0;left:0;right:0;background:#B91C1C;
  color:#fff;font-weight:700;text-align:center;padding:4pt}}
"""
GUARD = ("<script>document.fonts.ready.then(function(){document.querySelectorAll('.sheet').forEach(function(s){"
         "if(s.scrollHeight>s.clientHeight+1)s.classList.add('over')})})</script>")

# Row packing. Heights in points; widths in characters at the body size. Deliberately a little pessimistic.
BODY_PT = 645          # usable height of a sheet body
ITEM_CHARS, NOTE_CHARS = 77, 27
LINE, PAD = 10.8, 5.6
H2_PT, HEAD_ROW_PT = 20, 15


def esc(v):
    return html.escape(str(v or ""))


def val(data, key, width):
    return f'<span class="fill" style="width:{width}">{esc(data.get(key))}</span>'


def field(data, label, key, width="2.9in"):
    return f'<td>{label}<div>{val(data, key, width)}</div></td>'


def mark(on, kind=""):
    return f'<span class="cb{" on " + kind if on else ""}"></span>'


def head():
    return (
        f'<header><img src="{LOGO}" style="width:1.8in">'
        f'<div class="hmeta">{LEGAL_NAME}<br>d/b/a {TRADE_NAME}<br>'
        f'Brokerage License {BROKERAGE_LICENSE} · Broker License {BROKER_LICENSE}<br>'
        f'{OFFICE}<br>{PHONE} · {EMAIL} · {URL}</div></header><div class="rule"></div>'
    )


def sheet(title, n, total, body):
    foot = f'<footer><span>{title} · {TRADE_NAME}</span><span>Page {n} of {total}</span></footer>'
    return f'<section class="sheet">{head()}<div class="body">{body}</div>{foot}</section>'


def filled_in(data):
    return bool(data.get("items") or data.get("extra"))


def kept(data):
    """Sections and items for this report, numbered as in the template, minus anything under 'omit'."""
    omit = set(data.get("omit") or [])
    out = []
    for s, (name, where, items) in enumerate(SECTIONS, 1):
        rows = [(f"{s}.{i}", label, std) for i, (label, std) in enumerate(items, 1) if f"{s}.{i}" not in omit]
        if str(s) not in omit and rows:
            out.append((s, name, where, rows))
    return out


def lines(text, width):
    return max(1, math.ceil(len(text) / width))


def row_pt(label, std, note):
    return max(lines(f"{label}. {std}", ITEM_CHARS), lines(note, NOTE_CHARS) if note else 1) * LINE + PAD


def item_row(ref, label, std, result):
    status = result.get("status", "")
    note = esc(result.get("note"))
    if status in OPEN and result.get("priority"):
        note = f'<b>{esc(result["priority"])}</b> {note}'
    return (
        f'<tr class="{"isfix" if status in OPEN else ""}"><td class="ref">{ref}</td>'
        f'<td><b>{label}.</b> <span class="std">{std}</span></td>'
        f'<td class="c">{mark(status == "ok")}</td><td class="c">{mark(status == "fix", "fix")}</td>'
        f'<td class="c">{mark(status == "na")}</td><td>{note}</td></tr>'
    )


OPEN = ("fix", "check")  # statuses that carry to the deficiency report

TABLE_HEAD = (
    '<table class="tbl"><tr class="hd"><td style="width:.34in">No.</td><td>Item and standard</td>'
    '<td class="c" style="width:.34in">OK</td><td class="c" style="width:.34in">Fix</td>'
    '<td class="c" style="width:.34in">N/A</td><td style="width:1.75in">Notes</td></tr>'
)


def intro(data):
    util = set(data.get("utilities") or [])
    occ = data.get("occupancy", "")
    how = (
        "<b>How to read it.</b> <b>OK</b> meets the standard. <b>Fix</b> needs attention. <b>N/A</b> is not present "
        "at this property. A shaded line with a priority letter is on the deficiency report at the front."
        if filled_in(data) else
        "<b>How to use it.</b> Sections 1 to 8 are the walk-through, outside first, then room by room. Sections 9 "
        "and 10 are finished at the desk. Mark one box on every line. Anything marked <b>Fix</b> gets a note and a "
        "priority, then carries to the deficiency report."
    )
    return f"""
<h1>{TITLE}</h1>
<table class="form" style="margin-top:.04in">
  <tr>{field(data, "Property address", "address", "3.5in")}{field(data, "Owner", "owner", "3.2in")}</tr>
</table>
<table class="form">
  <tr>{field(data, "Inspected by", "inspected_by", "1.6in")}{field(data, "Date", "date", "1.6in")}
      {field(data, "Target list date", "target_list_date", "1.6in")}{field(data, "Year built", "year_built", "1.5in")}</tr>
</table>
<div class="opts">
  <span>Occupancy: {mark(occ == "vacant")} Vacant &nbsp; {mark(occ == "owner")} Owner &nbsp; {mark(occ == "tenant")} Tenant</span>
  <span>Utilities on: {mark("power" in util)} Power &nbsp; {mark("water" in util)} Water &nbsp; {mark("gas" in util)} Gas</span>
  <span>Beds / baths / sq ft: {val(data, "beds_baths_sqft", "1.35in")}</span>
</div>
<div class="key">
  <div>{how}</div>
  <div><b>A</b> {PRIORITY["A"]}<br><b>B</b> {PRIORITY["B"]}<br><b>C</b> {PRIORITY["C"]}</div>
</div>
"""


def checklist_pages(data):
    """Greedy-pack sections into sheets, splitting a section across pages when it will not fit."""
    results = data.get("items") or {}
    pages, cur, used, open_table = [], intro(data), 158, False

    def close():
        nonlocal cur, open_table
        if open_table:
            cur += "</table>"
            open_table = False

    def new_page():
        nonlocal cur, used
        close()
        pages.append(cur)
        cur, used = "", 0

    for s, name, where, items in kept(data):
        tag = "" if where == "walk" else ' <span class="art">· at the desk, before the listing goes live</span>'
        first = True
        for ref, label, std in items:
            r = results.get(ref, {})
            need = row_pt(label, std, r.get("note", ""))
            if first:
                # Keep a section whole when it fits on a fresh page; otherwise keep the heading with three rows.
                rows = [row_pt(a, b, results.get(k, {}).get("note", "")) for k, a, b in items]
                whole = H2_PT + HEAD_ROW_PT + sum(rows)
                lead = whole if whole <= BODY_PT else H2_PT + HEAD_ROW_PT + sum(rows[:3])
            else:
                lead = need
            if used + lead > BODY_PT:
                new_page()
            if not open_table:
                cont = "" if first else ' <span class="art">· continued</span>'
                cur += f'<h2><span class="n">{s}</span>{name}{tag if first else cont}</h2>{TABLE_HEAD}'
                used += H2_PT + HEAD_ROW_PT
                open_table = True
            cur += item_row(ref, label, std, r)
            used += need
            first = False
        close()
    if not results and used + H2_PT + 4 * 15 <= BODY_PT:
        cur += '<h2>Notes</h2><div class="lines">' + "<div></div>" * min(8, int((BODY_PT - used - H2_PT) // 15)) + "</div>"
    pages.append(cur)
    return pages


def deficiencies(data):
    """Fix and check items in checklist order within each priority, then anything listed under 'extra'."""
    rows = []
    for _, name, _, items in kept(data):
        for ref, label, _ in items:
            r = (data.get("items") or {}).get(ref, {})
            if r.get("status") in OPEN:
                rows.append({"ref": ref, "area": f"{name}: {label}", **r})
    for r in data.get("extra") or []:
        rows.append({"ref": "", "area": r.get("area", "Other"), **r})
    return sorted(rows, key=lambda r: r.get("priority") or "Z")


REPORT_HEAD = (
    '<table class="tbl"><tr class="hd"><td style="width:.34in">No.</td><td style="width:1.45in">Area and item</td>'
    '<td>What was found and what it needs</td><td class="c" style="width:.42in">Priority</td>'
    '<td style="width:.75in">Who</td><td style="width:.58in">Est. cost</td><td style="width:.58in">Done by</td></tr>'
)
BLANK_ROWS = 15


def report_row(r):
    return (
        f'<tr><td class="ref">{esc(r.get("ref"))}</td><td><b>{esc(r.get("area"))}</b></td><td>{esc(r.get("note"))}</td>'
        f'<td class="pri">{esc(r.get("priority"))}</td><td>{esc(r.get("who"))}</td><td>{esc(r.get("cost"))}</td>'
        f'<td>{esc(r.get("due"))}</td></tr>'
    )


def report_pages(data, filled):
    rows = deficiencies(data)
    shown = {ref for _, _, _, items in kept(data) for ref, _, _ in items}
    results = [r for ref, r in (data.get("items") or {}).items() if ref in shown]
    count = {k: sum(1 for r in results if r.get("status") == k) for k in ("ok", "fix", "na", "check")}
    unverified = f' · <b>{count["check"]}</b> not verified' if count["check"] else ""
    by_pri = {p: sum(1 for r in rows if r.get("priority") == p) for p in PRIORITY}
    tally = (
        f'<p class="note">Checked: <b>{count["ok"]}</b> OK · <b>{count["fix"]}</b> to fix · <b>{count["na"]}</b> not '
        f'applicable{unverified}. Open items: <b>{by_pri["A"]}</b> priority A · <b>{by_pri["B"]}</b> priority B · '
        f'<b>{by_pri["C"]}</b> priority C.</p>' if filled else ""
    )
    decision = data.get("decision", "")
    labels = {**dict(DECISION), **({"conditional": data["decision_label"]} if data.get("decision_label") else {})}
    top = f"""
<h1>{REPORT}</h1>
<table class="form" style="margin-top:.04in">
  <tr>{field(data, "Property address", "address", "3.5in")}{field(data, "Prepared for", "prepared_for", "3.2in")}</tr>
</table>
<table class="form">
  <tr>{field(data, "Inspected by", "inspected_by", "2.2in")}{field(data, "Inspection date", "date", "2.2in")}
      {field(data, "Target list date", "target_list_date", "2.2in")}</tr>
</table>
<h2>Listing decision</h2>
<div class="opts">{"".join(f"<span>{mark(decision == k)} {esc(labels[k])}</span>" for k, _ in DECISION)}</div>
{f'<p>{esc(data["summary"])}</p>' if data.get("summary") else ""}{tally}
<div class="key"><div><b>A</b> {PRIORITY["A"]}</div><div><b>B</b> {PRIORITY["B"]}</div><div><b>C</b> {PRIORITY["C"]}</div></div>
<h2>Items to address</h2>
"""
    bottom = f"""
<h2>Sign-off</h2>
<p class="note">This report records what was observed on the inspection date. It is a rent-readiness review, not a home
inspection, and it does not replace a licensed inspector, roofer, electrician, or pest professional where one is
needed. Repairs above the owner's approval threshold are not started without written approval.</p>
<table class="form">
  <tr><td>Inspected by, signature and date<div><span class="fill" style="width:3.3in"></span></div></td>
      <td>Owner approval of repairs, signature and date<div><span class="fill" style="width:3.3in"></span></div></td></tr>
</table>
"""
    if not filled:
        blank = "<tr>" + '<td style="height:22pt"></td>' * 7 + "</tr>"
        return [top + REPORT_HEAD + blank * BLANK_ROWS + "</table>" + bottom]
    if not rows:
        return [top + '<p>No deficiencies found.</p>' + bottom]

    pages, cur, used = [], top + REPORT_HEAD, 215 + (lines(data.get("summary", ""), 110) * LINE if data.get("summary") else 0)
    tail = 110
    for r in rows:
        need = max(lines(r.get("note", ""), 46), lines(r.get("area", ""), 19), lines(r.get("who", ""), 10)) * LINE + PAD
        if used + need > BODY_PT:
            pages.append(cur + "</table>")
            cur, used = f'<h2>Items to address <span class="art">· continued</span></h2>{REPORT_HEAD}', H2_PT + HEAD_ROW_PT
        cur += report_row(r)
        used += need
    cur += "</table>"
    if used + tail > BODY_PT:
        pages.append(cur)
        cur = ""
    pages.append(cur + bottom)
    return pages


def document(data):
    filled = filled_in(data)
    check = [(TITLE, p) for p in checklist_pages(data)]
    report = [(REPORT, p) for p in report_pages(data, filled)]
    pages = report + check if filled else check + report
    total = len(pages)
    body = "".join(sheet(t, n, total, p) for n, (t, p) in enumerate(pages, 1))
    return f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body>{body}{GUARD}</body></html>'


def render(data, out):
    tmp = tempfile.mkdtemp()
    page = pathlib.Path(tmp) / "page.html"
    page.write_text(document(data), encoding="utf-8")
    common = ["--headless=new", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={tmp}/profile",
              "--allow-file-access-from-files", "--virtual-time-budget=12000"]
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        common.append("--no-sandbox")  # Chrome refuses to start sandboxed as root (containers, CI)
    pdf = out.with_suffix(".pdf")
    chrome(common + ["--no-pdf-header-footer", f"--print-to-pdf={pdf}", page.as_uri()], pdf)
    png = out.with_suffix(".png")
    chrome(common + ["--force-device-scale-factor=1.6", "--window-size=816,1056", f"--screenshot={png}", page.as_uri()], png)
    shutil.rmtree(tmp, ignore_errors=True)
    print(pdf)


if __name__ == "__main__":
    if sys.argv[1:]:
        for arg in sys.argv[1:]:
            src = pathlib.Path(arg).resolve()
            render(json.loads(src.read_text(encoding="utf-8")), src.with_suffix(""))
    else:
        render({}, HERE / "pre-listing-checklist")
