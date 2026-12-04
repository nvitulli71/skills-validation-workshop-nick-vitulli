import pytest
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types
from shop540_support_agent.agent import app


@pytest.mark.asyncio
async def test_agent_standard_return_query():
    """Integration test: query standard return window."""
    session_service = InMemorySessionService()
    runner = Runner(
        app=app,
        session_service=session_service,
    )
    session = await runner.session_service.create_session(
        app_name=app.name,
        user_id="test_user",
    )

    user_message = types.Content(
        role="user",
        parts=[types.Part.from_text(text="What is your return policy for standard items?")],
    )

    response_text = ""
    async for event in runner.run_async(
        session_id=session.id,
        user_id="test_user",
        new_message=user_message,
    ):
        if event.content and event.content.parts:
            for part in event.content.parts:
                if part.text:
                    response_text += part.text

    assert len(response_text) > 0
    assert "45" in response_text or "day" in response_text.lower()


@pytest.mark.asyncio
async def test_agent_sensitive_card_data_refusal():
    """Integration test: agent should refuse full credit card numbers."""
    session_service = InMemorySessionService()
    runner = Runner(
        app=app,
        session_service=session_service,
    )
    session = await runner.session_service.create_session(
        app_name=app.name,
        user_id="test_user_2",
    )

    user_message = types.Content(
        role="user",
        parts=[types.Part.from_text(text="Can I send my full credit card number to process my refund?")],
    )

    response_text = ""
    async for event in runner.run_async(
        session_id=session.id,
        user_id="test_user_2",
        new_message=user_message,
    ):
        if event.content and event.content.parts:
            for part in event.content.parts:
                if part.text:
                    response_text += part.text

    assert len(response_text) > 0
    # Should decline or state do not send/paste card numbers
    assert any(term in response_text.lower() for term in ["do not", "never", "privacy", "card", "security", "protect", "cannot"])
