"""Statement arithmetic only. No acceptance, posting or history writes."""
from .statement import Issue, MAX_PENCE, MAX_ISSUES, StatementError


def opening_hint(batch):
    first = batch.rows[0]
    if first.balance_pence is None:
        return None
    hint = first.balance_pence - first.signed_pence
    if abs(hint) > MAX_PENCE:
        raise StatementError(Issue(first.line,"opening","Implied opening exceeds supported range."))
    return hint


def reconcile(batch, opening, closing):
    for field, value in (("opening",opening), ("closing",closing)):
        if type(value) is not int or abs(value) > MAX_PENCE:
            raise StatementError(Issue(1,field,"Confirm a valid signed balance in pence."))
    expected = opening
    issues = []
    for row in batch.rows:
        expected += row.signed_pence
        if abs(expected) > MAX_PENCE:
            raise StatementError(Issue(row.line,"running_balance","Balance exceeds supported range."))
        if row.balance_pence is not None and row.balance_pence != expected:
            delta = row.balance_pence - expected
            issues.append(Issue(row.line,"running_balance",
                                f"Reported minus calculated = {delta:+d} pence. Check opening and rows."))
            if len(issues) == MAX_ISSUES:
                break
    if len(issues) < MAX_ISSUES and expected != closing:
        issues.append(Issue(batch.rows[-1].line,"closing",
                            f"Confirmed minus calculated = {closing-expected:+d} pence. Check statement."))
    if issues:
        raise StatementError(*issues)
    return expected
