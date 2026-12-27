"""Read-only chart coverage analysis. Never approves a head or opens a workspace."""
from collections import Counter
from dataclasses import dataclass
from html import escape
from pathlib import Path
import re
import secrets

from .chart_input import _excel, local_bytes, read_chart
from .storage import safe_path, WorkspaceError
from .taxonomy import key, suggest


@dataclass(frozen=True)
class Row:
    line: int
    code: str
    name: str
    current: str
    suggested: str
    family: str
    route: str
    signal: str
    evidence: str
    flags: tuple

    @property
    def direct(self):
        # No chart ID mapping exists in the standalone classifier.
        return False


# Generic review vocabulary. A route describes the evidence needed, not a posting rule.
ROUTES = {
    "Text":"Collect independently labelled debit descriptions, merchant variants and misleading examples.",
    "Context":"Pair a bank movement with its purpose, direction and supporting facts.",
    "Bank":"Confirm the company's own bank or cash link and check transfer pairs.",
    "Journal":"Use a reviewed opening, calculation or adjustment outside the description model.",
    "Hold":"Resolve the chart definition or restriction before using this head.",
}

INDEX = {}


def group(route, family, names, candidate=None, signal="", evidence=None):
    for term in names.split("|"):
        if term in INDEX:
            raise ValueError("Duplicate audit rule")
        INDEX[term] = (route, family, candidate, signal, evidence or ROUTES[route])


group("Text","Rent","rent|rent expense")
group("Text","Hosting","web hosting", "EXPENSE")
group("Text","Telecom","mobile phone|internet and telephone|telephone and internet|telephone",
      signal="utilities", evidence="Collect phone versus broadband purchases. The broad label cannot select between them.")
group("Text","Utilities","utilities|electricity|light and heat",signal="utilities")
group("Text","Travel","travel|business travel costs",signal="public_transport",
      evidence="Collect rail, bus and coach descriptions. Separate accommodation and other travel.")
group("Text","Motor costs","motor expenses|motor running expenses|fuel costs",signal="fuel",
      evidence="Collect fuel versus repairs, private use and mixed receipts. Fuel covers only part of this family.")
group("Text","Office supplies","stationery|office supplies|printing|printing and stationery")
group("Text","Advertising","advertising|advertising and promotion|advertising and marketing")
group("Text","Postage","postage")
group("Text","Training","staff training|training costs")
group("Text","Books and publications","books and journals","EXPENSE")
group("Text","Subscriptions","subscriptions|software subscriptions")
group("Text","Insurance","insurance|business insurance")
group("Text","Professional services","legal and professional fees|consultancy fees|accountancy fees|legal fees|audit fees")
group("Text","Equipment rental","equipment hire")
group("Text","Bank fees","bank charges|bank fees|bank finance charges","EXPENSE",
      evidence="Distinguish bank fees from loan principal, interest and combined payments.")
group("Text","Interest received","interest received|interest income",
      evidence="Collect interest credits, reversals and loan proceeds separately.")

group("Context","Trading receipts","sales|sales income|service income",
      evidence="Confirm customer and sale purpose. Exclude loan, refund, capital and previously booked receipts.")
group("Context","Grants","grant income","INCOME",evidence="Confirm award, restrictions and recognition period.")
group("Context","Direct costs","cost of sales|commission paid|subcontractor costs",
      evidence="Confirm supplier, job and purpose. Check whether this is a summary heading.")
group("Context","Materials","materials",evidence="Confirm consumption versus stock or capital purchase.")
group("Context","Mileage and vehicles","mileage|fuel scale charges",
      evidence="Check mileage claim, private use and supporting calculation. A fuel label alone is insufficient.")
group("Context","General running costs","office costs|other computer costs|sundries|use of home|formation costs",
      evidence="Obtain purpose and any business-use split. Never use as a default.")
group("Context","Capital versus expense","computer hardware|computer software|office equipment|computer equipment",
      evidence="Confirm purchase versus subscription and asset policy. Merchant alone is insufficient.")
