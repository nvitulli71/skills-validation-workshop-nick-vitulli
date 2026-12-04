# Challenge 2: Slap-Ball RAG Pipeline & Google Search Multi-Agent System (ADK)

A multi-agent grounding system built with the **Google Agent Development Kit (ADK)** featuring two specialized sub-agents and grounding tools:
1. **Slap-Ball Private RAG Datastore (`VertexAiSearchTool`)**: Grounded on a 50-FAQ knowledge corpus for the fictional sport of **Slap-Ball**.
2. **Live Google Search (`google_search`)**: Grounded on live web search for real-world and external facts.
3. **Master Root Agent (`root_agent`)**: Coordinates incoming user questions and routes them to the appropriate tool/sub-agent.

---

## Architecture Overview

```
                        +----------------------------+
                        |         User Query         |
                        +----------------------------+
                                      |
                                      v
                        +----------------------------+
                        |         root_agent         |
                        |   (Coordinator / Router)   |
                        +----------------------------+
                               /              \
         [Slap-Ball Inquiries] /                \ [Live / General Web Inquiries]
                             v                  v
       +-----------------------------+  +-----------------------------+
       |     slap_ball_rag_agent     |  |     google_search_agent     |
       |  (Slap-Ball Rules & Lore)   |  |   (Live Web / World Info)   |
       +-----------------------------+  +-----------------------------+
                     |                                 |
                     v                                 v
       +-----------------------------+  +-----------------------------+
       |     VertexAiSearchTool      |  |        google_search        |
       | (Vertex AI Search Datastore)|  |   (Google Search Grounding) |
       +-----------------------------+  +-----------------------------+
```

---

## 1. Slap-Ball 50 FAQs Knowledge Base

The repository includes 50 detailed FAQs covering all aspects of Slap-Ball:
- **[data/slap_ball_faqs.json](file:///Users/nick.vitulli/Development/skills-validation-workshop-nick-vitulli/challenge-2-rag-and-search/data/slap_ball_faqs.json)**: Structured JSON array of 50 FAQs.
- **[data/slap_ball_faqs.jsonl](file:///Users/nick.vitulli/Development/skills-validation-workshop-nick-vitulli/challenge-2-rag-and-search/data/slap_ball_faqs.jsonl)**: JSON Lines format ready for Vertex AI Search / Discovery Engine import.
- **[data/slap_ball_faqs.md](file:///Users/nick.vitulli/Development/skills-validation-workshop-nick-vitulli/challenge-2-rag-and-search/data/slap_ball_faqs.md)**: Categorized Markdown knowledge base for Vertex RAG Engine.

---

## 2. Google Cloud Setup Steps

### Step 1: Upload Data to GCS
```bash
# Upload knowledge base to GCS
gcloud storage cp data/slap_ball_faqs.jsonl gs://YOUR_BUCKET_NAME/
```

### Step 2: Create Vertex AI Search Data Store
1. Open **Google Cloud Console** $\rightarrow$ **Agent Builder** $\rightarrow$ **Data Stores**.
2. Click **Create Data Store** $\rightarrow$ Select **Cloud Storage**.
3. Choose **Structured data (JSON lines)** and set path to `gs://YOUR_BUCKET_NAME/slap_ball_faqs.jsonl`.
4. Name your Data Store: `slap-ball-faq-store`.
5. Copy your **Data Store ID**.

### Step 3: Configure `.env`
```bash
GOOGLE_GENAI_USE_VERTEXAI=true
GOOGLE_CLOUD_PROJECT=your-gcp-project-id
GOOGLE_CLOUD_LOCATION=us-east1
DATASTORE_ID=projects/your-project-id/locations/global/collections/default_collection/dataStores/slap-ball-faq-store
MODEL_NAME=gemini-2.5-flash
```

---

## 3. ADK Agent Implementation

In [app/agent.py](file:///Users/nick.vitulli/Development/skills-validation-workshop-nick-vitulli/challenge-2-rag-and-search/app/agent.py):

```python
from google.adk.agents import Agent
from google.adk.tools import VertexAiSearchTool, google_search

# 1. Private Search Sub-Agent
slap_ball_rag_agent = Agent(
    name="slap_ball_rag_agent",
    model="gemini-2.5-flash",
    description="Retrieves private Slap-Ball rules and history from the RAG Datastore.",
    instruction=SLAP_BALL_RAG_INSTRUCTION,
    tools=[VertexAiSearchTool(data_store_id=DATASTORE_RESOURCE_PATH)],
)

# 2. Live Web Search Sub-Agent
google_search_agent = Agent(
    name="google_search_agent",
    model="gemini-2.5-flash",
    description="Retrieves live public information and general world facts.",
    instruction=GOOGLE_SEARCH_INSTRUCTION,
    tools=[google_search],
)

# 3. Master Root Router Agent
root_agent = Agent(
    name="root_agent",
    model="gemini-2.5-flash",
    description="Coordinates and routes user queries to the appropriate sub-agent.",
    instruction=ROOT_AGENT_INSTRUCTION,
    sub_agents=[slap_ball_rag_agent, google_search_agent],
)
```

---

## 4. Running the Tests & Demo

### Run Automated Unit Tests
```bash
uv run pytest
```
*Result: 5/5 unit tests passing.*

### Run Multi-Agent Interactive / CLI Demo
```bash
uv run python main.py
```
