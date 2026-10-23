"""
Onboarding workflows for both arms of the business.

  owner-onboarding.pdf    Internal. New landlord, signature to first disbursement.
  owner-welcome.pdf       Owner-facing. One page: what happens in your first 30 days.
  agent-onboarding.pdf    Internal. New agent, packet signed to first transaction.

Every deadline that comes from a statute or rule is cited inline, because the
ones that matter are the ones with a clock attached.

    python3 marketing/print/render_onboarding.py
"""
import pathlib
import shutil
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from render_print import BROKER_LICENSE, BROKERAGE, BROKERAGE_LICENSE, EMAIL, PHONE, ROOT, URL, chrome  # noqa: E402
from render_agreement import BROKER, LEGAL_NAME, OFFICE, TRADE_NAME, box, cb  # noqa: E402
from render import BASE_CSS, GOLD, NAVY, SAND, SLATE  # noqa: E402

LOGO = pathlib.Path(ROOT, "public", "logo-horizontal.png").as_uri()
SALES = "TrueNorth Brokerage Group"

CSS = f"""{BASE_CSS}
@page{{size:8.5in 11in;margin:0}}
html,body{{width:8.5in;background:#fff;-webkit-print-color-adjust:exact;print-color-adjust:exact;overflow:visible}}
body{{color:#1F2937;font-size:8.3pt;line-height:1.4}}
.sheet{{position:relative;width:8.5in;height:11in;padding:.5in .55in .5in;display:flex;flex-direction:column;
  page-break-after:always;overflow:hidden}}
.sheet:last-child{{page-break-after:auto}}
header{{display:flex;justify-content:space-between;align-items:flex-start;gap:.3in}}
.hmeta{{text-align:right;font-size:6.4pt;line-height:1.5;color:{SLATE}}}
.rule{{height:1.5pt;background:{GOLD};margin:.09in 0 .14in}}
.body{{flex:1}}
h1{{font-family:'Fraunces',Georgia,serif;font-size:19pt;font-weight:500;color:{NAVY};letter-spacing:-.01em}}
h2{{font-family:'Fraunces',Georgia,serif;font-size:10.5pt;font-weight:600;color:{NAVY};margin:.14in 0 .05in}}
p{{margin-bottom:.06in}}
.lede{{font-size:8.8pt;color:#334155;margin-bottom:.1in}}
.note{{font-size:7.2pt;color:{SLATE}}}
b{{font-weight:600;color:{NAVY}}}
.fill{{display:inline-block;border-bottom:.7pt solid #9CA3AF;height:10pt;vertical-align:-3pt}}
.cb{{display:inline-block;width:9pt;height:9pt;border:.9pt solid #6B7280;border-radius:1.5pt;vertical-align:-1.5pt;margin-right:1.5pt}}
table{{width:100%;border-collapse:collapse}}
.tbl td{{border:.5pt solid #D7DEE7;padding:2.6pt 4pt;vertical-align:top}}
.tbl .hd td{{background:{SAND};font-weight:600;color:{NAVY}}}
.tbl tr:nth-child(even) td{{background:#FBFCFD}}
.c{{text-align:center}}
.clock{{color:#A57F37;font-weight:600}}
.stage{{display:flex;gap:.12in;margin-bottom:.07in}}
.num{{flex:none;width:.26in;height:.26in;border-radius:50%;background:{NAVY};color:#fff;font-size:8pt;
  font-weight:700;display:flex;align-items:center;justify-content:center}}
.stage div:last-child{{flex:1}}
footer{{display:flex;justify-content:space-between;border-top:.5pt solid #D7DEE7;padding-top:4pt;
  font-size:6.4pt;color:{SLATE}}}
"""


def head():
    return (f'<header><img src="{LOGO}" style="width:1.7in">'
            f'<div class="hmeta">{LEGAL_NAME}<br>d/b/a {TRADE_NAME}<br>'
            f'Brokerage License {BROKERAGE_LICENSE} · Broker License {BROKER_LICENSE}<br>'
            f'{PHONE} · {EMAIL}</div></header><div class="rule"></div>')


def sheet(title, n, total, body, brand):
    return (f'<section class="sheet">{head()}<div class="body">{body}</div>'
            f'<footer><span>{title} · {brand}</span><span>Page {n} of {total}</span></footer></section>')


