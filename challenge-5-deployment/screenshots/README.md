# Screenshots for Challenge 5 Grading

To fulfill the grading submission requirements for Challenge 5, please capture the following three screenshots and place them in this directory:

---

## 1. Vertex AI Agent Platform (Reasoning Engine Deployment)
- **Target File:** `01_agent_platform_deployment.png`
- **Console Link:** [Vertex AI Agent Engine 6911705189426659328](https://console.cloud.google.com/vertex-ai/agents/agent-engines/locations/us-central1/agent-engines/6911705189426659328?project=qwiklabs-gcp-03-2737ef5429d6)
- **Alternative Link:** [Vertex AI Reasoning Engines List](https://console.cloud.google.com/vertex-ai/reasoning-engines?project=qwiklabs-gcp-03-2737ef5429d6)
- **What to Show:** The Reasoning Engine / Agent Engine overview page showing `challenge_5_deployment` deployed with ID `6911705189426659328` in region `us-central1`.

---

## 2. Gemini Enterprise Registered Agent
- **Target File:** `02_gemini_enterprise_agent_registration.png`
- **Console Link:** [Gemini Enterprise App Dashboard](https://console.cloud.google.com/gemini-enterprise/locations/global/engines/caveman-search-app/overview/dashboard?project=qwiklabs-gcp-03-2737ef5429d6)
- **Agent Registry Link:** [Gemini Enterprise Agents List](https://console.cloud.google.com/gen-app-builder/engines/caveman-search-app/assistants/default_assistant/agents?project=qwiklabs-gcp-03-2737ef5429d6)
- **What to Show:** The Gemini Enterprise application (`caveman-search-app`) showing `Caveman Search Agent` listed as an enabled/published agent linked to the Vertex AI Reasoning Engine.

---

## 3. Gemini Enterprise Chat Interaction
- **Target File:** `03_gemini_enterprise_chat_interaction.png`
- **Chat Link:** Open the Gemini Enterprise Web App or Preview Chat in the console for `caveman-search-app`.
- **What to Show:** A conversation where you ask a real-time question (e.g., *"What is the latest score in the Champions League?"* or *"What is the weather in Tokyo right now?"*).
- **Expected Behavior:** The agent searches Google using the `google_search` tool and replies in concise caveman dialect (e.g., *"Me search Google. Weather in Tokyo chilly, 12 degrees. Big clouds."*).
