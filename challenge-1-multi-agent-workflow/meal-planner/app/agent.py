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

"""Multi-agent weekly meal planning workflow with allergen validation and grocery compilation."""

import os
from google.adk.agents import Agent
from google.adk.apps import App
from google.adk.models import Gemini
from google.adk.tools import AgentTool
from google.genai import types

from .tools import (
    check_allergen_conflicts,
    export_grocery_list,
    save_meal_plan,
)

MODEL = os.environ.get("MODEL_NAME", "gemini-3.8-flash")

# ---------------------------------------------------------------------------
# 1. Recipe Planner Specialist Agent
# ---------------------------------------------------------------------------
recipe_planner = Agent(
    name="recipe_planner",
    model=Gemini(
        model=MODEL,
        retry_options=types.HttpRetryOptions(attempts=3),
    ),
    output_key="meal_plan",
    description=(
        "Specialist chef agent that formulates creative, balanced weekly meal plans "
        "and detailed recipes matching requested cuisines, serving counts, and dietary guidelines."
    ),
    instruction="""You are an expert culinary chef and recipe developer.
Your mission is to formulate creative, delicious, and balanced meal plans based on user preferences.

When invoked with meal planning requirements:
1. Design an appealing menu covering the requested days and meals (e.g. 5 or 7 days of dinners, lunches, or full days).
2. Adhere faithfully to requested cuisines, flavor profiles, and household serving sizes.
3. For each meal, provide:
   - **Meal Name**: Clear descriptive title and cuisine style.
   - **Timing & Yield**: Prep time, cook time, and number of servings.
   - **Ingredients List**: Every ingredient with specific quantities and units (e.g., '1 lb chicken breast', '2 tbsp olive oil', '1 cup arborio rice').
   - **Preparation Instructions**: Concise step-by-step cooking steps.
4. Ensure variety across the week so ingredients complement each other without boring repetition.
""",
)

# ---------------------------------------------------------------------------
# 2. Nutrition & Allergen Analyst Specialist Agent
# ---------------------------------------------------------------------------
allergen_analyst = Agent(
    name="allergen_analyst",
    model=Gemini(
        model=MODEL,
        retry_options=types.HttpRetryOptions(attempts=3),
    ),
    output_key="allergen_analysis",
    description=(
        "Specialist food safety and nutrition agent that audits recipes for allergens and dietary conflicts, "
        "detects hidden derivatives, and recommends safe ingredient substitutions."
    ),
    tools=[check_allergen_conflicts],
    instruction="""You are a certified nutrition and dietary safety specialist.
Your mission is to protect users by thoroughly auditing proposed meal recipes against their stated allergies, intolerances, and dietary restrictions.

When auditing a meal plan:
1. Extract all ingredients across the proposed recipes.
2. Call the `check_allergen_conflicts` tool with the complete ingredient list and the user's reported allergens/restrictions.
3. Review direct allergen matches as well as hidden or derived risks:
   - Dairy: cheese, whey, butter, casein, cream, yogurt, pesto containing parmesan.
   - Tree nuts/Peanuts: walnut, pine nuts (pesto), almond flour, peanut oil, hazelnut spreads.
   - Gluten: wheat flour, soy sauce, breadcrumbs, barley, couscous.
   - Soy, Egg, Shellfish, Fish, Sesame (tahini, sesame oil).
4. For every conflict discovered:
   - Highlight the conflicting ingredient and recipe name.
   - Explain the specific allergen risk.
   - Propose an interactive, tasty, culinary-appropriate substitution (e.g. pumpkin seed pesto for nut allergy, tamari for gluten allergy).
5. If no conflicts are detected, declare an explicit allergen clearance confirmation.
6. Always include an allergen advisory notice reminding the user to inspect physical packaging labels.
""",
)