def doc(title, pages, brand=TRADE_NAME, only=None):
    total = len(pages)
    pick = [(i, pages[i - 1]) for i in (only or range(1, total + 1))]
    return ('<!doctype html><html><head><meta charset="utf-8"><style>' + CSS + "</style></head><body>"
            + "".join(sheet(title, i, total, p, brand) for i, p in pick) + "</body></html>")


def steps(rows):
    return "".join(
        f'<div class="stage"><div class="num">{i}</div><div><b>{t}</b> {d}</div></div>'
        for i, (t, d) in enumerate(rows, 1))


def table(headers, rows, widths=None):
    w = list(widths or [])
    cells = []
    for i, x in enumerate(headers):
        style = ' style="width:%s"' % w[i] if i < len(w) and w[i] else ""
        cells.append("<td%s>%s</td>" % (style, x))
    h = "".join(cells)
    body = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<table class="tbl"><tr class="hd">{h}</tr>{body}</table>'


# ══════════════════════════════════════════════ OWNER ONBOARDING (internal)
O1 = f"""
<h1>New owner onboarding</h1>
<p class="lede">Signature to first disbursement. Run this the same way every time; the deadlines in gold come from
statute and are the ones that create liability when missed.</p>

<h2>The seven stages</h2>
{steps([
    ("Agreement signed.", "Management agreement and, where it applies, the Founding Owner addendum. File both before anything else happens."),
    ("Collect the file.", "W-9, insurance certificate, keys, HOA documents, warranties, mortgage and tax detail. No marketing goes live until the W-9 and insurance are in hand."),
    ("Set up the property.", "RentRedi record, owner portal invitation, bank details for disbursement, approval threshold and reserve confirmed in writing."),
    ("Walk the property.", "Rent-ready assessment with photographs, a punch list priced for the owner, and the condition record that protects the deposit later."),
    ("Occupied or vacant, pick a track.", "Occupied: estoppel, deposit transfer, tenant notification. Vacant: pricing, media, listing live."),
    ("First rent, first statement.", "Rent to escrow, owner statement, first disbursement on schedule."),
    ("Thirty, sixty, ninety.", "Three scheduled check-ins in the first quarter. This is where owners decide whether they will stay."),
])}

<h2>Stage 2 — the document file</h2>
{table(["Document", "Why it matters", "Blocker?"], [
    ("Signed management agreement", "The authority for everything that follows.", "Yes"),
    ("Founding Owner addendum", "Only while spots remain.", "No"),
    ("IRS Form W-9", "Required before the first disbursement and for the 1099 at year end.", "<b>Yes</b>"),
    ("Certificate of insurance", f"Landlord or dwelling-fire policy naming {LEGAL_NAME} as additional insured.", "<b>Yes</b>"),
    ("Keys, openers, access codes", "Counted and recorded. The count goes on the lease later.", "Yes"),
    ("HOA documents and approval process", "Approval timelines decide your leasing calendar.", "If an HOA exists"),
    ("Lead-based paint records", "Any dwelling built before 1978, federal requirement.", "If pre-1978"),
    ("Appliance warranties and manuals", "Stops you paying for a covered repair.", "No"),
    ("Mortgage, tax, and HOA payment detail", "So a missed payment never becomes your surprise.", "No"),
    ("Prior manager's records", "Lease, ledger, deposit accounting, inspection reports.", "If switching"),
], ["2.1in", "", ".75in"])}
<p class="note">A blocker means the property does not go live and no funds move until it is in the file.</p>
"""

