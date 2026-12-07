"""
Commission Disbursement Authorization (DA) — tells the closing agent how to
make out the buyer's broker commission check.

  disbursement-authorization-chase.pdf / .png

One page on TrueNorth Brokerage Group letterhead, US Letter. Fill in DEAL
below and re-render; any field left empty prints as a ruled blank to complete
by hand or in the e-sign tool.

    python3 marketing/print/render_da.py
"""
import pathlib
import shutil
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from render_print import BROKER_LICENSE, BROKERAGE_LICENSE, EMAIL, PHONE, ROOT, URL, chrome  # noqa: E402
from render_agreement import BROKER, LEGAL_NAME, OFFICE, box, cb  # noqa: E402
from render import BASE_CSS, GOLD, NAVY, SAND, SLATE, mark  # noqa: E402

SALES_BRAND = "TrueNorth Brokerage Group"
NAME = "disbursement-authorization-chase"

PAYEE = LEGAL_NAME  # TrueNorth Brokerage Group LLC
MEMO = f"{BROKER}, Buyer&rsquo;s Broker"

DEAL = {
    "date": "December 7, 2026",
    "closing_agent": "",   # title company / closing attorney
    "attention": "",       # closer or escrow officer
    "file_number": "",
    "property": "",
    "buyer": "",
    "seller": "",
    "closing_date": "",
    "commission": "",      # e.g. "$7,500.00"; blank defers to the settlement statement
}


def val(key, width):
    return f"<b>{DEAL[key]}</b>" if DEAL[key] else box(width)


