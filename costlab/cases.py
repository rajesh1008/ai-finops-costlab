"""Chapters 8 and 25: thirteen short outside cases. Each carries a unit of outcome, its run lines, an allocated
share of a shared platform, a one-off implementation cost, a quality gate, and either a pre-AI baseline cost per
outcome ("avoided") or a value per outcome ("value"). Every figure is INVENTED for illustration; none describes a
real organisation. Periods are a month except where 'months' says otherwise (pharmaceutical is a quarter)."""
from costlab.appraisal import npv

AI_KEYS = ("model", "retrieval", "audio", "compute")


def per_outcome(lines: dict, outcomes: float, platform: float = 0.0) -> float:
    return (sum(lines.values()) + platform) / outcomes


def ai_share(lines: dict, ai_keys=AI_KEYS) -> float:
    tot = sum(lines.values())
    return sum(v for k, v in lines.items() if k in ai_keys) / tot


CASES = {
    "banking": dict(cash_share=0.6, unit="completed credit decision", attempts=12_000, outcomes=10_880,
                    lines={"model": 3_600, "retrieval": 2_400, "underwriter review": 0.30 * 12_000 * 9},
                    platform=1_200, build=180_000, basis="avoided",
                    baseline_lines={"underwriter review": 12_000 * 9}, baseline_outcomes=10_700,
                    gate=("decisions overturned on appeal", 220 / 10_880, 0.025)),
    "healthcare": dict(cash_share=0.45, unit="validated clinical record", attempts=40_000, outcomes=31_000,
                       lines={"model": 6_000, "audio": 8_000, "clinician review": 40_000 * 2.0,
                              "major-edit rework": 9_000 * 6.0},
                       platform=2_500, build=350_000, basis="avoided",
                       baseline_lines={"clinician documentation": 40_000 * 8.0}, baseline_outcomes=40_000,
                       gate=("notes needing a major edit", 9_000 / 40_000, 0.25)),
    "retail": dict(cash_share=1.0, unit="incremental order", attempts=25_000, outcomes=2_000, low_outcomes=1_000,
                   lines={"model": 14_000, "retrieval": 6_000},
                   platform=1_000, build=120_000, basis="value", value=18.0,
                   gate=("traffic held out from recommendations", 0.05, 0.05)),
    "accounting": dict(cash_share=0.7, unit="reconciled transaction", attempts=600_000, outcomes=543_720,
                       lines={"model": 4_200, "manual re-match": 600_000 * 0.08 * 0.60,
                              "reopened at close": 600_000 * 0.92 * 0.015 * 2.0},
                       platform=800, build=90_000, basis="avoided",
                       baseline_lines={"manual match": 600_000 * 0.20 * 0.60, "reopened at close": 600_000 * 0.80 * 0.01 * 2.0},
                       baseline_outcomes=590_000,
                       gate=("matches reopened at close", 0.015, 0.02)),
    "legal": dict(cash_share=0.8, unit="reviewed contract", attempts=1_200, outcomes=1_150,
                  lines={"model": 5_400, "lawyer check": 1_200 * 150 * 20 / 60},
                  platform=600, build=60_000, basis="avoided",
                  baseline_lines={"lawyer review": 1_200 * 150 * 45 / 60}, baseline_outcomes=1_200,
                  gate=("material clauses missed in a 5% second-lawyer audit", 0.006, 0.01)),
    "logistics": dict(cash_share=1.0, unit="incremental on-time delivery", attempts=50_000, outcomes=41_000 - 37_000, low_outcomes=2_000,
                      lines={"model": 2_500, "dispatcher approval": 50_000 * 0.05 * 3.0},
                      platform=500, build=75_000, basis="value", value=8.0,
                      gate=("complaints per 1,000 rebooked shipments, against 4.0 before", 3.8 / 1000, 4.0 / 1000)),
    "insurance": dict(cash_share=0.5, unit="claim settled right first time", attempts=20_000, outcomes=19_100,
                      lines={"model": 9_000, "retrieval": 1_500, "adjuster handling": 0.55 * 20_000 * 37.5,
                             "straight-through audit": 0.45 * 20_000 * 0.10 * 20.0,
                             "reopened claims": 20_000 * 0.045 * 60.0},
                      platform=2_000, build=650_000, basis="avoided",
                      baseline_lines={"adjuster handling": 20_000 * 37.5, "reopened claims": 20_000 * 0.06 * 60.0},
                      baseline_outcomes=18_800,
                      gate=("overpayment on the audited straight-through sample", 0.017, 0.020)),
    "manufacturing": dict(cash_share=1.0, unit="avoided downtime hour", attempts=300, outcomes=25 * 2, low_outcomes=10 * 2,
                          lines={"model": 3_000, "compute": 6_000, "engineer triage": 300 * 0.5 * 90},
                          platform=700, build=300_000, basis="value", value=4_000.0,
                          gate=("alerts an engineer confirms (precision)", 60 / 300, 0.15)),
    "cybersecurity": dict(cash_share=0.5, unit="validated incident", attempts=2_000_000, outcomes=45,
                          lines={"model": 30_000, "analyst review": 600 * 0.5 * 80},
                          platform=1_500, build=150_000, basis="avoided",
                          baseline_lines={"tier-1 triage": 72_000}, baseline_outcomes=40,
                          gate=("red-team incidents missed", 1 / 20, 0.05)),
    "pharmaceutical": dict(cash_share=0.0, unit="validated hypothesis", attempts=120, outcomes=9, low_outcomes=7, months=3,
                           lines={"compute": 40_000, "scientist curation": 20_000, "wet-lab tests": 120 * 25_000},
                           platform=2_000, build=400_000, basis="avoided",
                           baseline_lines={"scientist time": 60_000, "wet-lab tests": 120 * 25_000}, baseline_outcomes=6,
                           gate=("hypotheses passing a two-scientist screen before the bench", 120 / 160, 0.70)),
    "government": dict(cash_share=0.5, unit="service delivered on time", attempts=80_000, outcomes=74_000 - 1_200,
                       lines={"model": 16_000, "caseworker decision": 80_000 * 6.0},
                       platform=2_000, build=500_000, basis="avoided",
                       baseline_lines={"caseworker decision": 80_000 * 9.0}, baseline_outcomes=66_000 - 1_500,
                       gate=("widest gap in reversal rate between applicant groups, points", 0.006, 0.01)),
    "hr": dict(cash_share=0.5, unit="hire retained 90 days", attempts=6_000, outcomes=34,
               lines={"model": 3_000, "recruiter review": 600 * 20},
               platform=300, build=50_000, basis="avoided",
               baseline_lines={"recruiter screening": 6_000 * 4}, baseline_outcomes=30,
               gate=("lowest shortlist impact ratio across categories", 0.84, 0.80)),
    "education": dict(cash_share=0.5, unit="incremental mastery", attempts=200_000, outcomes=round(9_000 - 0.06 * 125_000), low_outcomes=750,
                      lines={"model": 24_000, "teacher review": 2_000 * 3.0},
                      platform=1_000, build=250_000, basis="value", value=60.0,
                      gate=("students kept in the comparison group", 0.10, 0.10)),
}