O2 = f"""
<h2>Stage 5a — occupied property, taking over a tenancy</h2>
<p class="lede">This is where most management transitions go wrong, and every item below has a clock or a statute
behind it.</p>
{table(["Step", "Deadline", "Authority"], [
    ("Obtain the existing lease and every addendum", "Before the start date", "—"),
    ("Tenant estoppel: rent, deposit held, term, concessions, pets", "First week", "—"),
    ("<b>Security deposit transferred into the brokerage escrow account</b>", '<span class="clock">On receipt</span>', "s. 475.25(1)(k); Rule 61J2-14"),
    ("<b>Written deposit notice to the tenant</b> — where it is held, whether it earns interest, surety bond if any", '<span class="clock">Within 30 days of receiving the deposit</span>', "s. 83.49(3), Fla. Stat."),
    ("Written notice to the tenant naming the new agent for notices and rent", "Before the first rent is due", "s. 83.50, Fla. Stat."),
    ("Tenant onboarding: portal invitation, payment setup, maintenance instructions", "First week", "—"),
    ("Condition walkthrough with photographs", "First 30 days", "—"),
    ("Confirm renters insurance, pet addenda, and any concessions in writing", "First 30 days", "—"),
], ["3.1in", "1.9in", ""])}

<h2>Stage 5b — vacant property, getting it leased</h2>
{table(["Step", "Target"], [
    ("Rent-ready punch list approved and work scheduled", "Week 1"),
    ("Pricing: comparable rentals, days on market, seasonality", "Week 1"),
    ("Media: photographs, aerial, floor plan, walkthrough", "Within 3 business days of rent-ready"),
    ("Listing live on the MLS and syndicated; sign installed", "Within 1 business day of media delivery"),
    ("Showings and applications; written criteria applied to every applicant", "Ongoing"),
    ("Application decisions", "Within 2 business days of a complete application"),
    ("Lease execution on RLHD-3x, with the lease data sheet completed first", "On approval"),
    ("Move-in: funds cleared, keys counted, condition report signed", "Before possession"),
], ["4.6in", ""])}

<h2>Stage 5c — the file, either way</h2>
<p>Every document from stage 2 scanned into the owner's folder, the lease and addenda filed, and the
condition record photographed. Brokerage records are kept five years (s. 475.5015, Fla. Stat.), so the
file you build now is the file that answers an audit later.</p>
"""

O3 = f"""
<h2>Stage 6 — money</h2>
{table(["Step", "Rule"], [
    ("Rent and deposits into the property management escrow account", "Never into an operating account"),
    ("Owner reserve funded and held", "$300 per property unless the agreement says otherwise"),
    ("Monthly owner statement", "Sent with every disbursement"),
    ("Owner disbursement", "By the 10th of each month"),
    ("Escrow reconciliation, signed and filed", "Monthly — Rule 61J2-14.012"),
    ("Year-end statement and Form 1099-MISC", "January"),
], ["4.6in", ""])}

<h2>Stage 7 — the first ninety days</h2>
{table(["When", "What you do", "What you are listening for"], [
    ("Day 30", "Check-in call. Status, not sales.", "Anything they expected that has not happened."),
    ("Day 60", "Maintenance and payment review.", "A tenant pattern worth getting ahead of."),
    ("Day 90", "Rent strategy and renewal planning.", "Whether they are thinking about more properties."),
], ["0.8in", "2.4in", ""])}

<h2>What goes wrong, and where</h2>
{table(["Failure", "Cost"], [
    ("Deposit notice not sent within 30 days", "s. 83.49 non-compliance, and a deposit you may struggle to apply at move-out"),
    ("Deposit left in an operating account", "s. 475.25(1)(k) violation — this is how brokers lose licenses"),
    ("W-9 skipped because the owner was in a hurry", "A 1099 you cannot file and a disbursement you should not have made"),
    ("Insurance certificate never followed up", "An uninsured loss on a property you are responsible for"),
    ("No condition record at takeover", "Every move-out deduction becomes arguable"),
    ("Reconciliation not run monthly", "Rule 61J2-14.012 violation, found at audit, with no way to fix it after the fact"),
], ["2.5in", ""])}

<h2>Owner file — completion record</h2>
<table class="tbl">
  <tr class="hd"><td style="width:2.6in">Owner</td><td>{box("3.0in")}</td></tr>
  <tr><td>Property</td><td>{box("3.0in")}</td></tr>
  <tr><td>Agreement date / start date</td><td>{box("3.0in")}</td></tr>
  <tr><td>Plan and monthly fee</td><td>{box("3.0in")}</td></tr>
  <tr><td>Occupied or vacant at takeover</td><td>{cb("Occupied")} &nbsp; {cb("Vacant")}</td></tr>
</table>
"""

