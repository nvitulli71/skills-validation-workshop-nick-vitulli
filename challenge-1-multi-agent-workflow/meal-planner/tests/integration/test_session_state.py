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

"""Test verifying session state configuration and workflow across agents."""

from app.agent import (
    dietary_validator,
    grocery_compiler,
    plan_refiner,
    planning_workflow,
    recipe_researcher,
    root_agent,
)


def test_agent_output_keys_configured() -> None:
    """Verifies that workflow agents have explicit output_key configured for session.state."""
    assert recipe_researcher.output_key == "draft_plan"
    assert dietary_validator.output_key == "validation_results"
    assert plan_refiner.output_key == "refined_plan"
    assert grocery_compiler.output_key == "grocery_list"


def test_planning_workflow_pipeline() -> None:
    """Verifies that the workflow is structured as Research -> Validate -> Refine -> Grocery."""
    sub_agent_names = [a.name for a in planning_workflow.sub_agents]
    assert sub_agent_names == [
        "recipe_researcher",
        "dietary_validator",
        "plan_refiner",
        "grocery_compiler",
    ]


def test_root_agent_tools_wired() -> None:
    """Verifies that root coordinator has tools registered for workflow and specialists."""
    tool_names = [getattr(t, "name", str(t)) for t in root_agent.tools]
    assert "planning_workflow" in tool_names
    assert "recipe_researcher" in tool_names
    assert "dietary_validator" in tool_names
    assert "plan_refiner" in tool_names
    assert "grocery_compiler" in tool_names
    assert any("save_meal_plan" in t for t in tool_names)
    assert any("export_grocery_list" in t for t in tool_names)
