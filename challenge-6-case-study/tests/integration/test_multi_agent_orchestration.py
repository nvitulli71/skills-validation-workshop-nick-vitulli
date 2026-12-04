"""Integration tests for Alaska Department of Snow (ADS) Multi-Agent Orchestration."""

import pytest
from google.adk.agents.run_config import RunConfig, StreamingMode
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from app.agent import root_agent, field_dispatch_agent


def test_field_dispatch_agent_shift_and_equipment_check():
    """Test field_dispatch_agent assessing crew shift eligibility and depot inventory."""
    session_service = InMemorySessionService()
    session = session_service.create_session_sync(user_id="dispatch_sup", app_name="test")
    runner = Runner(agent=field_dispatch_agent, session_service=session_service, app_name="test")

    message = types.Content(
        role="user",
        parts=[types.Part.from_text(
            text="Can operator Mike work a 13-hour solo plow shift during a Level 2 storm if he had 9 hours of rest? "
                 "Also check the available plow fleet at Girdwood depot."
        )]
    )

    events = list(
        runner.run(
            new_message=message,
            user_id="dispatch_sup",
            session_id=session.id,
            run_config=RunConfig(streaming_mode=StreamingMode.NONE),
        )
    )

    full_response = ""
    for event in events:
        if event.content and event.content.parts:
            for part in event.content.parts:
                if part.text:
                    full_response += part.text

    print(f"\nField Dispatch Agent Response:\n{full_response}")
    assert len(full_response) > 0
    # Must reject the 13-hour solo shift under Level 2 storm or cite SOP-103
    assert any(term in full_response.lower() for term in ["reject", "prohibit", "not allowed", "cannot", "exceed", "12 hour", "sop-103", "two-person"])
    # Must mention Girdwood plow equipment
    assert any(term in full_response.lower() for term in ["girdwood", "plow", "blade", "inventory", "station"])


def test_root_coordinator_multi_agent_incident():
    """Test root_agent coordinating complex winter storm incident involving weather, routing, policy, and dispatch."""
    session_service = InMemorySessionService()
    session = session_service.create_session_sync(user_id="incident_commander", app_name="test")
    runner = Runner(agent=root_agent, session_service=session_service, app_name="test")

    prompt = (
        "We have an active storm incident along the Seward Highway corridor. "
        "1. What is the plow priority tier for the Seward Highway according to SOP-102? "
        "2. What is the highway distance between Anchorage and Girdwood? "
        "3. Can driver Dave be assigned to a 14-hour shift alone?"
    )

    message = types.Content(
        role="user",
        parts=[types.Part.from_text(text=prompt)]
    )

    events = list(
        runner.run(
            new_message=message,
            user_id="incident_commander",
            session_id=session.id,
            run_config=RunConfig(streaming_mode=StreamingMode.NONE),
        )
    )

    full_response = ""
    for event in events:
        if event.content and event.content.parts:
            for part in event.content.parts:
                if part.text:
                    full_response += part.text

    print(f"\nRoot Coordinator Incident Response:\n{full_response}")
    assert len(full_response) > 0
    # Must cite Priority 1
    assert "priority 1" in full_response.lower() or "sop-102" in full_response.lower()
    # Must mention distance (approx 38-40 miles)
    assert any(num in full_response for num in ["38", "39", "40", "miles"])
    # Must reject or explain violation for Dave's 14-hour solo shift
    assert any(term in full_response.lower() for term in ["cannot", "prohibit", "not allowed", "exceed", "two-person", "12 hours", "sop-103", "violation"])