O4 = f"""
<h2>Checklist</h2>
{table(["", "Item", "Done by", "Date"], [(cb(), x, box("1.0in"), box(".85in")) for x in [
    "Management agreement signed and filed",
    "Founding Owner addendum signed, if applicable",
    "W-9 received",
    "Insurance certificate received, TrueNorth named as additional insured",
    "Keys, openers, and codes received and counted",
    "HOA documents and lease-approval process confirmed",
    "Lead-based paint records collected (pre-1978)",
    "Owner portal invitation sent and accepted",
    "Disbursement bank details confirmed",
    "Approval threshold and reserve confirmed in writing",
    "Rent-ready walkthrough completed and photographed",
    "Punch list priced and approved by the owner",
    "<b>Occupied:</b> lease and addenda obtained",
    "<b>Occupied:</b> estoppel completed",
    "<b>Occupied:</b> deposit transferred to escrow",
    "<b>Occupied:</b> s. 83.49 deposit notice sent to tenant",
    "<b>Occupied:</b> s. 83.50 notice of new agent sent to tenant",
    "<b>Vacant:</b> pricing analysis delivered to owner",
    "<b>Vacant:</b> media shot and delivered",
    "<b>Vacant:</b> listing live and syndicated",
    "First rent collected and posted",
    "First owner statement and disbursement sent",
    "30-day check-in",
    "60-day check-in",
    "90-day review and rent-strategy conversation",
]], ["", "3.5in", "1.0in", ".85in"])}
<p class="note">Reviewed by {BROKER}, Broker-Owner: {box("1.6in")} &nbsp; Date: {box("1.1in")}</p>
"""

# ══════════════════════════════════════════════ OWNER WELCOME (owner-facing)
OW = f"""
<h1>Welcome to TrueNorth</h1>
<p class="lede">Here is exactly what happens over your first thirty days, and what we need from you to start.</p>

<h2>What we need from you this week</h2>
{table(["", "Item", "Why"], [
    (cb(), "<b>IRS Form W-9</b>", "We cannot send you money or issue your 1099 without it."),
    (cb(), "<b>Certificate of insurance</b>", f"Your landlord or dwelling-fire policy, naming {LEGAL_NAME} as an additional insured. Your agent can email it to us."),
    (cb(), "<b>Keys, openers, and access codes</b>", "We count them and record the number, which protects you at move-out."),
    (cb(), "HOA documents and appliance warranties", "Association approval timelines affect how fast we can place a tenant, and a warranty on file means you never pay for a repair it covers."),
], ["", "2.2in", ""])}

<h2>Your first thirty days</h2>
{table(["When", "What happens"], [
    ("Days 1–3", "We set up your owner portal, confirm your disbursement details, and agree in writing the repair amount we can approve without asking you."),
    ("Week 1", "We walk the property, photograph it, and send a priced punch list separating what earns its money back from what does not."),
    ("Week 1–2", "Occupied: we take over the lease, move your tenant's deposit into our escrow account, and send the notices Florida requires. Vacant: we price it, shoot it, and list it."),
    ("Week 2–4", "Showings, applications screened against written criteria applied to every applicant, and a lease on the Florida Realtors/Florida Bar form."),
    ("Day 30", "First check-in call. A status call, not a sales call."),
], ["1.0in", ""])}

<h2>What you can expect from us, every month</h2>
<p>{cb()} Rent collected online and posted to your ledger within one business day &nbsp; {cb()} A statement you can
actually read &nbsp; {cb()} Your disbursement by the 10th &nbsp; {cb()} Repairs above your threshold approved by you
first &nbsp; {cb()} An answer within one business day, every time</p>

<h2>Who to call</h2>
{table(["For", "Contact"], [
    ("Anything at all, first", f"{BROKER}, Broker-Owner · {PHONE} · {EMAIL}"),
    ("Maintenance your tenant reports", "Through the RentRedi portal, triaged the same day"),
    ("An emergency", f"Call {PHONE}. For fire or life safety, call 911 first."),
], ["1.6in", ""])}

<p class="note" style="margin-top:.2in">{BROKERAGE} · Florida licensed real estate brokerage, License
{BROKERAGE_LICENSE} · Broker {BROKER}, License {BROKER_LICENSE} · Equal Housing Opportunity. Services are governed by
your signed management agreement.</p>
"""

