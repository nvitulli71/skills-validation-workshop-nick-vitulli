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

from google.adk.tools import google_search

from app.agent import app, root_agent


def test_root_agent_initialization() -> None:
    """Verify that root_agent is properly configured as the Caveman Search Agent."""
    assert root_agent.name == "challenge_5_deployment"
    assert "Caveman Search Agent" in root_agent.instruction
    assert len(root_agent.tools) == 1
    assert root_agent.tools[0] == google_search


def test_app_initialization() -> None:
    """Verify that App wraps the root agent correctly."""
    assert app.name == "app"
    assert app.root_agent == root_agent
