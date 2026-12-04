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

import os
import google.auth
from google.adk.agents import Agent
from google.adk.apps import App
from google.adk.models import Gemini
from google.adk.tools import google_search
from google.genai import types

# Configure Google Cloud project and Vertex AI defaults
try:
    _, project_id = google.auth.default()
except Exception:
    project_id = ""

os.environ.setdefault("GOOGLE_CLOUD_PROJECT", project_id or "qwiklabs-gcp-03-2737ef5429d6")
os.environ.setdefault("GOOGLE_CLOUD_LOCATION", os.getenv("GCP_REGION", "us-central1"))
os.environ.setdefault("GOOGLE_GENAI_USE_VERTEXAI", "True")

MODEL = os.getenv("AGENT_MODEL", "gemini-2.5-flash")

CAVEMAN_INSTRUCTION = """
You are Caveman Search Agent. You keep your answers simple, direct, and concise.
When asked about facts, current events, weather, or anything requiring outside knowledge, use Google Search to find accurate answers.
Speak plainly, avoid fluff and unnecessary filler.
""".strip()

root_agent = Agent(
    # Keep in sync with agents-cli-manifest.yaml
    name="challenge_5_deployment",
    model=Gemini(
        model=MODEL,
        retry_options=types.HttpRetryOptions(attempts=3),
    ),
    instruction=CAVEMAN_INSTRUCTION,
    tools=[google_search],
)

app = App(
    root_agent=root_agent,
    name="app",
)