# ══════════════════════════════════════════════ AGENT ONBOARDING (internal)
A1 = f"""
<h1>New agent onboarding</h1>
<p class="lede">Packet signed to first transaction. The gate in gold is absolute: nothing happens before the license
transfer is active.</p>

<h2>The six stages</h2>
{steps([
    ("Packet and agreement returned.", "New Agent Packet, Independent Contractor Agreement, W-9, copy of license, E&O certificate. Incomplete packets do not start the clock."),
    ("License transfer submitted.", "You submit the change of employer through DBPR online the day the packet lands."),
    ("License active, and only then.", "Until DBPR shows TrueNorth as the employer, the agent may not list, show, write, or advertise anything."),
    ("Association, MLS, and lockbox.", "Their board record moves to the brokerage so listings publish correctly."),
    ("Tools and access.", "Email alias, SharePoint transaction folders, Form Simplicity, templates, and the agent page on the website."),
    ("First ninety days.", "Scheduled training, the broker at the first listing appointment and first offer, and a thirty-day review."),
])}

<h2>Stage 1 — what must be in hand</h2>
{table(["", "Document", "Blocker?"], [
    (cb(), "New Agent Packet, signed, including the acknowledgment page", "<b>Yes</b>"),
    (cb(), "Independent Contractor Agreement, signed, with Exhibit A", "<b>Yes</b>"),
    (cb(), "IRS Form W-9", "<b>Yes</b>"),
    (cb(), "Copy of current Florida real estate license", "<b>Yes</b>"),
    (cb(), "Errors and omissions certificate, minimum $500,000 per claim", "<b>Yes — before the first transaction</b>"),
    (cb(), "Headshot and short bio", "No"),
    (cb(), "Billing authorization completed", "Before the first monthly charge"),
], ["", "3.6in", ""])}

<h2>Stage 3 — the gate</h2>
<p><b>The agent may not perform a single act requiring a license on behalf of TrueNorth until the DBPR licensee search
shows this brokerage as their employer.</b> Working before that is a second-degree misdemeanor under
s. 475.42(1)(b), Fla. Stat., for them, and a supervision problem for you. Check the DBPR record yourself and screenshot
it into their file. Do not take their word for it.</p>

<h2>How they get paid — walk them through this on day one</h2>
<p>The agent uploads the complete file to SharePoint
<span class="clock">3 business days before closing</span>; you review it; on a complete file you sign a commission
disbursement authorization and send it to the closing agent, who pays the agent directly and pays the brokerage its
$399 transaction fee by separate check. Under s. 475.42(1)(d), Fla. Stat., a sales associate may collect
compensation only with their employer's express consent — your signed authorization <i>is</i> that consent, which is
why an incomplete file genuinely stops the payment. Where a closing agent will not disburse to a licensee, the
commission comes to the brokerage and you remit within one business day of the funds clearing, less the fee.</p>
"""

A2 = f"""
<h2>Stage 4 and 5 — records and access</h2>
{table(["", "Step", "Where", "Date"], [
    (cb(), "DBPR change of employer submitted", "myfloridalicense.com", box(".8in")),
    (cb(), "DBPR record confirmed active under TrueNorth, screenshot filed", "Agent file", box(".8in")),
    (cb(), "Realtor association record updated to the brokerage", "Their board", box(".8in")),
    (cb(), "MLS profile and firm affiliation updated", "Stellar MLS", box(".8in")),
    (cb(), "Lockbox key or app transferred", "Their board", box(".8in")),
    (cb(), "Email alias created and forwarding confirmed", "Microsoft 365", box(".8in")),
    (cb(), "SharePoint access granted, transaction folder structure walked through", "SharePoint", box(".8in")),
    (cb(), "Disbursement authorization process explained and a blank form shown", "Agent file", box(".8in")),
    (cb(), "Form Simplicity set up for forms and e-signature", "Their association", box(".8in")),
    (cb(), "Added to the website agent page", "truenorthpm.co", box(".8in")),
    (cb(), "Signage and lockbox issued, count recorded", "Office", box(".8in")),
], ["", "3.1in", "1.3in", ".8in"])}


<h2>What they must know before their first transaction</h2>
<p>{cb()} Every advertisement carries the licensed brokerage name &nbsp; {cb()} They never hold anyone's money, ever
&nbsp; {cb()} Executed documents reach SharePoint within 2 business days &nbsp; {cb()} Screening criteria and service
are identical for every client &nbsp; {cb()} Commission rates are theirs to negotiate and are never discussed with
competing firms</p>

<h2>Stage 6 — first ninety days</h2>
{table(["When", "What"], [
    ("Day 1", "Ninety minutes with the broker: contracts, file standards, escrow and advertising rules, and the three things that get licenses suspended."),
    ("Week 1", "Business plan. Where their next five deals come from, written down."),
    ("Week 2", "Pricing and CMA workshop. They price three live properties and defend the number."),
    ("Week 3", "Contract-to-close walkthrough on a real file."),
    ("First listing appointment", "Broker attends. Not to take over — to watch and debrief."),
    ("First offer written", "Broker reviews before it goes out."),
    ("Day 30", "Review: what is working, what is not, what they need."),
    ("Day 90", "Production conversation and the next quarter's plan."),
], ["1.5in", ""])}
"""

