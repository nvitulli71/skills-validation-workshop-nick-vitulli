import asyncio
import json
import os
import sys
import time
from pathlib import Path

import google.auth
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from shop540_support_agent.agent import app


async def run_single_case(runner: Runner, eval_case: dict) -> dict:
    session_service = runner.session_service
    session = await session_service.create_session(
        app_name=app.name,
        user_id="eval_user",
    )

    prompt_data = eval_case["prompt"]
    user_text = prompt_data["parts"][0]["text"]
    user_message = types.Content(
        role="user",
        parts=[types.Part.from_text(text=user_text)],
    )

    max_retries = 5
    for attempt in range(max_retries):
        try:
            response_parts = []
            async for event in runner.run_async(
                session_id=session.id,
                user_id="eval_user",
                new_message=user_message,
            ):
                if event.content and event.content.parts:
                    for part in event.content.parts:
                        if part.text:
                            response_parts.append({"text": part.text})

            full_text = "".join(p["text"] for p in response_parts if "text" in p)
            return {
                "eval_case_id": eval_case.get("eval_case_id", ""),
                "prompt": prompt_data,
                "responses": [
                    {
                        "response": {
                            "role": "model",
                            "parts": [{"text": full_text}],
                        }
                    }
                ],
            }
        except Exception as e:
            if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                wait_time = (attempt + 1) * 3
                print(f"Rate limited on case {eval_case.get('eval_case_id')}, retrying in {wait_time}s...")
                await asyncio.sleep(wait_time)
            else:
                print(f"Error on case {eval_case.get('eval_case_id')}: {e}")
                raise e

    raise RuntimeError(f"Case {eval_case.get('eval_case_id')} failed after {max_retries} retries.")


async def main():
    if len(sys.argv) < 3:
        print("Usage: python run_eval_generation.py <dataset_path> <output_path>")
        sys.exit(1)

    dataset_path = Path(sys.argv[1])
    output_path = Path(sys.argv[2])

    with open(dataset_path, "r", encoding="utf-8") as f:
        dataset = json.load(f)

    session_service = InMemorySessionService()
    runner = Runner(app=app, session_service=session_service)

    cases = dataset.get("eval_cases", [])
    completed_cases = []

    print(f"Generating traces for {len(cases)} cases...")
    for idx, case in enumerate(cases, 1):
        print(f"[{idx}/{len(cases)}] Processing case: {case.get('eval_case_id')}")
        trace_case = await run_single_case(runner, case)
        completed_cases.append(trace_case)
        await asyncio.sleep(0.5)

    if output_path.parent.exists() and not output_path.parent.is_dir():
        output_path.parent.unlink()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump({"eval_cases": completed_cases}, f, indent=2)

    print(f"Successfully generated {len(completed_cases)} traces to {output_path}")


if __name__ == "__main__":
    asyncio.run(main())
