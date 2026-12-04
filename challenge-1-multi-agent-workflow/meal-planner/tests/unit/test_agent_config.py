import pytest
from app.agent import (
    recipe_researcher,
    dietary_validator,
    plan_refiner,
    grocery_compiler,
    planning_workflow,
    root_agent,
)

def test_agent_output_keys():
    """Verify that each specialized sub-agent has the correct output_key configured."""
    assert recipe_researcher.output_key == "draft_plan"
    assert dietary_validator.output_key == "validation_results"
    assert plan_refiner.output_key == "refined_plan"
    assert grocery_compiler.output_key == "grocery_list"

def test_workflow_sub_agents():
    """Verify that the sequential workflow is composed of the correct sub-agents."""
    sub_agent_names = [agent.name for agent in planning_workflow.sub_agents]
    assert sub_agent_names == [
        "recipe_researcher",
        "dietary_validator",
        "plan_refiner",
        "grocery_compiler",
    ]

def test_root_agent_tools():
    """Verify that root_agent has access to the expected tools and agents."""
    tool_names = [
        getattr(tool, "name", getattr(tool, "__name__", str(tool))) 
        for tool in root_agent.tools
    ]
    # Check that the sub-agents and tools are present in root_agent
    expected_tools = [
        "planning_workflow",
        "recipe_researcher",
        "dietary_validator",
        "plan_refiner",
        "grocery_compiler",
        "save_meal_plan",
        "export_grocery_list"
    ]
    for expected in expected_tools:
        assert expected in tool_names
