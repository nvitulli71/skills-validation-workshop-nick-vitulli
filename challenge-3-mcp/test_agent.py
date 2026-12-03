# test_agent.py
"""Test script for Challenge 3 MCP Multi-Agent System."""

import asyncio
from dotenv import load_dotenv

load_dotenv()

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types
from app.agent import root_agent

async def main():
    session_service = InMemorySessionService()
    runner = Runner(
        agent=root_agent,
        session_service=session_service,
        app_name="challenge-3-mcp-test",
    )

    session_id = "test_session_1"
    await session_service.create_session(
        session_id=session_id,
        app_name="challenge-3-mcp-test",
        user_id="test_user",
    )

    prompts = [
        "Please record a place I visited: New York City, latitude 40.7128, longitude -74.0060, visited on 2026-05-15, reason: Tech Conference.",
        "Please record another place I visited: Boston, latitude 42.3601, longitude -71.0589, visited on 2026-08-20, reason: Family Vacation.",
        "Show me all the places I have visited so far.",
        "What is the distance between New York City and Boston based on my visited places?"
    ]

    for i, prompt in enumerate(prompts, start=1):
        print(f"\n==========================================")
        print(f"TURN {i}: {prompt}")
        print(f"==========================================")
        
        user_content = types.Content(
            role="user",
            parts=[types.Part.from_text(text=prompt)],
        )

        response_text = ""
        async for event in runner.run_async(
            user_id="test_user",
            session_id=session_id,
            new_message=user_content,
        ):
            if event.content and event.content.parts:
                for part in event.content.parts:
                    if part.text:
                        response_text += part.text

        print(f"\n[AGENT RESPONSE]:\n{response_text}")

if __name__ == "__main__":
    asyncio.run(main())
