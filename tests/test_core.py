from model_router_policy import route_model, supports, score_model


MODELS = [
    {"name": "haiku", "capabilities": ["chat"], "quality": 0.7, "cost_per_1k_tokens": 0.5, "p50_latency_ms": 400, "allows_private_data": True},
    {"name": "sonnet", "capabilities": ["chat", "tools"], "quality": 0.9, "cost_per_1k_tokens": 3, "p50_latency_ms": 800, "allows_private_data": True},
    {"name": "opus", "capabilities": ["chat", "tools", "vision"], "quality": 0.95, "cost_per_1k_tokens": 15, "p50_latency_ms": 1500, "allows_private_data": False},
]


def test_no_constraints_picks_highest_quality_balance():
    res = route_model({}, MODELS)
    assert res.model is not None
    assert res.reason == "selected_highest_policy_score"
    assert len(res.candidates) == 3


def test_required_capability_filter():
    res = route_model({"required_capabilities": ["vision"]}, MODELS)
    assert res.model["name"] == "opus"


def test_required_capability_fails_for_no_match():
    res = route_model({"required_capabilities": ["audio"]}, MODELS)
    assert res.model is None
    assert res.reason == "no_model_satisfies_policy"


def test_max_cost_excludes():
    res = route_model({"max_cost_per_1k_tokens": 1}, MODELS)
    names = [c.model["name"] for c in res.candidates]
    assert "haiku" in names
    assert "opus" not in names


def test_private_data_excludes_disallowing_models():
    res = route_model({"private_data": True}, MODELS)
    names = [c.model["name"] for c in res.candidates]
    assert "opus" not in names


def test_preferred_capabilities_boosts_score():
    a_score = score_model({"preferred_capabilities": ["tools"]}, MODELS[1])
    b_score = score_model({"preferred_capabilities": ["audio"]}, MODELS[1])
    assert a_score > b_score


def test_supports_truthy_for_unconstrained():
    assert supports({}, MODELS[0]) is True


def test_supports_falsey_for_high_latency():
    res = supports({"max_latency_ms": 100}, MODELS[1])
    assert res is False
