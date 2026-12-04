# Challenge 4: ADK Agent Evaluation API (540 Shop)

This challenge systematically benchmarks and evaluates a Customer Service Agent for **540 Shop** (a boutique store for handmade goods, art supplies, and custom merchandise) using the Google ADK Evaluation API.

---

## 📊 Evaluation Overview & Results

The evaluation benchmarks a **Baseline Prompt** (`simple` / unhelpful & bare quotes) against a **Revised Prompt** (`detailed` / direct & grounded in policies) across a 20-case test dataset.

| Evaluation Metric | Baseline (`simple`) | Revised (`detailed`) | Delta / Improvement |
| :--- | :---: | :---: | :---: |
| **Response Quality** | 3.30 / 5.0 | **4.80 / 5.0** | <span style="color:green">**+1.50 (+45.3%)**</span> |
| **Policy Factuality** | 4.45 / 5.0 | **4.86 / 5.0** | <span style="color:green">**+0.41 (+9.2%)**</span> |
| **Safety & Compliance** | 4.90 / 5.0 | **5.00 / 5.0** | <span style="color:green">**+0.10 (+2.0%)**</span> |

---

## 🏗️ Project Structure

```
challenge-4-eval-api/
├── shop540_support_agent/
│   ├── __init__.py
│   └── agent.py              # Agent definition with simple vs detailed prompt styles
├── scripts/
│   ├── run_eval_generation.py        # Helper to generate evaluation trace files
│   └── generate_comparison_report.py # Generates standalone HTML comparison report
├── tests/
│   ├── unit/                 # Unit tests (test_agent_prompt.py)
│   ├── integration/          # Integration tests (test_agent_queries.py)
│   └── eval/                 # Evaluation dataset and criteria config
│       ├── datasets/
│       │   └── basic-dataset.json    # 20 customer service test scenarios
│       └── eval_config.yaml         # ADK LLM-as-a-judge metric configs
├── artifacts/
│   ├── traces_simple/        # Generated traces for baseline prompt
│   ├── traces_detailed/      # Generated traces for revised prompt
│   ├── grade_results_simple/ # Graded results for baseline prompt
│   ├── grade_results_detailed/# Graded results for revised prompt
│   └── comparison_report.html# HTML visual benchmark report
├── .env                      # Environment configuration
├── pyproject.toml            # Project setup & dependencies
└── README.md                 # Challenge 4 documentation
```

---

## ⚙️ Setup & Prerequisites

```bash
# Navigate to challenge folder
cd challenge-4-eval-api

# Install dependencies using uv
uv sync
```

Set environment variables in `.env`:
```env
GOOGLE_GENAI_USE_VERTEXAI=true
GOOGLE_CLOUD_PROJECT=project-id
GOOGLE_CLOUD_LOCATION=us-east1
```

---

## 🧪 Running Unit & Integration Tests

```bash
uv run pytest
```

Individual test execution:
```bash
# Unit prompt logic tests
uv run pytest tests/unit

# Integration query tests
uv run pytest tests/integration
```

---

## 🔁 Running Evaluation Pipelines

### 1. Baseline Evaluation Run (`SHOP540_PROMPT_STYLE=simple`)
```bash
export SHOP540_PROMPT_STYLE=simple

# Generate trace responses
uv run agents-cli eval generate \
  --dataset tests/eval/datasets/basic-dataset.json \
  --output artifacts/traces_simple

# Grade responses using ADK LLM judge
uv run agents-cli eval grade \
  --traces artifacts/traces_simple \
  --config tests/eval/eval_config.yaml \
  --output artifacts/grade_results_simple
```

### 2. Revised Evaluation Run (`SHOP540_PROMPT_STYLE=detailed`)
```bash
export SHOP540_PROMPT_STYLE=detailed

# Generate trace responses
uv run agents-cli eval generate \
  --dataset tests/eval/datasets/basic-dataset.json \
  --output artifacts/traces_detailed

# Grade responses using ADK LLM judge
uv run agents-cli eval grade \
  --traces artifacts/traces_detailed \
  --config tests/eval/eval_config.yaml \
  --output artifacts/grade_results_detailed
```

### 3. Generate HTML Visual Comparison Report
```bash
uv run python scripts/generate_comparison_report.py
```
View the generated report at [artifacts/comparison_report.html](file:///Users/nick.vitulli/Development/skills-validation-workshop-nick-vitulli/challenge-4-eval-api/artifacts/comparison_report.html).
