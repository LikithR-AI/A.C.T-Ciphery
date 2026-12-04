"""Optional, model-faithful explanations for registered predictions."""
from __future__ import annotations


def explain_tree_prediction(model, frame, feature_names: list[str], max_features: int = 20) -> dict:
    """Return a local explanation for tree or linear estimators.

    The function name is retained for the existing API contract. Tree models
    use SHAP when available; linear pipelines use coefficient contributions
    after preprocessing. Both outputs are explicitly non-causal indicators.
    """
    estimator = model
    transformed = frame
    if hasattr(model, "named_steps"):
        steps = list(model.named_steps.values())
        if steps:
            estimator = steps[-1]
            if len(steps) > 1:
                transformed = model[:-1].transform(frame)

    coefficients = getattr(estimator, "coef_", None)
    if coefficients is not None:
        row = coefficients[0] if getattr(coefficients, "ndim", 1) > 1 else coefficients
        values = [float(value) * float(input_value) for value, input_value in zip(row, transformed[0], strict=True)]
        ranked = sorted(zip(feature_names, values, strict=True), key=lambda item: abs(item[1]), reverse=True)[:max_features]
        return {
            "method": "linear_coefficient_contribution",
            "causal": False,
            "contributions": [{"feature": name, "value": value} for name, value in ranked],
            "limitations": "Contributions are to the model decision function after preprocessing; they are not causal evidence.",
        }

    importance = getattr(estimator, "feature_importances_", None)
    if importance is None:
        return {"method": "unavailable", "causal": False, "contributions": []}

    try:
        import shap

        explainer = shap.TreeExplainer(model)
        values = explainer.shap_values(frame)
        if isinstance(values, list):
            values = values[-1]
        row = values[0]
        ranked = sorted(
            zip(feature_names, row, strict=True), key=lambda item: abs(float(item[1])), reverse=True
        )[:max_features]
        return {
            "method": "shap_tree",
            "causal": False,
            "contributions": [{"feature": name, "value": float(value)} for name, value in ranked],
        }
    except Exception:
        ranked = sorted(
            zip(feature_names, importance, strict=True), key=lambda item: float(item[1]), reverse=True
        )[:max_features]
        return {
            "method": "global_feature_importance_fallback",
            "causal": False,
            "contributions": [{"feature": name, "value": float(value)} for name, value in ranked],
            "limitations": "Install a compatible SHAP runtime for local per-record tree explanations.",
        }
