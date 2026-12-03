# Meal Planner - ADK Multi-Agent Workflow

A multi-agent meal planning workflow built with the Google Agent Development Kit (ADK) and `agents-cli`.

## Requirements Coverage

| Requirement | Implementation |
| :--- | :--- |
| **1. Multi-agent system** | Orchestrated by Coordinator agent (`meal_planner`) with specialized agents: `recipe_researcher`, `dietary_validator`, `plan_refiner`, and `grocery_compiler`. |
| **2. Workflow to research, validate, and refine** | Explicit sequential workflow pipeline (`planning_workflow`):<br>1. **Research**: Researches cuisines, servings, and drafts initial meals.<br>2. **Validate**: Validates ingredients against reported allergens and dietary restrictions using `check_allergen_conflicts`.<br>3. **Refine**: Resolves conflicts with safe culinary substitutions and refines recipes.<br>4. **Grocery**: Consolidates ingredients into an aisle-categorized shopping list. |
| **3. Pass data using session state** | Inter-agent communication is fully decoupled via `session.state`:<br>• `recipe_researcher` → `output_key="draft_plan"`<br>• `dietary_validator` → reads `{draft_plan}`, writes `output_key="validation_results"`<br>• `plan_refiner` → reads `{draft_plan}` & `{validation_results}`, writes `output_key="refined_plan"`<br>• `grocery_compiler` → reads `{refined_plan}`, writes `output_key="grocery_list"`<br>• Tools read/write state using `ToolContext`. |
| **4. Bonus: Human input / adequacy check** | The Coordinator concludes every response with an explicit **Human Input & Adequacy Gate**: asks whether the plan meets expectations or if adjustments are desired, routing human feedback to `plan_refiner`. |

## Project Structure

```text
meal-planner/
├── app/
│   ├── __init__.py
│   ├── agent.py            # Workflow, Coordinator, and specialist agent definitions
│   ├── tools.py            # Allergen checking and file export tools with ToolContext
│   └── fast_api_app.py     # FastAPI application server
├── tests/
│   ├── unit/
│   │   ├── test_tools.py   # Unit tests for tools and allergen logic
│   │   └── test_dummy.py
│   └── integration/
│       ├── test_agent.py   # Streaming integration test
│       ├── test_meal_plan_flow.py  # End-to-end multi-agent test
│       └── test_session_state.py   # State and workflow verification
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
uv run pytest tests/unit tests/integration/test_session_state.py
```
