"""
SYNERA - Financial Health Explainability
Bank 1 (CIB) deployment helper.

The module expects the artifact dictionary saved by the notebook:
{
    "model": DecisionTreeClassifier,
    "features": [...],
    "classes": [...],
    "band_order": [...],
    "benchmarks": {...},
    ...
}

This module does not train or modify the model.
"""

from typing import Any, Dict, List, Union

import pandas as pd


DEFAULT_BENCHMARKS = {
    "savings_to_income_ratio": 3.0,
    "debt_to_income_ratio": 0.15,
    "spend_ratio": 0.70,
}

DEFAULT_ACTIONS = {
    "savings": (
        "Build an emergency fund until savings cover at least "
        "3 months of income."
    ),
    "debt": (
        "Reduce outstanding debt, starting with the most expensive balances."
    ),
    "spend": (
        "Bring monthly spending below 70% of income; review discretionary categories."
    ),
}


def _as_customer_frame(
    customer: Union[pd.DataFrame, pd.Series, Dict[str, Any]],
    features: List[str],
) -> pd.DataFrame:
    """Convert one customer's input into a one-row DataFrame in model feature order."""
    if isinstance(customer, pd.Series):
        frame = customer.to_frame().T
    elif isinstance(customer, dict):
        frame = pd.DataFrame([customer])
    elif isinstance(customer, pd.DataFrame):
        frame = customer.copy()
    else:
        raise TypeError("customer must be a pandas DataFrame, Series, or dict")

    missing = [feature for feature in features if feature not in frame.columns]
    if missing:
        raise ValueError(f"Missing required model features: {missing}")

    if len(frame) != 1:
        raise ValueError("Explainability expects exactly one customer at a time.")

    return frame.loc[:, features]


def _decision_path(model: Any, customer_frame: pd.DataFrame) -> List[Dict[str, Any]]:
    """Return every internal Decision Tree split traversed by this customer."""
    feature_names = list(model.feature_names_in_)
    node_indicator = model.decision_path(customer_frame)
    leaf_id = int(model.apply(customer_frame)[0])

    node_indices = node_indicator.indices[
        node_indicator.indptr[0]:node_indicator.indptr[1]
    ]

    path = []
    for node_id in node_indices:
        if int(node_id) == leaf_id:
            continue

        feature_index = int(model.tree_.feature[node_id])
        threshold = float(model.tree_.threshold[node_id])
        feature = feature_names[feature_index]
        value = float(customer_frame.iloc[0][feature])

        operator = "<=" if value <= threshold else ">"
        path.append({
            "feature": feature,
            "customer_value": value,
            "condition": operator,
            "threshold": threshold,
            # True means the sample followed the left (<=) branch;
            # False means it followed the right (>) branch.
            "branch_taken": "left" if operator == "<=" else "right",
        })

    return path


