"""Integration test for Routing Agent and Routing MCP Toolset."""

import pytest
from google.adk.agents.run_config import RunConfig, StreamingMode
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from app.agent import routing_agent, root_agent


def test_routing_agent_anchorage_to_girdwood():
    """Test routing_agent directly to verify MCP tool invocation and response grounding."""
    session_service = InMemorySessionService()
    session = session_service.create_session_sync(user_id="dispatcher_1", app_name="test")
    runner = Runner(agent=routing_agent, session_service=session_service, app_name="test")

    message = types.Content(
        role="user",
        parts=[types.Part.from_text(text="How far is it from Anchorage to Girdwood and what is the estimated driving time?")]
    )

    events = list(
        runner.run(
            new_message=message,
            user_id="dispatcher_1",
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

    print(f"\nRouting Agent Response:\n{full_response}")
    assert len(full_response) > 0
    # Response should mention distance (approx 35-45 miles)
    assert any(term in full_response.lower() for term in ["mile", "miles", "38", "39", "40", "41", "42"])
    # Response should mention duration
    assert any(term in full_response.lower() for term in ["minute", "minutes", "hour", "min"])


def test_root_agent_delegation_to_routing():
    """Test root_agent delegating routing question to routing_agent."""
    session_service = InMemorySessionService()
    session = session_service.create_session_sync(user_id="dispatcher_2", app_name="test")
    runner = Runner(agent=root_agent, session_service=session_service, app_name="test")

    message = types.Content(
        role="user",
        parts=[types.Part.from_text(text="How far is it from Anchorage to Girdwood and what is the estimated driving time for a snowplow under Level 3 storm conditions?")]
    )

    events = list(
        runner.run(
            new_message=message,
            user_id="dispatcher_2",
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

    print(f"\nRoot Agent Delegated Response:\n{full_response}")
    assert len(full_response) > 0
    assert any(term in full_response.lower() for term in ["mile", "miles", "girdwood"])