group("Context","Hospitality","business entertaining|accommodation and meals|staff entertaining","EXPENSE",
      evidence="Confirm attendees, travel purpose and any private portion.")
group("Context","Leases","leasing payments",evidence="Require agreement and any principal or interest split.")
group("Context","Donations","charitable donations")
group("Context","Finance","interest payable|bank loan|bank loans|loan payable",
      evidence="Check agreement, borrower, outstanding balance, principal and interest split.")
group("Context","Payroll","salaries|employer nics|net salary expense|paye ni expense|directors salaries|directors employer nics|childcare vouchers",
      evidence="Match payroll register, gross versus net, payee and payroll control accounts.")
group("Context","Pensions","pension personal stakeholder|pension annuity|staff pensions|directors staff pensions|pension creditor",
      evidence="Check pension schedule, employer and employee amounts, and payable versus expense.")
group("Context","Tax settlement","vat|paye ni|corporation tax|refund of other tax received|paye ni online filing incentive claimed",
      evidence="Require tax type, period, payment or refund purpose and control balance. No tax determination.")
group("Context","Tax penalties","vat penalty|corporation tax penalty|paye ni penalty","EXPENSE",
      evidence="Require notice and tax type. Do not infer tax deductibility.")
group("Context","Payroll control","other payroll deductions",evidence="Check the payroll register and unsettled liabilities.")
group("Context","Receivables","trade debtors|other debtors|accounts receivable",
      evidence="Match an existing outstanding balance before treating a receipt as settlement.")
group("Context","Payables","trade creditors|other creditors|accounts payable",
      evidence="Match an existing liability before treating a payment as settlement.")
group("Context","Transfers","bank transfers in progress|bank transfer|unpresented items",
      evidence="Require reconciliation or opposite bank leg. Hold uncertain matches.")
group("Context","Equity","share premium|share capital|opening equity",
      evidence="Obtain ownership and issue records or approved opening details.")
group("Context","Owner or director financing","director loan account|directors loan account|capital account|unpaid shares",
      evidence="Confirm relationship, legal form, purpose and balance. A name alone is insufficient.")
group("Context","Owner or director activity","salary and bonuses|benefit in kind|expense account|dividend",
      evidence="Confirm payroll, reimbursement, benefit or distribution with supporting records.")
group("Journal","Tax calculation","flat rate scheme surplus|vat reclaimed|vat charged|deferred vat|vat mini one stop shop|deferred corporation tax|corporation tax expense|deferred corporation tax expense",
      evidence="Requires a tax schedule and professional review. No VAT or filing functionality.")
group("Journal","FX adjustment","realized currency exchange gain loss|unrealized currency exchange gain loss",
      evidence="Outside the single-currency MVP. Require a reviewed exchange calculation.")
group("Journal","Non-cash adjustment","stock adjustment|bad debts written off|prepayments|accruals|provisions for liabilities|credit note reconciliations",
      evidence="Require an approved adjustment schedule. No automatic accrual or stock calculation.")
group("Journal","Investment revaluation","investments revaluations")
group("Journal","Profit or loss on disposal","loss gain on disposal of capital asset")
group("Hold","Custom payment","smart user payment",evidence="Confirm the payment workflow, counterparty role and account definition.")
group("Hold","Restricted control","error|contra account|suspense account|profit and loss",
      evidence="Confirm purpose and posting restrictions. Never use as a fallback.")