def _customer_friendly_summary(
    path: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """
    Create one customer-facing summary per feature.
    The complete, unmodified sequence of split conditions remains in decision_path.
    """
    grouped: Dict[str, List[Dict[str, Any]]] = {}
    for step in path:
        grouped.setdefault(step["feature"], []).append(step)

    display_names = {
        "savings_to_income_ratio": "Savings",
        "debt_to_income_ratio": "Debt Burden",
        "spend_ratio": "Spending",
    }

    summaries = []
    for feature, steps in grouped.items():
        value = steps[0]["customer_value"]
        thresholds = []
        for step in steps:
            threshold = step["threshold"]
            if not any(abs(threshold - existing) < 1e-12 for existing in thresholds):
                thresholds.append(threshold)

        if feature == "savings_to_income_ratio":
            value_text = f"{value:.1f} months of income"
            threshold_text = ", ".join(f"{x:.1f} months" for x in thresholds)
            message = (
                f"Your savings cover {value_text}. The model evaluated this "
                f"measure at {len(steps)} decision point(s), using threshold(s): "
                f"{threshold_text}."
            )
        elif feature == "debt_to_income_ratio":
            value_text = f"{value:.1%}"
            threshold_text = ", ".join(f"{x:.1%}" for x in thresholds)
            message = (
                f"Your debt-to-income ratio is {value_text}. The model evaluated "
                f"this measure at {len(steps)} decision point(s), using "
                f"threshold(s): {threshold_text}."
            )
        elif feature == "spend_ratio":
            value_text = f"{value:.1%}"
            threshold_text = ", ".join(f"{x:.1%}" for x in thresholds)
            message = (
                f"Your spending represents {value_text} of your income. The model "
                f"evaluated this measure at {len(steps)} decision point(s), "
                f"using threshold(s): {threshold_text}."
            )
        else:
            value_text = f"{value:.3f}"
            threshold_text = ", ".join(f"{x:.3f}" for x in thresholds)
            message = (
                f"{display_names.get(feature, feature)} is {value_text}. "
                f"The model evaluated it using threshold(s): {threshold_text}."
            )

        summaries.append({
            "feature": display_names.get(feature, feature),
            "customer_value": value,
            "thresholds_used": thresholds,
            "decision_points": len(steps),
            "message": message,
        })

    return summaries


def _areas_to_improve(
    customer_frame: pd.DataFrame,
    benchmarks: Dict[str, float],
    actions: Dict[str, str],
) -> List[Dict[str, str]]:
    """Apply the notebook's existing healthy benchmarks and recommendations."""
    row = customer_frame.iloc[0]
    areas = []

    savings_benchmark = benchmarks["savings_to_income_ratio"]
    debt_benchmark = benchmarks["debt_to_income_ratio"]
    spend_benchmark = benchmarks["spend_ratio"]

    if row["savings_to_income_ratio"] < savings_benchmark:
        areas.append({
            "type": "savings",
            "message": (
                f"Savings cover {row['savings_to_income_ratio']:.1f} months "
                f"of income (healthy: {savings_benchmark:.0f}+)."
            ),
            "recommendation": actions["savings"],
        })

    if row["debt_to_income_ratio"] > debt_benchmark:
        # Preserve the notebook's existing conversion: debt ratio * 36.
        debt_months = row["debt_to_income_ratio"] * 36
        healthy_months = debt_benchmark * 36
        areas.append({
            "type": "debt",
            "message": (
                f"Debt equals {debt_months:.1f} months of income "
                f"(healthy: under {healthy_months:.1f})."
            ),
            "recommendation": actions["debt"],
        })

    if row["spend_ratio"] > spend_benchmark:
        areas.append({
            "type": "spend",
            "message": (
                f"Spending takes {row['spend_ratio']:.0%} of income "
                f"(healthy: under {spend_benchmark:.0%})."
            ),
            "recommendation": actions["spend"],
        })

    return areas


def generate_customer_explanation(
    customer: Union[pd.DataFrame, pd.Series, Dict[str, Any]],
    artifact: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Generate the prediction, full tree path, concise customer-facing explanation,
    and improvement recommendations for one customer.
    """
    if not isinstance(artifact, dict) or "model" not in artifact:
        raise ValueError(
            "artifact must be the dictionary loaded from "
            "financial_health_model.joblib"
        )

    model = artifact["model"]
    features = list(artifact.get("features", model.feature_names_in_))
    customer_frame = _as_customer_frame(customer, features)

    prediction = model.predict(customer_frame)[0]
    full_path = _decision_path(model, customer_frame)
    benchmarks = artifact.get("benchmarks", DEFAULT_BENCHMARKS)

    return {
        "predicted_band": str(prediction),
        "why_this_result": {
            "method": "Decision Tree Decision Path",
            "summary": _customer_friendly_summary(full_path),
        },
        "decision_path": full_path,
        "areas_to_improve": _areas_to_improve(
            customer_frame,
            benchmarks,
            DEFAULT_ACTIONS,
        ),
    }