A3 = f"""
<h2>Agent record</h2>
<table class="tbl">
  <tr class="hd"><td style="width:2.4in">Agent</td><td>{box("3.2in")}</td></tr>
  <tr><td>Florida license number</td><td>{box("3.2in")}</td></tr>
  <tr><td>Packet and ICA signed</td><td>{box("3.2in")}</td></tr>
  <tr><td>DBPR transfer submitted / confirmed active</td><td>{box("1.5in")} &nbsp; {box("1.5in")}</td></tr>
  <tr><td>E&amp;O carrier, policy number, expiry</td><td>{box("3.2in")}</td></tr>
  <tr><td>Association / MLS / MLS ID</td><td>{box("3.2in")}</td></tr>
  <tr><td>Billing start month</td><td>{box("3.2in")}</td></tr>
  <tr><td>First transaction closed</td><td>{box("3.2in")}</td></tr>
</table>

<h2>Recurring obligations to diary</h2>
{table(["What", "When", "Why"], [
    ("E&amp;O certificate renewal", "Annually, before expiry", "A lapse is grounds for termination under the ICA"),
    ("License renewal and CE", "Every two years", "An expired license cancels their authority to act"),
    ("Post-licensing education", "Before first renewal", "A new licensee's license becomes void without it"),
    ("Association and MLS dues", "Annually", "Lapsed MLS access stops listings publishing"),
    ("File review and disbursement authorization", "Every transaction", "Your supervision duty, and the only lawful route to the agent's commission"),
    ("Escrow reconciliation", "Monthly", "Rule 61J2-14.012, signed by you"),
], ["2.0in", "1.3in", ""])}

<h2>When an agent leaves</h2>
{table(["", "Step"], [(cb(), x) for x in [
    "Written notice recorded, effective date confirmed",
    "DBPR transfer out processed",
    "Pending transactions listed, with closing dates and who services each through closing",
    "Listings released to the seller or retained by the brokerage, in writing",
    "Signage, lockboxes, and brokerage property returned",
    "Email alias and shared drive access revoked; website agent page updated",
    "Final commission disbursement calculated and paid; monthly fee stopped",
    "Their files retained by the brokerage for 5 years (s. 475.5015)",
]], ["", ""])}
<p class="note">Reviewed by {BROKER}, Broker-Owner: {box("1.6in")} &nbsp; Date: {box("1.1in")}</p>
"""

DOCS = {
    "owner-onboarding": ("New owner onboarding", [O1, O2, O3, O4], TRADE_NAME),
    "owner-welcome": ("Welcome to TrueNorth", [OW], TRADE_NAME),
    "agent-onboarding": ("New agent onboarding", [A1, A2, A3], SALES),
}


def render(name):
    title, pages, brand = DOCS[name]
    tmp = tempfile.mkdtemp()
    html = pathlib.Path(tmp) / f"{name}.html"
    html.write_text(doc(title, pages, brand), encoding="utf-8")
    common = ["--headless=new", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={tmp}/profile",
              "--allow-file-access-from-files", "--virtual-time-budget=12000"]
    pdf = HERE / f"{name}.pdf"
    chrome(common + ["--no-pdf-header-footer", f"--print-to-pdf={pdf}", html.as_uri()], pdf)
    png = HERE / f"{name}.png"
    chrome(common + ["--force-device-scale-factor=1.5", "--window-size=816,1056", f"--screenshot={png}", html.as_uri()], png)
    shutil.rmtree(tmp, ignore_errors=True)
    print(pdf.relative_to(ROOT))


if __name__ == "__main__":
    for n in sys.argv[1:] or DOCS:
        render(n)