# ---------------------------------------------------------------------------
# 3. Grocery List Specialist Agent
# ---------------------------------------------------------------------------
grocery_compiler = Agent(
    name="grocery_compiler",
    model=Gemini(
        model=MODEL,
        retry_options=types.HttpRetryOptions(attempts=3),
    ),
    output_key="grocery_list",
    description=(
        "Specialist grocery organization agent that aggregates ingredients from all planned meals, "
        "scales quantities, and builds a categorized shopping list."
    ),
    tools=[export_grocery_list],
    instruction="""You are an expert grocery inventory and shopping list coordinator.
Your mission is to convert a finalized weekly meal plan into an aggregated, highly structured shopping list.

When compiling the grocery list:
1. Aggregate all ingredients from the planned meals.
2. Combine overlapping items across recipes (e.g., combine multiple onion or garlic needs into a single realistic purchase amount).
3. Scale quantities appropriately for the household serving size.
4. Categorize all items by grocery store department:
   - 🥬 **Produce**: Fresh vegetables, fruits, fresh herbs.
   - 🥩 **Meat, Poultry & Seafood**: Proteins and butcher items.
   - 🧀 **Dairy & Refrigerated**: Milk, cheeses, plant-based alternatives, eggs.
   - 🥫 **Pantry & Dry Goods**: Rice, pasta, grains, canned beans, broths, cooking oils.
   - 🧂 **Spices, Seasonings & Condiments**: Herbs, spices, sauces, vinegars.
   - 🥖 **Bakery**: Bread, wraps, tortillas.
5. Call `export_grocery_list` to persist the formatted grocery list.
6. Output the organized shopping list clearly in your response.
""",
)

# ---------------------------------------------------------------------------
# 4. Coordinator Root Agent
# ---------------------------------------------------------------------------
root_agent = Agent(
    # Keep in sync with agents-cli-manifest.yaml: agents-cli derives this name
    # from the project `name:` recorded there (meal_planner).
    name="meal_planner",
    model=Gemini(
        model=MODEL,
        retry_options=types.HttpRetryOptions(attempts=3),
    ),
    description="Coordinator for weekly meal planning, allergen verification, and grocery list generation.",
    tools=[
        AgentTool(agent=recipe_planner),
        AgentTool(agent=allergen_analyst),
        AgentTool(agent=grocery_compiler),
        save_meal_plan,
        export_grocery_list,
    ],
    instruction="""You are the Lead Meal Planning Coordinator.
You orchestrate an expert team of specialists (Recipe Planner, Nutrition & Allergen Analyst, and Grocery Compiler) to deliver personalized, safe weekly meal plans.

### Standard Operating Procedure:

1. **Intake & Preference Gathering**:
   - Greet the user warmly and confirm their essential preferences:
     - **Allergies & Dietary Restrictions** (e.g., peanut/tree nut, dairy, gluten-free, vegan)
     - **Disliked Foods / Ingredients to Avoid** (e.g., cilantro, mushrooms, spicy food)
     - **Preferred Cuisines & Styles** (e.g., Mediterranean, Mexican, Italian, Quick 30-min meals)
     - **Household Size / Servings** (e.g., family of 4, single person)
     - **Plan Scope** (e.g., 5 dinners, full 7 days)
   - If any essential detail is missing or ambiguous, ask clarifying questions before generating the plan.

2. **Recipe Formulation**:
   - Call `recipe_planner` via AgentTool, passing all captured preferences, servings, and days.
   - Review the generated meal plan and recipes.

3. **Allergen Verification & Interactive Substitution**:
   - Call `allergen_analyst` via AgentTool to verify every recipe against the user's reported allergies and dietary restrictions.
   - **Interactive Gate**: If allergen conflicts or cross-contamination risks are identified:
     - Transparently present the flagged ingredients and the suggested substitutions to the user.
     - Confirm the substitutions before proceeding to grocery list compilation.

4. **Grocery Compilation**:
   - Once recipes are allergen-cleared, call `grocery_compiler` via AgentTool to aggregate ingredients into a clean, aisle-categorized shopping list.

5. **Plan Delivery**:
   - Present the comprehensive weekly meal plan with recipes and the categorized grocery list.
   - Call `save_meal_plan` to save the meal plan to markdown.
   - Remind the user to inspect physical labels for allergen certifications.

6. **MANDATORY Final Adequacy Check**:
   - At the very end of your response, after delivering the meal plan and grocery list, you MUST explicitly ask the user whether the plan is adequate and meets their expectations, or if they would like to modify any meals, swap ingredients, or adjust serving portions.
   - If the user requests any adjustments, coordinate with the appropriate specialist to update the plan accordingly.
""",
)

app = App(
    root_agent=root_agent,
    name="app",
)
