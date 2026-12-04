import os
import pytest
from shop540_support_agent.agent import (
    DETAILED_INSTRUCTIONS,
    SHOP540_POLICIES,
    SIMPLE_INSTRUCTIONS,
    root_agent,
)


def test_policy_reference_contents():
    """Verify key policy points exist in policy documentation."""
    assert "540 Shop" in SHOP540_POLICIES
    assert "45 days" in SHOP540_POLICIES
    assert "Custom Orders" in SHOP540_POLICIES
    assert "Workshop Tickets" in SHOP540_POLICIES
    assert "Loyalty Program" in SHOP540_POLICIES


def test_simple_vs_detailed_instructions():
    """Verify structure of simple vs detailed instructions."""
    assert "boutique store specializing in handmade goods" in SIMPLE_INSTRUCTIONS
    assert "Restrictions:" in DETAILED_INSTRUCTIONS
    assert "Never ask for sensitive information" in DETAILED_INSTRUCTIONS


def test_agent_initialization():
    """Verify ADK agent root agent configuration."""
    assert root_agent.name == "shop540_customer_service_agent"
    assert root_agent.instruction is not None
