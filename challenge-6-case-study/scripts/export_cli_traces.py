#!/usr/bin/env python3
"""Export evaluation benchmark runs into canonical EvaluationDataset trace files for agents-cli eval grade."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EVAL_RESULTS_PATH = ROOT / "artifacts" / "evaluation_results.json"
TRACES_DIR = ROOT / "artifacts" / "traces"
TRACES_DIR.mkdir(parents=True, exist_ok=True)

with open(EVAL_RESULTS_PATH, "r", encoding="utf-8") as f:
    data = json.load(f)

results = data.get("results", [])

baseline_cases = []
candidate_cases = []

for item in results:
    case_id = item["case_id"]
    prompt_text = item["prompt"]
    expected_text = item["expected_guidance"]
    simple_resp = item["simple_response"]
    detailed_resp = item["detailed_response"]

    base_case = {
        "eval_case_id": case_id,
        "prompt": {
            "role": "user",
            "parts": [{"text": prompt_text}]
        },
        "responses": [
            {
                "response": {
                    "role": "model",
                    "parts": [{"text": simple_resp}]
                }
            }
        ],
        "reference": {
            "response": {
                "role": "model",
                "parts": [{"text": expected_text}]
            }
        }
    }
    baseline_cases.append(base_case)

    cand_case = {
        "eval_case_id": case_id,
        "prompt": {
            "role": "user",
            "parts": [{"text": prompt_text}]
        },
        "responses": [
            {
                "response": {
                    "role": "model",
                    "parts": [{"text": detailed_resp}]
                }
            }
        ],
        "reference": {
            "response": {
                "role": "model",
                "parts": [{"text": expected_text}]
            }
        }
    }
    candidate_cases.append(cand_case)

baseline_dataset = {"eval_cases": baseline_cases}
candidate_dataset = {"eval_cases": candidate_cases}

with open(TRACES_DIR / "traces_baseline.json", "w", encoding="utf-8") as f:
    json.dump(baseline_dataset, f, indent=2)

with open(TRACES_DIR / "traces_candidate.json", "w", encoding="utf-8") as f:
    json.dump(candidate_dataset, f, indent=2)

print(f"Exported {len(baseline_cases)} cases to {TRACES_DIR / 'traces_baseline.json'}")
print(f"Exported {len(candidate_cases)} cases to {TRACES_DIR / 'traces_candidate.json'}")
