"""Shared judge utilities with automatic retry and backoff on rate limits."""

import os
import threading
import time
from typing import Type

from google import genai
from google.genai import types
from google.genai.errors import APIError
from pydantic import BaseModel

_local = threading.local()


def get_judge_client() -> genai.Client:
    client = getattr(_local, "client", None)
    if client is None:
        client = _local.client = genai.Client()
    return client


def call_judge_with_retry(
    prompt: str,
    schema: Type[BaseModel],
    max_retries: int = 5,
    initial_delay: float = 2.0,
):
    client = get_judge_client()
    model_name = os.environ.get("MODEL_NAME", "gemini-2.5-flash")
    delay = initial_delay

    for attempt in range(max_retries):
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=types.GenerateContentConfig(
                    temperature=0,
                    response_mime_type="application/json",
                    response_schema=schema,
                ),
            )
            return response.parsed
        except Exception as e:
            if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                if attempt == max_retries - 1:
                    raise
                time.sleep(delay)
                delay *= 2
            else:
                raise
    return None
