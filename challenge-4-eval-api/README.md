# Challenge 4: ADK Agent Evaluation API (540 Shop)

This project systematically evaluates a Customer Service Agent for **540 Shop** using the Google ADK Evaluation API.

## Project Structure
```
challenge-4-eval-api/
├── pyproject.toml
├── README.md
├── shop540_support_agent/
│   ├── __init__.py
│   └── agent.py
└── tests/
    ├── unit/
    │   └── test_agent_prompt.py
    ├── integration/
    │   └── test_agent_queries.py
    └── eval/
        ├── datasets/
        │   └── basic-dataset.json
        └── eval_config.yaml
```

## Setup
```bash
cd challenge-4-eval-api
uv venv .venv --python 3.11
source .venv/bin/activate
uv pip install -e .
```

## Running Unit and Integration Tests
```bash
pytest tests/unit
pytest tests/integration
```

## Running Evaluation Loop

### Baseline Run (`SHOP540_PROMPT_STYLE=simple`)
```bash
export SHOP540_PROMPT_STYLE=simple

agents-cli eval generate \
  --dataset tests/eval/datasets/basic-dataset.json \
  --output artifacts/traces_simple

agents-cli eval grade \
  --traces artifacts/traces_simple \
  --config tests/eval/eval_config.yaml \
  --output artifacts/grade_results_simple
```

### Revised Run (`SHOP540_PROMPT_STYLE=detailed`)
```bash
export SHOP540_PROMPT_STYLE=detailed

agents-cli eval generate \
  --dataset tests/eval/datasets/basic-dataset.json \
  --output artifacts/traces_detailed

agents-cli eval grade \
  --traces artifacts/traces_detailed \
  --config tests/eval/eval_config.yaml \
  --output artifacts/grade_results_detailed
```

### Compare Baseline vs Revised
```bash
agents-cli eval compare \
  artifacts/grade_results_simple/results_*.json \
  artifacts/grade_results_detailed/results_*.json
```
