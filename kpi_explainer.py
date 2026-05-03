"""Rule-based KPI explanations for learner-friendly retrieval output."""


def explain_supplier(meta: dict) -> str:
    """Plain-language rationale from stored metadata (deterministic thresholds)."""
    risk = str(meta.get("risk_level", "")).strip()
    try:
        on_time = float(meta["on_time_delivery_rate"])
    except (KeyError, TypeError, ValueError):
        on_time = 0.0
    try:
        fulfillment = float(meta["delivery_fulfillment_rate"])
    except (KeyError, TypeError, ValueError):
        fulfillment = 0.0

    parts: list[str] = []
    if on_time >= 90:
        parts.append("strong on-time delivery")
    elif on_time >= 75:
        parts.append("moderate on-time delivery")
    else:
        parts.append("weak on-time delivery")

    if fulfillment >= 95:
        parts.append("strong fulfillment")
    elif fulfillment >= 88:
        parts.append("acceptable fulfillment")
    else:
        parts.append("weak fulfillment")

    reason_parts: list[str] = []
    if risk == "High":
        reason_parts.append(
            f"risk is High largely because KPIs breach thresholds (on-time {on_time}% or fulfillment {fulfillment}%)"
        )
    elif risk == "Low":
        reason_parts.append("risk is Low because KPIs generally meet stronger performance bands")
    else:
        reason_parts.append("risk is Medium with mixed KPI signals")

    return (
        "; ".join(parts)
        + ". "
        + "; ".join(reason_parts)
        + "."
    )
