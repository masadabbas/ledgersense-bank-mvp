"""Conservative account name suggestions. Codes never determine types."""
from collections import Counter
from dataclasses import dataclass
import re

from .storage import WorkspaceError

TYPES = ("ASSET", "LIABILITY", "EQUITY", "INCOME", "EXPENSE")
CHOICES = TYPES + ("BANK", "HOLD", "HEADING")
GROUPS = {
    "BANK": "main bank account|savings bank account|bank account|current account|cash at bank|cash in hand|petty cash|bank current account",
    "ASSET": "computer equipment|office equipment|plant and machinery|motor vehicles|fixtures and fittings|trade debtors|accounts receivable|inventory|stock|prepayments|goodwill|freehold property|land and buildings|trade receivables",
    "LIABILITY": "bank loan|bank loans|loan payable|trade creditors|accounts payable|accruals|vat payable|corporation tax payable|trade payables|bank overdraft",
    "EQUITY": "opening equity|share capital|retained earnings|capital introduced|ordinary share capital|share premium|owner capital|owners capital",
    "INCOME": "sales|turnover|service income|fees earned|sales revenue|rental income|interest received|commission received|other income|interest income",
    "EXPENSE": "rent|rent expense|rent and rates|bank charges|bank fees|utilities|office supplies|travel|software subscriptions|insurance|wages|salaries|wages and salaries|repairs and maintenance|advertising|accountancy fees|audit fees|legal fees|postage|printing and stationery|telephone|motor expenses|depreciation expense|interest paid|cost of sales|purchases|light and heat|electricity|subscriptions|staff training|stationery|professional fees|cleaning|office expenses",
}
KNOWN = {term:kind for kind, terms in GROUPS.items() for term in terms.split("|")}
HEADINGS = {"assets","liabilities","equity","income","expenses","current assets","fixed assets",
            "current liabilities","overheads","administrative expenses","non current assets"}


def key(name):
    return " ".join(re.findall(r"\w+", name.casefold().replace("&", " and ")))


@dataclass(frozen=True)
class Suggestion:
    code: str
    name: str
    choice: str
    flags: tuple

    @property
    def kind(self):
        return "ASSET" if self.choice == "BANK" else self.choice if self.choice in TYPES else "UNKNOWN"


def suggest(rows, existing):
    names = Counter(key(h.name) for h in existing)
    names.update(key(n) for _, n in rows)
    codes = {h.code.casefold() for h in existing}
    prior = {}
    for h in existing:
        if h.postable:
            prior.setdefault(key(h.name), set()).add("BANK" if h.bank else h.kind)
    result = []
    for code, name in rows:
        if code.casefold() in codes:
            raise WorkspaceError("EXISTING_CODE: choose an unused code, including archived codes.")
        term = key(name)
        flags = ["DUPLICATE_NAME"] if names[term] > 1 else []
        candidates = set(prior.get(term, ()))
        match = KNOWN.get(term) or contextual(term)
        if match:
            candidates.add(match)
        if term in HEADINGS or term.startswith(("total ", "subtotal ")) or name.endswith(":"):
            choice = "HEADING"
            flags.append("NON_POSTABLE")
        elif len(candidates) == 1:
            choice = candidates.pop()
        else:
            choice = "HOLD"
            flags.append("CONFLICT" if candidates else "UNKNOWN_TYPE")
        result.append(Suggestion(code, name, choice, tuple(flags)))
    return tuple(result)



def contextual(term):
    """Use whole accounting phrases only. Never infer a loan side or VAT treatment."""
    if re.fullmatch(r"(?:bank account [a-z0-9 ]+ (?:current account|cash)|cash at bank and in hand)", term):
        return "BANK"
    if re.fullmatch(r"(?:[a-z]+ equipment|fixtures and fittings|motor vehicles?|plant and machinery|investments|other capital assets?) (?:brought forward|purchase|additions|disposals?|depreciation brought forward)", term):
        return "ASSET"
    if re.fullmatch(r"depreciation on disposal of (?:[a-z]+ equipment|fixtures and fittings|motor vehicles|other capital assets?)", term):
        return "ASSET"
    if term in {"pension creditor","corporation tax creditor","corporation tax payable","paye creditor"}:
        return "LIABILITY"
    if term in {"commission paid","internet and telephone","mobile phone","mileage","staff accommodation",
                "travel accommodation","business mileage","bank account charges","bank transaction charges",
                "direct materials costs","employer pension costs","employer pension contributions",
                "business travel costs","office running costs","current corporation tax expense",
                "deferred corporation tax expense","staff entertaining","motor vehicle costs",
                "staff entertainment","computer running costs","employer ni contributions"}:
        return "EXPENSE"
    if term in {"other debtors","other receivables","stock on hand","cash balance","investments"}:
        return "ASSET"
    if term in {"other creditors","other payables","pension payable","loans payable"}:
        return "LIABILITY"
    if term in {"capital account","profit and loss reserve","retained profit","called up share capital"}:
        return "EQUITY"
    if term in {"sales income","commission income","other operating income","interest receivable income"}:
        return "INCOME"
    if term in {"equipment hire","subcontractor costs","office costs","computer software subscriptions",
                "staff costs","printing","sundries","legal and professional fees","consultancy fees",
                "staff pensions","directors salaries","directors staff pensions","depreciation charge",
                "staff welfare","charitable donations","travel and subsistence","bank service charges",
                "bad debts written off","postage and telephone","advertising and marketing",
                "advertising and promotion","bank interest charges","business insurance",
                "training costs","staff training costs","other staff costs","other direct costs",
                "employer pension contributions","pension costs","fuel costs","bank charges and interest",
                "telephone and internet","net wages expense","motor running expenses","paye ni expense",
                "corporation tax expense","deferred tax expense","income tax expense"}:
        return "EXPENSE"
    return None