def document():
    amount = (f"<b>{DEAL['commission']}</b>" if DEAL["commission"]
              else f"{box('1.5in')} or the buyer&rsquo;s broker commission shown on the final settlement statement")
    return f"""<!doctype html><html><head><meta charset="utf-8"><style>{BASE_CSS}
@page{{size:8.5in 11in;margin:0}}
html,body{{width:8.5in;background:#fff;-webkit-print-color-adjust:exact;print-color-adjust:exact;overflow:visible}}
body{{color:#1F2937;font-size:9.4pt;line-height:1.5}}
.sheet{{position:relative;width:8.5in;height:11in;padding:.5in .6in .55in;display:flex;flex-direction:column;overflow:hidden}}
header{{display:flex;justify-content:space-between;align-items:flex-start;gap:.3in}}
.lockup{{display:flex;align-items:center;gap:.12in}}
.wm{{font-family:'Fraunces',Georgia,serif;color:{NAVY};font-size:19pt;font-weight:500;letter-spacing:-.01em;line-height:1}}
.wm span{{display:block;font-family:'Plus Jakarta Sans',sans-serif;font-size:6.6pt;font-weight:600;
  letter-spacing:.24em;text-transform:uppercase;color:{GOLD};margin-top:5pt}}
.hmeta{{text-align:right;font-size:6.6pt;line-height:1.5;color:{SLATE}}}
.rule{{height:1.6pt;background:{GOLD};margin:.1in 0 .22in}}
.body{{flex:1}}
h1{{font-family:'Fraunces',Georgia,serif;font-size:19pt;font-weight:500;color:{NAVY};letter-spacing:-.01em;margin:.16in 0 .12in}}
h2{{font-family:'Fraunces',Georgia,serif;font-size:10.5pt;font-weight:600;color:{NAVY};margin:.2in 0 .07in}}
p{{margin-bottom:.1in}}
b{{font-weight:600;color:{NAVY}}}
.fill{{display:inline-block;border-bottom:.75pt solid #9CA3AF;height:11pt;vertical-align:-3pt}}
.cb{{display:inline-block;width:9.5pt;height:9.5pt;border:.9pt solid #6B7280;border-radius:1.5pt;vertical-align:-1.5pt}}
table{{width:100%;border-collapse:collapse}}
.form td{{padding:3pt 10pt 9pt 0;vertical-align:top;width:50%;font-size:7.6pt;color:{SLATE}}}
.form td div{{margin-top:1pt;font-size:9.4pt;color:#1F2937}}
.tbl td{{border:.5pt solid #D7DEE7;padding:6pt 8pt;vertical-align:top}}
.tbl td:first-child{{width:1.75in;background:{SAND};font-weight:600;color:{NAVY}}}
.big{{font-size:11pt;font-weight:600;color:{NAVY}}}
.opt{{margin-bottom:3pt}}
.sig{{margin-top:.3in;width:3.4in}}
.sigline{{margin-bottom:.13in}}
.sigline span{{display:block;font-size:7pt;color:{SLATE};margin-top:2pt}}
footer{{display:flex;justify-content:space-between;align-items:flex-end;border-top:.5pt solid #D7DEE7;
  padding-top:5pt;font-size:6.6pt;color:{SLATE}}}
</style></head><body><div class="sheet">
<header><div class="lockup">{mark(62, white=False)}<div class="wm">TrueNorth<span>Brokerage Group</span></div></div>
<div class="hmeta">{LEGAL_NAME}<br>
Brokerage License {BROKERAGE_LICENSE} · Broker License {BROKER_LICENSE}<br>
{OFFICE}<br>{PHONE} · {EMAIL} · {URL}</div></header>
<div class="rule"></div>
<div class="body">
  <p>{DEAL["date"]}</p>

  <table class="form">
    <tr><td>To: closing agent<div>{val("closing_agent", "3.1in")}</div></td>
        <td>Attention<div>{val("attention", "2.6in")}</div></td></tr>
    <tr><td>Property address<div>{val("property", "3.1in")}</div></td>
        <td>File / escrow number<div>{val("file_number", "2.6in")}</div></td></tr>
    <tr><td>Buyer(s)<div>{val("buyer", "3.1in")}</div></td>
        <td>Seller(s)<div>{val("seller", "2.6in")}</div></td></tr>
    <tr><td>Closing date<div>{val("closing_date", "1.8in")}</div></td><td></td></tr>
  </table>

  <h1>Commission Disbursement Authorization</h1>

  <p>{LEGAL_NAME} is the buyer&rsquo;s brokerage in the transaction referenced above. This letter authorizes and
  directs you to disburse the buyer&rsquo;s broker commission at closing by a single check made out exactly as
  follows:</p>

  <table class="tbl">
    <tr><td>Pay to the order of</td><td class="big">{PAYEE}</td></tr>
    <tr><td>Memo line</td><td class="big">{MEMO}</td></tr>
    <tr><td>Amount</td><td>{amount}</td></tr>
    <tr><td>Delivery</td><td>
      <div class="opt">{cb()} Hand to {BROKER} at closing</div>
      <div class="opt">{cb()} Mail to {LEGAL_NAME}, {OFFICE}</div>
      <div>{cb()} Other: {box("3.2in")}</div></td></tr>
  </table>

  <p style="margin-top:.14in">Please keep <b>{PAYEE}</b> as the payee. The memo line identifies the broker of record
  for the buyer&rsquo;s side and does not change the payee. Do not issue any part of this commission to an individual
  or to any other company.</p>

  <p>If you need anything further to release the check, contact me at {PHONE} or {EMAIL}.</p>

  <div class="sig">
    <div class="sigline">{box("3.4in")}<span>Signature</span></div>
    <div class="sigline"><b>{BROKER}</b><span>Licensed Real Estate Broker ({BROKER_LICENSE}) · Buyer&rsquo;s Broker<br>
    {LEGAL_NAME} · Brokerage License {BROKERAGE_LICENSE}</span></div>
    <div class="sigline">{box("1.8in")}<span>Date</span></div>
  </div>
</div>
<footer><span>Commission Disbursement Authorization · {SALES_BRAND}</span><span>Page 1 of 1</span></footer>
</div></body></html>"""


def render():
    tmp = tempfile.mkdtemp()
    html = pathlib.Path(tmp) / f"{NAME}.html"
    html.write_text(document(), encoding="utf-8")
    common = ["--headless=new", "--disable-gpu", "--hide-scrollbars", f"--user-data-dir={tmp}/profile",
              "--allow-file-access-from-files", "--virtual-time-budget=10000"]
    pdf = HERE / f"{NAME}.pdf"
    chrome(common + ["--no-pdf-header-footer", f"--print-to-pdf={pdf}", html.as_uri()], pdf)
    png = HERE / f"{NAME}.png"
    chrome(common + ["--force-device-scale-factor=1.6", "--window-size=816,1056", f"--screenshot={png}", html.as_uri()], png)
    shutil.rmtree(tmp, ignore_errors=True)
    print(pdf.relative_to(ROOT))


if __name__ == "__main__":
    render()