CH8 = ("banking", "healthcare", "retail", "accounting", "legal", "logistics", "insurance")
CH25 = ("manufacturing", "cybersecurity", "pharmaceutical", "government", "hr", "education")


def loaded(c: dict) -> float:
    return sum(c["lines"].values()) + c.get("platform", 0.0)


def benefit_per_outcome(c: dict) -> float:
    if c["basis"] == "value":
        return c["value"]
    return sum(c["baseline_lines"].values()) / c["baseline_outcomes"]


def monthly_net(c: dict, outcomes: float | None = None, cash: bool = False) -> float:
    """Benefit less loaded run cost, per month. cash=True: the human effort freed (benefit less the human lines
    that remain) leaves a budget only at cash_share (hours not refilled, contractors released; the rest is
    capacity, real but not cash), while the model, compute and platform lines are new cash spend in full."""
    n = c["outcomes"] if outcomes is None else outcomes
    benefit = benefit_per_outcome(c) * n
    if not cash:
        return (benefit - loaded(c)) / c.get("months", 1)
    human = sum(v for k, v in c["lines"].items() if k not in AI_KEYS)
    new_spend = loaded(c) - human
    return (c.get("cash_share", 1.0) * (benefit - human) - new_spend) / c.get("months", 1)


def payback_months(c: dict, outcomes: float | None = None, cash: bool = False) -> float | None:
    m = monthly_net(c, outcomes, cash)
    return c["build"] / m if m > 0 else None


def first_year_roi(c: dict, outcomes: float | None = None, cash: bool = False) -> float:
    return (12 * monthly_net(c, outcomes, cash) - c["build"]) / c["build"]


def npv36(c: dict, rate: float = 0.10, outcomes: float | None = None, cash: bool = False) -> float:
    return npv(rate, [-c["build"]] + [monthly_net(c, outcomes, cash)] * 36)


def gate_passes(c: dict) -> bool:
    name, observed, limit = c["gate"]
    higher_is_better = name.startswith(("alerts an engineer", "hypotheses passing", "lowest shortlist", "traffic held", "students kept"))
    return observed >= limit if higher_is_better else observed <= limit
