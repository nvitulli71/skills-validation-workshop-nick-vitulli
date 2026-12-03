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

"""Test verifying session state configuration and keys across agents."""

from app.agent import (
    allergen_analyst,
    grocery_compiler,
    recipe_planner,
    root_agent,
)


def test_agent_output_keys_configured() -> None:
    """Verifies that specialist agents have explicit output_key configured for session.state."""
    assert recipe_planner.output_key == "meal_plan"
    assert allergen_analyst.output_key == "allergen_analysis"
    assert grocery_compiler.output_key == "grocery_list"


def test_root_agent_tools_wired() -> None:
    """Verifies that root coordinator has tools registered for each specialist."""
    tool_names = [getattr(t, "name", str(t)) for t in root_agent.tools]
    assert "recipe_planner" in tool_names
    assert "allergen_analyst" in tool_names
    assert "grocery_compiler" in tool_names
    assert any("save_meal_plan" in t for t in tool_names)
    assert any("export_grocery_list" in t for t in tool_names)
