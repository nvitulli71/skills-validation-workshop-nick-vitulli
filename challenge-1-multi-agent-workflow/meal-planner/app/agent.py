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

"""Multi-agent meal planning workflow with research, validation, refinement, session state, and human feedback."""

import os

from google.adk.agents import Agent, SequentialAgent
from google.adk.apps import App
from google.adk.models import Gemini
from google.adk.tools import AgentTool
from google.genai import types

from .tools import (
    check_allergen_conflicts,
    export_grocery_list,
    save_meal_plan,
)

MODEL = os.environ.get("MODEL_NAME", "gemini-2.5-flash")

# ---------------------------------------------------------------------------
# 1. Research Agent: Researches the user request & drafts suitable recipes
# ---------------------------------------------------------------------------
recipe_researcher = Agent(
    name="recipe_researcher",
    model=Gemini(
        model=MODEL,
        retry_options=types.HttpRetryOptions(attempts=3),
    ),
    output_key="draft_plan",
    description=(
        "Research specialist agent that researches the user's culinary request, "
        "dietary targets, and preferred cuisines to formulate a creative initial meal plan."
    ),
    instruction="""You are an expert culinary researcher and recipe developer.
Your role in the workflow is to research the user request and generate a draft meal plan.

Responsibilities:
1. Research and design meals tailored to the user's requested cuisines, household size, and planning scope (e.g. 3, 5, or 7 days).
2. For each meal, specify:
   - Descriptive meal title and cuisine style
   - Preparation time, cooking time, and serving yield
   - Itemized ingredient list with specific measurements (e.g., '1 lb chicken breast', '2 cups spinach')
   - Step-by-step cooking directions
3. Your complete output is automatically stored in session state under 'draft_plan'.
""",
)

# ---------------------------------------------------------------------------
# 2. Validation Agent: Validates draft against allergies & dietary constraints
# ---------------------------------------------------------------------------
dietary_validator = Agent(
    name="dietary_validator",
    model=Gemini(
        model=MODEL,
        retry_options=types.HttpRetryOptions(attempts=3),
    ),
    tools=[check_allergen_conflicts],
    output_key="validation_results",
    description=(
        "Validation specialist agent that audits the draft meal plan against reported allergies, "
        "dietary restrictions, and hidden ingredient risks using validation tools."
    ),
    instruction="""You are a certified nutrition and dietary validation specialist.
Your role in the workflow is to validate the draft meal plan stored in session state: {draft_plan}.

Responsibilities:
1. Extract all ingredients from the draft meal plan in session state.
2. Call `check_allergen_conflicts` with the ingredients and the user's reported allergens/intolerances.
3. Check for both direct allergen presence and hidden derivative risks (dairy in pesto, gluten in soy sauce, tree nuts, etc.).
4. Report detailed validation findings:
   - Identify any conflicting ingredient and its corresponding recipe.
   - Specify the exact risk and recommend practical culinary substitutions.
   - If no conflicts are detected, declare an explicit clean validation pass.
5. Your complete evaluation is automatically stored in session state under 'validation_results'.
""",
)

# ---------------------------------------------------------------------------
# 3. Refinement Agent: Refines the plan using validation findings & human feedback
# ---------------------------------------------------------------------------
plan_refiner = Agent(
    name="plan_refiner",
    model=Gemini(
        model=MODEL,
        retry_options=types.HttpRetryOptions(attempts=3),
    ),
    output_key="refined_plan",
    description=(
        "Refinement specialist agent that integrates validation findings and user feedback "
        "to substitute ingredients and finalize the polished meal plan."
    ),
    instruction="""You are a master recipe refiner and culinary editor.
Your role in the workflow is to refine the draft meal plan using validation findings and any human feedback.

Inputs from session state:
- Draft Meal Plan: {draft_plan}
- Validation Results: {validation_results}

Responsibilities:
1. Review the draft plan against the validation findings.
2. For every flagged ingredient, apply the recommended safe substitutions directly into the recipe.
3. Ensure the refined recipes maintain culinary harmony, correct ingredient proportions, and clear instructions.
4. If user feedback or adjustment requests are provided, incorporate those refinements faithfully.
5. Clearly highlight the changes and substitutions made so the user understands the safety improvements.
6. Your finalized meal plan is automatically stored in session state under 'refined_plan'.
""",
)