def classify(name, current):
    term = key(name)
    if current == "HEADING":
        return "Hold","Heading","UNKNOWN","","Do not treat a heading as a transaction target."
    if current == "BANK":
        return "Bank","Bank or cash","ASSET","",ROUTES["Bank"]
    maturity = re.fullmatch(r"(non[- ]bill hp )?liabilities\s*([<>])\s*1 year", name.casefold())
    if maturity:
        prefix = "HP " if maturity[1] else ""
        return ("Hold", prefix+"Liabilities "+maturity[2]+" 1 year","LIABILITY","",
                "Keep the comparison sign. Confirm maturity, agreement and whether this is a heading.")
    if term.endswith(" brought forward"):
        return "Journal","Opening balances",None,"","Require prior balances and an approved opening journal."
    if re.fullmatch(r"(?:(?:computer equipment|fixtures and fittings|motor vehicles|other capital asset) )?depreciation(?: charge| in year| on disposal of .+)?",term):
        return "Journal","Depreciation",None,"","Confirm expense versus accumulated depreciation and asset schedule."
    if re.fullmatch(r"(computer equipment|fixtures and fittings|motor vehicles?|other capital asset|investments) (purchase|disposal|additions|disposals)",term):
        return "Context","Asset movements",None,"","Check register, asset type, disposal proceeds and carrying amount."
    return INDEX.get(term,("Hold","Unmapped",None,"","Confirm purpose, type and allowed use. Keep manual."))


def audit(data):
    rows = read_chart(data)
    numbers = ([n for n,_ in _excel(data)][1:] if data.startswith(b"PK")
               else list(range(2,len(rows)+2)))
    result = []
    for n,h in zip(numbers,suggest(rows,[]),strict=True):
        base, sep, _ = h.name.partition(":")
        display = base.strip()+" [private]" if sep else h.name
        if sep and h.choice == "BANK":
            display = base.strip()+(" [cash]" if "cash" in key(h.name).split() else " [bank]")
        route,family,kind,signal,evidence = classify(base.strip(),h.choice)
        if "DUPLICATE_NAME" in h.flags:
            route,signal = "Hold",""
            evidence = "Resolve name collision. "+evidence
        result.append(Row(n,h.code,display,h.choice,kind or h.kind,family,route,signal,evidence,h.flags))
    return result


