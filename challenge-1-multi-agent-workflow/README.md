# Challenge 1: Multi-Agent Meal Planning Workflow

A multi-agent culinary planning workflow built using the Google Agent Development Kit (ADK) and `agents-cli`.

---

## Architecture & Workflow Overview

The system employs a coordinator pattern where the primary `meal_planner` agent orchestrates a sequential execution pipeline (`planning_workflow`) across specialized sub-agents, passing context seamlessly via `session.state`.

```
                    ┌────────────────────────┐
                    │  meal_planner          │ (Coordinator)
                    │  (Human Adequacy Gate) │
                    └───────────┬────────────┘
                                │
        ┌───────────────────────┼───────────────────────┐
        ▼                       ▼                       ▼
┌──────────────────┐    ┌──────────────────┐    ┌──────────────────┐
│ recipe_researcher│───►│ dietary_validator│───►│   plan_refiner   │
│ (draft_plan)     │    │ (validation_res) │    │  (refined_plan)  │
└──────────────────┘    └──────────────────┘    └────────┬─────────┘
                                                         │
                                                         ▼
                                                ┌──────────────────┐
                                                │ grocery_compiler │
                                                │  (grocery_list)  │
                                                └──────────────────┘
```

### Specialized Agents & Session State Data Flow

| Agent | Output Key (`session.state`) | Role & Tool Integration |
| :--- | :--- | :--- |
| **`meal_planner`** | (Final Synthesis) | Root coordinator: handles intake, invokes the sequential sub-agent pipeline, conducts the human adequacy gate, and saves plans using `save_meal_plan`. |
| **`recipe_researcher`** | `draft_plan` | Researches cuisine styles, serving sizes, and formulates initial recipes and ingredient lists. |
| **`dietary_validator`** | `validation_results` | Scans `draft_plan` against stated allergen constraints and dietary restrictions using `check_allergen_conflicts`. |
| **`plan_refiner`** | `refined_plan` | Ingests `draft_plan` and `validation_results` to substitute conflicting ingredients and polish recipe instructions. |
| **`grocery_compiler`** | `grocery_list` | Ingests `refined_plan` to consolidate ingredients into an aisle-categorized shopping list via `export_grocery_list`. |

---

## Key Features & Requirements

- **Multi-Agent System:** 4 specialized agents coordinated by a primary root agent.
- **Sequential Pipeline:** Research → Validation → Refinement → Grocery List Compilation.
- **Session State Communication:** Decoupled data sharing across sub-agents using `output_key` state persistence and `ToolContext`.
- **Human-in-the-Loop Adequacy Gate:** Prompts the user after plan generation to confirm suitability and route iterative adjustments to `plan_refiner`.

---

## Project Structure

```text
challenge-1-multi-agent-workflow/
├── README.md                   # Challenge overview and architecture documentation
├── screenshots/                # Verification screenshots from local playground runs
└── meal-planner/
    ├── app/
    │   ├── __init__.py
    │   ├── agent.py            # Workflow, Coordinator, and Sub-Agent definitions
    │   ├── tools.py            # Allergen validation, export, and state tools
    │   ├── fast_api_app.py     # FastAPI application server
    │   └── app_utils/          # A2A and service utilities
    ├── tests/
    │   ├── unit/
    │   │   ├── test_tools.py   # Tool execution and allergen checking unit tests
    │   │   └── test_dummy.py
    │   └── integration/
    │       ├── test_agent.py          # Streaming execution integration tests
    │       ├── test_meal_plan_flow.py # End-to-end multi-agent orchestration tests
    │       ├── test_server_e2e.py     # FastAPI SSE & A2A endpoints tests
    │       └── test_session_state.py  # Session state propagation tests
    ├── pyproject.toml          # Python package and dependency configuration
    ├── agents-cli-manifest.yaml# Manifest metadata
    └── .env.example            # Environment configuration template
```

---

## Running and Testing

### 1. Install Dependencies
```bash
cd meal-planner
uv sync
```

### 2. Run Automated Test Suite
```bash
uv run pytest
```
*Result: 13/13 unit and integration tests passing.*

### 3. Launch the Local Playground
```bash
agents-cli playground
```
