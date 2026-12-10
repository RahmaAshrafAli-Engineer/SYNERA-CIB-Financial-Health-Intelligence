"""Customer-facing explanation for the financial health model.

The decision path and the 'areas to improve' come from financial_health_explainability.py (unchanged).
This file only turns the decision path into plain language, using one consistent unit per measure.
"""
from core.financial_health_explainability import generate_customer_explanation

FEATURES = ["savings_to_income_ratio", "debt_to_income_ratio", "spend_ratio"]
LABEL = {"savings_to_income_ratio": "Savings", "debt_to_income_ratio": "Debt load", "spend_ratio": "Spending"}


def _value(feature, v):
    if feature == "savings_to_income_ratio": return f"{v:.1f} months of income"
    if feature == "debt_to_income_ratio": return f"{v * 36:.1f} months of income"     # same unit as the 'areas to improve' messages
    return f"{v:.0%} of income"


def _num(feature, t):
    if feature == "savings_to_income_ratio": return f"{t:.1f}"
    if feature == "debt_to_income_ratio": return f"{t * 36:.1f}"
    return f"{t:.0%}"


def _unit(feature):
    return "" if feature == "spend_ratio" else " months of income"


def _meets_benchmark(feature, v, bench):
    if feature == "savings_to_income_ratio": return v >= bench[feature]
    return v <= bench[feature]


def plain_why(path, bench):
    """One sentence per measure: where the customer sits relative to the cut-offs the model actually used."""
    steps_by = {}
    for s in path: steps_by.setdefault(s["feature"], []).append(s)
    out = []
    for f in FEATURES:
        steps = steps_by.get(f)
        if not steps: continue
        v = steps[0]["customer_value"]
        lows = [s["threshold"] for s in steps if s["condition"] == ">"]        # customer is above these cut-offs
        highs = [s["threshold"] for s in steps if s["condition"] == "<="]      # customer is at or below these cut-offs
        lo, hi = (max(lows) if lows else None), (min(highs) if highs else None)
        if lo is not None and hi is not None: where = f"between {_num(f, lo)} and {_num(f, hi)}{_unit(f)}"
        elif lo is not None: where = f"above {_num(f, lo)}{_unit(f)}"
        else: where = f"at or below {_num(f, hi)}{_unit(f)}"
        ok = _meets_benchmark(f, v, bench)
        out.append({"measure": LABEL[f], "value_text": _value(f, v), "position": where, "healthy": ok,
                    "sentence": f"{LABEL[f]}: {_value(f, v)}. The model places this {where}."})
    return out


def explain_customer(ratios: dict, artifact: dict) -> dict:
    """ratios: savings_to_income_ratio, debt_to_income_ratio, spend_ratio (floats)."""
    row = {k: float(ratios[k]) for k in FEATURES}
    raw = generate_customer_explanation(row, artifact)
    bench = artifact["benchmarks"]
    why = plain_why(raw["decision_path"], bench)
    met = sum(_meets_benchmark(f, row[f], bench) for f in FEATURES)
    return {"band": raw["predicted_band"], "why": why, "areas": raw["areas_to_improve"], "benchmarks_met": met,
            "decision_path": raw["decision_path"], "module_summary": raw["why_this_result"]["summary"]}