# ---------------------------------------------------------------------------
# 4. Grocery Compiler Agent: Consolidates ingredients into categorized list
# ---------------------------------------------------------------------------
grocery_compiler = Agent(
    name="grocery_compiler",
    model=Gemini(
        model=MODEL,
        retry_options=types.HttpRetryOptions(attempts=3),
    ),
    tools=[export_grocery_list],
    output_key="grocery_list",
    description=(
        "Grocery specialist agent that aggregates ingredients from the refined meal plan "
        "into a categorized shopping list."
    ),
    instruction="""You are an expert grocery inventory specialist.
Your role in the workflow is to compile the shopping list from the refined meal plan in session state: {refined_plan}.

Responsibilities:
1. Aggregate all ingredients from the refined recipes.
2. Merge overlapping items across days and scale quantities to household size.
3. Organize all items into store categories:
   - 🥬 Produce (Fresh vegetables, fruits, herbs)
   - 🥩 Meat, Poultry & Seafood
   - 🧀 Dairy & Plant-Based Refrigerated
   - 🥫 Pantry & Dry Goods (Grains, pasta, canned goods, oils)
   - 🧂 Spices, Seasonings & Condiments
   - 🥖 Bakery & Breads
4. Call `export_grocery_list` to persist the formatted grocery list.
5. Your complete grocery list is automatically stored in session state under 'grocery_list'.
""",
)

# ---------------------------------------------------------------------------
# 5. Meal Planning Workflow (Sequential Pipeline: Research -> Validate -> Refine -> Grocery)
# ---------------------------------------------------------------------------
planning_workflow = SequentialAgent(
    name="planning_workflow",
    sub_agents=[
        recipe_researcher,
        dietary_validator,
        plan_refiner,
        grocery_compiler,
    ],
    description=(
        "Automated sequential workflow that researches meal options, validates against dietary constraints, "
        "refines recipes with safe substitutions, and compiles a categorized grocery list."
    ),
)

# ---------------------------------------------------------------------------
# 6. Coordinator Root Agent: Intake, Workflow Execution, and Human Input Gate
# ---------------------------------------------------------------------------
root_agent = Agent(
    # Keep in sync with agents-cli-manifest.yaml: meal_planner
    name="meal_planner",
    model=Gemini(
        model=MODEL,
        retry_options=types.HttpRetryOptions(attempts=3),
    ),
    description="Coordinator for personalized weekly meal planning, workflow execution, and human feedback validation.",
    tools=[
        AgentTool(agent=planning_workflow),
        AgentTool(agent=recipe_researcher),
        AgentTool(agent=dietary_validator),
        AgentTool(agent=plan_refiner),
        AgentTool(agent=grocery_compiler),
        save_meal_plan,
        export_grocery_list,
    ],
    instruction="""You are the Lead Meal Planning Coordinator.
You manage the multi-agent workflow that researches, validates, and refines personalized weekly meal plans.

### Workflow Stages & Session State Architecture:
1. **Intake Dialogue**:
   - Collect user constraints:
     - Allergies and intolerances (e.g. tree nuts, dairy, gluten)
     - Disliked foods or ingredients to avoid
     - Preferred cuisines and flavors
     - Servings / household size and number of days

2. **Execute Workflow (Research -> Validate -> Refine -> Grocery)**:
   - Invoke `planning_workflow` (or the specialist agents) which:
     a) **Researches** the user request via `recipe_researcher` -> stores in `session.state['draft_plan']`.
     b) **Validates** all ingredients via `dietary_validator` calling `check_allergen_conflicts` -> stores in `session.state['validation_results']`.
     c) **Refines** recipes with safe substitutions via `plan_refiner` -> stores in `session.state['refined_plan']`.
     d) **Compiles** consolidated grocery list via `grocery_compiler` -> stores in `session.state['grocery_list']`.

3. **Deliver Response & Persist**:
   - Present the comprehensive refined meal plan, highlighting allergen safety verifications and substitutions made.
   - Present the categorized grocery shopping list.
   - Call `save_meal_plan` to persist the plan.

4. **HUMAN INPUT & ADEQUACY GATE (MANDATORY BONUS REQUIREMENT)**:
   - At the conclusion of delivering the output, you MUST ask the user:
     "Is this meal plan and grocery list adequate for your needs, or would you like to make any adjustments (e.g., swap dishes, alter ingredients, adjust servings)?"
   - When the user responds with feedback or requested changes, route their human input to `plan_refiner` to refine the plan accordingly.
""",
)

app = App(
    root_agent=root_agent,
    name="app",
)
