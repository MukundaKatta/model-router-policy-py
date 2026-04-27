"""model_router_policy -- policy-based model routing by capability, cost, latency, privacy."""

from dataclasses import dataclass
from typing import Iterable, Optional


@dataclass(frozen=True)
class Candidate:
    model: dict
    score: float


@dataclass(frozen=True)
class RoutingDecision:
    model: Optional[dict]
    reason: str  # "selected_highest_policy_score" | "no_model_satisfies_policy"
    candidates: list[Candidate]


def supports(request: dict, model: dict) -> bool:
    """True if the model satisfies the hard constraints in the request."""
    if not isinstance(model, dict) or not isinstance(request, dict):
        return False
    required = request.get("required_capabilities") or request.get("requiredCapabilities") or []
    m_caps = model.get("capabilities") or []
    if any(c not in m_caps for c in required):
        return False
    if request.get("private_data") or request.get("privateData"):
        if model.get("allows_private_data", model.get("allowsPrivateData", True)) is False:
            return False
    max_cost = request.get("max_cost_per_1k_tokens") or request.get("maxCostPer1kTokens")
    if max_cost is not None:
        if (model.get("cost_per_1k_tokens", model.get("costPer1kTokens")) or 0) > max_cost:
            return False
    max_latency = request.get("max_latency_ms") or request.get("maxLatencyMs")
    if max_latency is not None:
        if (model.get("p50_latency_ms", model.get("p50LatencyMs")) or 0) > max_latency:
            return False
    return True


def score_model(request: dict, model: dict) -> float:
    """Weighted score: quality (0.55), cost (0.25), latency (0.20), preferred-cap fit (0.10/cap)."""
    quality = float(model.get("quality", 0.5))
    cost_per_1k = float(model.get("cost_per_1k_tokens", model.get("costPer1kTokens", 0)) or 0)
    cost = 1.0 / (1.0 + cost_per_1k)
    p50 = float(model.get("p50_latency_ms", model.get("p50LatencyMs", 1000)) or 1000)
    latency = 1.0 / (1.0 + p50 / 1000.0)
    preferred = request.get("preferred_capabilities") or request.get("preferredCapabilities") or []
    m_caps = model.get("capabilities") or []
    fit = sum(1 for c in preferred if c in m_caps) * 0.1
    return quality * 0.55 + cost * 0.25 + latency * 0.20 + fit


def route_model(request: dict, models: Iterable[dict]) -> RoutingDecision:
    """Filter by hard constraints, then rank by policy score."""
    candidates = sorted(
        (Candidate(model=m, score=score_model(request, m)) for m in models if supports(request, m)),
        key=lambda c: -c.score,
    )
    if not candidates:
        return RoutingDecision(model=None, reason="no_model_satisfies_policy", candidates=[])
    return RoutingDecision(
        model=candidates[0].model,
        reason="selected_highest_policy_score",
        candidates=candidates,
    )


__version__ = "0.1.0"
__all__ = ["route_model", "supports", "score_model", "Candidate", "RoutingDecision"]
