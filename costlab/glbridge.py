"""Chapter 23: from the cost ledger to the general ledger.

The cost ledger answers "who used what"; the general ledger answers "what kind of expense is it, in which
period". This module maps invoice lines to accounts with a versioned rule table, keeps unclassified lines in a
visible suspense account, amortises a prepaid commitment as it is consumed, depreciates owned capacity, and
reconciles the two ledgers. Account codes, rules, prepaid amounts and useful lives are ASSUMED examples; the
accounting policy itself belongs to the company's controller and auditors.
"""
from __future__ import annotations
from dataclasses import dataclass
import json
import pathlib

FIXTURE = pathlib.Path(__file__).resolve().parents[1] / "fixtures" / "fieldstone_invoices.json"

COST_OF_REVENUE = "5100 Cost of revenue: AI inference"
RND = "6100 Research and development: model evaluation"
OPEX_PLATFORM = "6200 Operating expense: AI platform and observability"
SUSPENSE = "1990 Suspense: unclassified AI cost"
PREPAID = "1400 Prepaid AI commitment"
AP = "2100 Accounts payable: AI vendors"
FIXED_ASSET = "1600 Owned accelerators"
ACC_DEP = "1690 Accumulated depreciation: accelerators"
DEP_EXP = "5150 Cost of revenue: accelerator depreciation"

# product tags that serve paying customers in production (ASSUMED policy for the example)
CUSTOMER_FACING = {"support-agent", "nl-query", "knowledge-assistant", "report-pipeline"}


@dataclass(frozen=True)
class Rule:
    match_unit: str | None = None
    match_tag_in: frozenset | None = None
    match_vendor: str | None = None
    untagged: bool = False
    account: str = SUSPENSE

    def applies(self, line) -> bool:
        if self.match_unit and line.get("unit") != self.match_unit:
            return False
        if self.match_vendor and line.get("vendor") != self.match_vendor:
            return False
        if self.match_tag_in is not None and line.get("product_tag") not in self.match_tag_in:
            return False
        if self.untagged and line.get("product_tag") is not None:
            return False
        return True


RULES_V1 = ("2026-10-v1", [
    Rule(match_unit="mixed", account=SUSPENSE),                         # Chapter 1: never guess a mixed line
    Rule(match_vendor="eval-vendor", account=RND),
    Rule(match_vendor="observability-vendor", account=OPEX_PLATFORM),
    Rule(match_tag_in=frozenset(CUSTOMER_FACING), account=COST_OF_REVENUE),
    Rule(untagged=True, account=SUSPENSE),
])


def load_lines(path=FIXTURE):
    return json.loads(pathlib.Path(path).read_text())["lines"]


def classify(lines, rules=RULES_V1):
    version, table = rules
    out = []
    for ln in lines:
        acct = next((r.account for r in table if r.applies(ln)), SUSPENSE)
        out.append({**ln, "account": acct, "rule_version": version})
    return out


def totals_by_account(classified):
    t = {}
    for ln in classified:
        t[ln["account"]] = t.get(ln["account"], 0.0) + ln["amount_usd"]
    return dict(sorted(t.items()))


def clear_suspense(classified, allocation: dict, account_for_share=COST_OF_REVENUE, rnd_share: float = 0.0):
    """Clear suspense lines by an allocation decided before close (Chapter 23's allocation rules): `allocation`
    gives each suspense line's share that is customer-facing; the rest goes to R&D at `rnd_share` or to platform."""
    out = []
    for ln in classified:
        if ln["account"] != SUSPENSE:
            out.append(ln)
            continue
        share = allocation.get(ln["description"])
        if share is None:
            out.append(ln)                      # stays visible in suspense; the close checklist will stop on it
            continue
        cor = ln["amount_usd"] * share
        rest = ln["amount_usd"] - cor
        out.append({**ln, "amount_usd": cor, "account": account_for_share, "cleared_from": SUSPENSE})
        if rest:
            out.append({**ln, "amount_usd": rest, "account": RND if rnd_share else OPEX_PLATFORM, "cleared_from": SUSPENSE})
    return out


ACCRUED = "2150 Accrued AI cost (estimate)"


def _split(amount: float, weights: dict) -> dict:
    tot = sum(weights.values())
    keys = list(weights)
    out = {k: round(amount * weights[k] / tot, 2) for k in keys}
    out[keys[-1]] = round(amount - sum(v for k, v in out.items() if k != keys[-1]), 2)   # pennies to the last line
    return out


def accrual_journal(accrual_usd: float, weights: dict) -> list:
    """Day-three entry: debit expense accounts in proportion to the meter's classification, credit accrued cost."""
    lines = [(a, v, 0.0) for a, v in _split(accrual_usd, weights).items()]
    lines.append((ACCRUED, 0.0, round(accrual_usd, 2)))
    return lines


def invoice_journal(classified, accrual_usd: float) -> list:
    """Invoice-day entry: reverse the accrual, debit the true-up by account, credit payables with the invoice."""
    by_acct = totals_by_account(classified)
    invoice = sum(by_acct.values())
    booked = _split(accrual_usd, by_acct)
    lines = [(ACCRUED, round(accrual_usd, 2), 0.0)]
    for a, v in by_acct.items():
        d = round(v - booked[a], 2)
        lines.append((a, d, 0.0) if d >= 0 else (a, 0.0, -d))
    lines.append((AP, 0.0, round(invoice, 2)))
    return lines


def balanced(lines) -> bool:
    return round(sum(d for _, d, _ in lines) - sum(c for _, _, c in lines), 2) == 0


def prepaid_schedule(prepaid_usd: float, months: int, monthly_usage_usd: list[float]):
    """A prepaid commitment is an asset that is expensed as it is consumed, not when it is paid. Unused balance at
    the end of the term is expensed as breakage (if the contract forfeits it). Returns month rows."""
    bal, rows = prepaid_usd, []
    for m, use in enumerate(monthly_usage_usd[:months], start=1):
        draw = min(bal, use)
        bal -= draw
        rows.append({"month": m, "usage": use, "drawn": draw, "overage": use - draw, "balance": bal})
    breakage = bal
    return {"rows": rows, "breakage": breakage}


def straight_line_depreciation(cost: float, residual: float, life_months: int) -> float:
    return (cost - residual) / life_months


def reconcile(cost_ledger_total: float, gl_postings: dict, known_items: dict):
    """Cost ledger total against GL AI accounts. `known_items` are explained differences (true-ups, FX, credits,
    tax). Anything left is unexplained and goes on the close checklist."""
    gl = sum(gl_postings.values())
    explained = sum(known_items.values())
    return {"cost_ledger": cost_ledger_total, "gl": gl, "difference": gl - cost_ledger_total,
            "explained": explained, "unexplained": round(gl - cost_ledger_total - explained, 2)}