def render(rows):
    counts = Counter(r.route for r in rows)
    types = Counter(r.suggested for r in rows)
    totals = [
        ("Account heads",len(rows)), ("Current type holds",sum(r.current=="HOLD" for r in rows)),
        ("Proposed type unknown",types["UNKNOWN"]), ("Partial ML clues",sum(bool(r.signal) for r in rows)),
        ("Direct ML mappings",sum(r.direct for r in rows))]
    cards = "".join(f"<div><strong>{n}</strong>{label}</div>" for label,n in totals)
    routes = "".join(f'<option value="{k}">{k} ({counts[k]})</option>' for k in ROUTES)
    legend = "".join(f"<li><b>{k}</b> · {v}</li>" for k,v in ROUTES.items())
    type_summary = " · ".join(f"{k} {v}" for k,v in sorted(types.items()))
    type_summary += f" · {len(set(r.family for r in rows))} review families"
    table = []
    for r in rows:
        flags = " · ".join(r.flags)
        table.append(f'<tr data-route="{r.route}" data-ml="{int(bool(r.signal))}" '
                     f'data-unknown="{int(r.suggested=="UNKNOWN")}" data-dup="{int("DUPLICATE_NAME" in r.flags)}">'
                     f'<td>{r.line}</td><td><code>{escape(r.code)}</code><br>{escape(r.name)}</td>'
                     f'<td>{r.current}<small>{flags}</small></td><td>{r.suggested}</td>'
                     f'<td><b>{r.route}</b><br>{escape(r.family)}</td>'
                     f'<td>{r.signal or "—"}</td><td>{escape(r.evidence)}</td></tr>')
    return """<!doctype html><html lang=en><meta charset=utf-8>
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'">
<title>LedgerSense | Chart audit</title>
<style>
*{box-sizing:border-box}body{color:#183449;background:#f1f5f7;margin:0;font:15px/1.5 'Segoe UI',sans-serif}
main{max-width:1480px;margin:auto;padding:3vw}header{background:#10334a;color:white;padding:24px;border-radius:12px}
header b{color:#7fe2d1;letter-spacing:2px;font-size:12px}h1{margin:7px 0;font-size:30px}p{margin:8px 0}
section{display:flex;gap:10px;flex-wrap:wrap;margin:15px 0}
section div{flex:1;min-width:145px;background:white;padding:15px;border-radius:9px}
strong{display:block;font-size:27px;color:#08675d}small{display:block;color:#9c480d}
nav{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin:16px 0}
input,select,button{padding:10px;border:1px solid #9dafba;background:white;border-radius:6px;color:inherit;font:inherit}
button{cursor:pointer}output{font-weight:bold}article{overflow:auto;max-height:68vh}
table{width:100%;border-collapse:collapse;background:white;font-size:14px}
td,th{text-align:left;vertical-align:top;padding:11px;border-bottom:1px solid #dbe4e9}
th{background:#16455b;color:white;position:sticky;top:0}tr:nth-child(even){background:#f8fafb}
td:nth-child(2){min-width:180px;overflow-wrap:anywhere}td:last-child{min-width:250px}
td b,code{color:#036658;font-weight:bold}summary{cursor:pointer}
@media print{nav{display:none}article{max-height:none;overflow:visible}th{position:static}
table{font-size:9px}td,th{min-width:0!important;padding:4px}tr{break-inside:avoid}@page{size:landscape}}
</style><main><header><b>LEDGERSENSE &nbsp; / &nbsp; 09A &nbsp; / &nbsp; PRIVATE</b>
<h1>Chart coverage and evidence needs</h1>
<p>Current shows a fresh chart preview. Proposed is a research suggestion awaiting review.
No accounts have been changed or approved. ML clues indicate possible overlap only.</p></header>
<section>""" + cards + """</section><p><b>Proposed types</b> &nbsp; """ + type_summary + """</p>
<details open><summary>How to read the review paths</summary><ul>""" + legend + """</ul></details>
<p>Bank means a cash or bank asset. A dash means no current ML clue.
Check duplicate warnings against the original comparison signs. Name suffixes after a colon are hidden.</p>
<nav><input type=search aria-label="Search" id=q autocomplete=off placeholder="Find code, name or family">
<select id=route aria-label="Review path"><option value="">All paths</option>""" + routes + """</select>
<select id=flag aria-label="Filter"><option value="">All rows</option>
<option value="ml">Partial ML clues</option><option value="unknown">Unknown type</option>
<option value="dup">Duplicate warning</option></select><button id=reset>Clear</button>
<output id=count></output></nav><article><table><thead><tr><th>Row</th><th>Code and head</th>
<th>Current</th><th>Proposed</th><th>Path and family</th><th>ML clue</th><th>Evidence to collect</th>
</tr></thead><tbody>""" + "".join(table) + """</tbody></table></article>
<script>
const el=id=>document.getElementById(id),rows=Array.from(document.querySelectorAll('tbody tr'));
function update(){
 const q=el('q').value.toLowerCase().trim(),path=el('route').value,f=el('flag').value;
 let n=0;
 for(const r of rows){
  r.hidden=!!((path&&r.dataset.route!==path)||(f&&r.dataset[f]!=='1')||!r.textContent.toLowerCase().includes(q));
  if(!r.hidden)n++;
 }
 el('count').textContent=n+' of '+rows.length;
}
for(const id of ['q','route','flag']) el(id).oninput=update;
el('reset').onclick=()=>{for(const id of ['q','route','flag'])el(id).value='';update()};
update();
</script></main></html>"""


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Local chart coverage report. No workspace writes.")
    parser.add_argument("chart")
    args = parser.parse_args()
    try:
        data = local_bytes(args.chart)
        rows = audit(data)
        directory = Path(__file__).resolve().parents[1]/"private"
        safe_path(directory)
        directory.mkdir(exist_ok=True)
        target = directory/"Chart-Audit-09A.html"
        if target.exists():
            target = directory/f"Chart-Audit-09A-{secrets.token_hex(4)}.html"
        with target.open("x",encoding="utf8") as out:
            out.write(render(rows))
        print("Report", target)
        print("Rows",len(rows),"|", dict(Counter(r.route for r in rows)))
    except (OSError,WorkspaceError):
        parser.error("Check the chart format, input path and private report folder.")


if __name__ == "__main__":
    main()
