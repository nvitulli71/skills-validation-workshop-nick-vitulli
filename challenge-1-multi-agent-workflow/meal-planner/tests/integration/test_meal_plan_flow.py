# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Integration test for end-to-end meal planning multi-agent workflow."""

from dotenv import load_dotenv

load_dotenv()

from google.adk.agents.run_config import RunConfig, StreamingMode
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from app.agent import root_agent


def test_meal_plan_generation_and_adequacy_prompt() -> None:
    """Tests that the meal planner processes user dietary inputs and asks for adequacy feedback."""
    session_service = InMemorySessionService()
    session = session_service.create_session_sync(
        user_id="test_user_meal_planner", app_name="meal_planner_app"
    )
    runner = Runner(
        agent=root_agent,
        session_service=session_service,
        app_name="meal_planner_app",
    )

    user_prompt = (
        "Hi! Please plan 3 quick dinners for a family of 2. "
        "We love Italian and Mexican food, but I have a severe tree nut allergy and my partner is lactose intolerant. "
        "Please create the plan, check for allergens, provide substitutions, and create a grocery list."
    )

    message = types.Content(
        role="user", parts=[types.Part.from_text(text=user_prompt)]
    )

    events = list(
        runner.run(
            new_message=message,
            user_id="test_user_meal_planner",
            session_id=session.id,
            run_config=RunConfig(streaming_mode=StreamingMode.SSE),
        )
    )

    assert len(events) > 0, "Expected events from runner"

    # Aggregate all text responses from the coordinator
    full_response = ""
    for event in events:
        if event.content and event.content.parts:
            for part in event.content.parts:
                if part.text:
                    full_response += part.text

    assert len(full_response.strip()) > 0, "Expected non-empty response text"

    # Verify that the coordinator includes recipes or plan details or asks for adequacy feedback
    response_lower = full_response.lower()

    # The agent should either deliver or ask for adequacy / satisfaction / feedback
    has_adequacy_check = any(
        phrase in response_lower
        for phrase in [
            "adequate",
            "satisfy",
            "expectation",
            "adjust",
            "modify",
            "changes",
            "like to change",
            "swap",
            "feedback",
            "how does this sound",
            "would you like",
        ]
    )
    assert has_adequacy_check, (
        f"Expected the coordinator to ask if the response is adequate or if adjustments are needed. Got: {full_response}"
    )
