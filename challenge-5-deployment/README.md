# Challenge 5: ADK Caveman Agent Deployment & Gemini Enterprise Registration

This repository contains the completed **Challenge 5** project (`challenge-5-deployment`) for the *L400 Mission-Ready Agents Skills Validation Workshop*.

The project implements a minimalist Caveman Search Agent using Google's Agent Development Kit (ADK), deploys it to the Vertex AI Agent Platform (Reasoning Engine), and registers it as an agent within Gemini Enterprise.

---

## 1. Project Overview

- **Agent Name:** `challenge_5_deployment` (Display Name: `Caveman Search Agent`)
- **Framework:** Google Agent Development Kit (ADK)
- **Model:** `gemini-2.5-flash`
- **Tool:** Google Search (`google_search` tool from ADK)
- **Persona / Style:** Speaks exclusively in primitive, punchy caveman language. Avoids filler words. Reaches out to Google Search for live information, current events, and facts.

---

## 2. Architecture & Cloud Resources

| Component | Resource ID / Name | Region |
| :--- | :--- | :--- |
| **GCP Project** | `qwiklabs-gcp-03-2737ef5429d6` (Project #`257430005575`) | - |
| **Agent Platform Runtime** | `projects/257430005575/locations/us-central1/reasoningEngines/6911705189426659328` | `us-central1` |
| **Gemini Enterprise Engine** | `projects/257430005575/locations/global/collections/default_collection/engines/caveman-search-app` | `global` |
| **Registered Agent Resource** | `.../engines/caveman-search-app/assistants/default_assistant/agents/15398785846346322252` | `global` |

---

## 3. Repository Structure

```
challenge-5-deployment/
├── app/
│   ├── agent.py               # Caveman agent definition with google_search
│   ├── fast_api_app.py        # FastAPI server with Reasoning Engine & A2A endpoints
│   └── app_utils/             # Reasoning engine adapters and A2A service handlers
├── tests/
│   ├── unit/                  # Unit tests verifying caveman behavior and tools
│   ├── integration/           # Live streaming integration tests
│   └── eval/                  # Quality flywheel evaluation dataset and traces
├── screenshots/               # Submission screenshot placeholders and guide
│   └── README.md
├── agents-cli-manifest.yaml   # Deployment manifest targeting agent_runtime
├── deployment_metadata.json   # Recorded deployment IDs
├── pyproject.toml             # Python dependencies (ADK, FastAPI, google-cloud-aiplatform)
└── README.md
```

---

## 4. Local Development & Verification

### Running Tests
```bash
# Run unit tests
uv run pytest tests/unit

# Run live integration test against Gemini
uv run pytest tests/integration/test_agent_stream.py
```

### Local Interactive Run
```bash
agents-cli run "Who is the President of France?"
```

*Example Output:*
```text
Caveman: Me check. Google say Emmanuel Macron President of France. Strong leader.
```

### Running Evaluation Flywheel
```bash
# Run traces against eval dataset
agents-cli eval run --dataset tests/eval/datasets/basic-dataset.json
```

---

## 5. Deployment & Registration Workflow

### Step 1: Deploy to Vertex AI Agent Platform
```bash
agents-cli deploy
```
Deployed as a Reasoning Engine in `us-central1`.
- **Reasoning Engine ID:** `projects/257430005575/locations/us-central1/reasoningEngines/6911705189426659328`

### Step 2: Publish to Gemini Enterprise
```bash
agents-cli publish gemini-enterprise \
  --registration-type adk \
  --agent-runtime-id "projects/257430005575/locations/us-central1/reasoningEngines/6911705189426659328" \
  --gemini-enterprise-app-id "projects/257430005575/locations/global/collections/default_collection/engines/caveman-search-app" \
  --display-name "Caveman Search Agent" \
  --description "Super simple caveman search agent that uses Google Search to answer queries." \
  --tool-description "Searches Google for current facts, weather, and information."
```

---

## 6. Console Links & Screenshots for Grading

See [screenshots/README.md](screenshots/README.md) for full instructions on capturing the submission screenshots:

1. **Vertex AI Agent Engine Console:**  
   [Open Vertex AI Reasoning Engine in Console](https://console.cloud.google.com/vertex-ai/agents/agent-engines/locations/us-central1/agent-engines/6911705189426659328?project=qwiklabs-gcp-03-2737ef5429d6)

2. **Gemini Enterprise Agent Registry:**  
   [Open Gemini Enterprise App in Console](https://console.cloud.google.com/gemini-enterprise/locations/global/engines/caveman-search-app/overview/dashboard?project=qwiklabs-gcp-03-2737ef5429d6)

3. **Gemini Enterprise Chat:**  
   Interact with the Caveman Search Agent in the web chat app to capture search grounding and caveman response style.
