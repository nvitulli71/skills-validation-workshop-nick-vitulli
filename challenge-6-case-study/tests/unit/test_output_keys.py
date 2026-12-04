"""Tests to verify agent output_key configurations for state sharing."""

import pytest
from app.agent import (
    road_status_agent,
    routing_agent,
    policy_rag_agent,
    field_dispatch_agent,
    search_agent,
)


def test_agent_output_keys_defined():
    """Verify each specialized sub-agent has an explicit output_key configured."""
    assert road_status_agent.output_key == "road_weather_data"
    assert routing_agent.output_key == "corridor_routing_data"
    assert policy_rag_agent.output_key == "ads_policy_findings"
    assert field_dispatch_agent.output_key == "dispatch_orders_data"
    assert search_agent.output_key == "external_intelligence_data"
