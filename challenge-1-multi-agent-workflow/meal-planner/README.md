# Meal Planner - ADK Multi-Agent Workflow

A multi-agent meal planning workflow built with the Google Agent Development Kit (ADK) and `agents-cli`.

## Architecture

This project implements an **Expanded Multi-Agent Suite** with a Coordinator and three dedicated specialist agents:

1. **Lead Meal Planning Coordinator (`meal_planner`)**:
   - Manages conversational intake with the user (allergies, disliked foods, favorite cuisines, servings/household size, planning duration).
   - Coordinates specialist delegation via ADK `AgentTool`s.
   - Manages the interactive allergen substitution gate.
   - **Adequacy Feedback Gate**: Concludes the workflow by explicitly asking the user whether the response is adequate or if adjustments are required.

2. **Recipe Planner Specialist (`recipe_planner`)**:
   - Creates creative, balanced daily breakfast/lunch/dinner menus adhering to cuisines, servings, and dietary profiles.
   - Formulates detailed ingredient lists with measurements and clear cooking instructions.

3. **Nutrition & Allergen Analyst (`allergen_analyst`)**:
   - Audits all recipe ingredients against the user's reported allergies and dietary restrictions.
   - Uses the `check_allergen_conflicts` tool to detect direct allergens and hidden derivatives (e.g., dairy in pesto, gluten in soy sauce).
   - Recommends safe and culinary-appropriate substitutions.

4. **Grocery List Specialist (`grocery_compiler`)**:
   - Aggregates ingredients across all scheduled meals.
   - Consolidates duplicate items and scales quantities to household size.
   - Groups items into standard grocery store aisles (Produce, Meat & Seafood, Dairy, Pantry, Spices, Bakery).

## Project Structure

```text
meal-planner/
├── app/
│   ├── __init__.py
│   ├── agent.py            # Coordinator & specialist agent definitions
│   ├── tools.py            # Allergen checking and file export tools
│   └── fast_api_app.py     # FastAPI application server
├── tests/
│   ├── unit/
│   │   ├── test_tools.py   # Unit tests for tools and allergen logic
│   │   └── test_dummy.py
│   └── integration/
│       ├── test_agent.py   # Streaming integration test
│       └── test_meal_plan_flow.py # End-to-end multi-agent test
├── .env                    # Vertex AI / Gemini API configuration
├── agents-cli-manifest.yaml# Manifest metadata
└── pyproject.toml          # Dependencies and configuration
```

## Running Locally

### 1. Install Dependencies
```bash
agents-cli install
```

### 2. Launch Local ADK Playground
```bash
agents-cli playground
```

### 3. Run Automated Tests
```bash
uv run pytest tests/unit tests/integration/test_agent.py
```
