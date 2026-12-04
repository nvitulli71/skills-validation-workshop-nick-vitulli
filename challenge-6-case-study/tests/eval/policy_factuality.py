"""Local LLM-as-judge for `policy_factuality` (see eval_config.yaml)."""

import os
import threading
import time
from google import genai
from google.genai import types
from pydantic import BaseModel

_local = threading.local()


class _Verdict(BaseModel):
    score: int  # 1-5
    explanation: str


def _client() -> genai.Client:
    client = getattr(_local, "client", None)
    if client is None:
        client = _local.client = genai.Client()
    return client


def _call_judge(prompt: str):
    client = _client()
    model_name = os.environ.get("MODEL_NAME", "gemini-2.5-flash")
    delay = 2.0
    for attempt in range(5):
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0,
                    response_mime_type="application/json",
                    response_schema=_Verdict,
                ),
            )
            return response.parsed
        except Exception as e:
            if ("429" in str(e) or "RESOURCE_EXHAUSTED" in str(e)) and attempt < 4:
                time.sleep(delay)
                delay *= 2
            else:
                raise
    return None


def evaluate(instance):
    reference = instance.get("reference")
    rubric = (
        "Grade the agent's response on a 1-5 scale for ADS policy factuality and SOP citation accuracy: "
        "5 = Cites official ADS SOP numbers (e.g. SOP-101, SOP-103) and exact thresholds (e.g. 12h limit, 0°F chemical ban, Priority 1 routes); "
        "3 = Factual concepts correct but missing specific citations; "
        "1 = Hallucinates non-existent SOPs, wrong numbers, or incorrect policy thresholds."
    )
    prompt = (
        f"You are an expert ADS Policy Auditor.\n{rubric}\n\n"
        f"User Prompt: {instance.get('prompt', '')}\n"
        f"Agent Response: {instance.get('response', '')}\n"
    )
    if reference:
        prompt += f"Official Policy Truth: {reference}\n"

    try:
        verdict = _call_judge(prompt)
        if verdict is None:
            return {"score": 0, "explanation": "No verdict returned"}
        return {"score": max(1, min(5, verdict.score)), "explanation": verdict.explanation}
    except Exception as e:
        return {"score": 0, "explanation": f"Evaluation error: {str(e)}"}
