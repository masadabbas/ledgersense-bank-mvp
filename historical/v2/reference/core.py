"""Small executable specification. Use only the trusted sample files here."""
import csv
import json
import re
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf8"))

A = read("config/accounts.json")
P = read("config/policy.json")
assert all(P[k] is False for k in ("auto_post", "auto_match", "tax_advice"))

def money(s):
    if not re.fullmatch(r"(0|[1-9][0-9]{0,10})(\.[0-9]{1,2})?", s):
        raise ValueError("BAD_AMOUNT")
    whole, _, frac = s.partition(".")
    return int(whole)*100 + int(frac.ljust(2,"0"))

def norm(s):
    return re.sub("[^A-Z0-9]", "", s.upper())

def gl(d):
    if d["kind"] == "CPR":
        return None
    words = " " + " ".join(re.findall("[a-z0-9]+", d["description"].lower())) + " "
    hits = [a["code"] for a in A["accounts"]
            if any(" "+k+" " in words for k in a["keywords"])]
    return hits[0] if len(hits)==1 else A["unresolved"]

def check_bank(rows, opening):
    for b in rows:
        dr, cr = money(b["debit"]), money(b["credit"])
        if bool(dr)==bool(cr):
            raise ValueError("BAD_DIRECTION")
        opening += cr-dr
        if opening != money(b["balance"]):
            raise ValueError("BAD_BALANCE")

def valid(d):
    return money(d["total"])>0 and (d["kind"]=="CPR" or
        money(d["base"])+money(d["tax"])-money(d["discount"])==money(d["total"]))

def pair(d,b):
    lag = (date.fromisoformat(b["date"])-date.fromisoformat(d["date"])).days
    ref = norm(d["reference"])
    same = len(ref)>=4 and ref==norm(b["reference"])
    debit = money(b["debit"])
    exact = debit==money(d["total"])
    if not debit or not P["lag_min"]<=lag<=P["lag_max"] or not (same or exact):
        return None
    return ("SUGGEST" if same else "CHECK") if exact else "VARIANCE"

def run(docs,bank):
    out = {}
    for d in docs:
        matches = [(b["id"],pair(d,b)) for b in bank] if valid(d) else []
        pairs = sorted((i,s) for i,s in matches if s)
        status = "UNMATCHED" if valid(d) else "BLOCKED"
        if pairs:
            status = pairs[0][1] if len(pairs)==1 else "AMBIGUOUS"
        out[d["id"]] = [gl(d),status,[i for i,s in pairs]]
    for row in out.values():
        if any(sum(i in other[2] for other in out.values())>1 for i in row[2]):
            row[1]="AMBIGUOUS"
    return out

def rows(name):
    with (ROOT/"fixtures"/(name+".csv")).open(encoding="utf8",newline="") as f:
        return list(csv.DictReader(f))

if __name__=="__main__":
    bank=rows("bank")
    check_bank(bank,1000000)
    print(json.dumps(run(rows("documents"),bank),indent=2))
