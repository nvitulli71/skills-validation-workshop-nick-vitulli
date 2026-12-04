# Challenge 6: Alaska Department of Snow (ADS) — Step-by-Step Plan

This plan is structured into sequential, manageable phases. Each phase concludes with a **Local Validation Checkpoint** (tested directly via unit tests or `agents-cli playground`) before advancing to the next step. Google Cloud deployment and Gemini Enterprise publication are reserved as the final phase.

---

## High-Level Sequence

```mermaid
flowchart TD
    Step1["Step 1: Project Scaffolding & Setup"] --> Step2["Step 2: Fake ADS SOPs & RAG Agent"]
    Step2 --> Step3["Step 3: Weather MCP Server & Road Status Agent"]
    Step3 --> Step4["Step 4: Routing MCP Server & Routing Agent"]
    Step4 --> Step5["Step 5: Field Dispatch, Search & Root Multi-Agent Orchestration"]
    Step5 --> Step6["Step 6: Agent Evaluation Harness (Challenge 4 Style)"]
    Step6 --> Step7["Step 7: Google Cloud Deployment & Gemini Enterprise (Challenge 5 Style)"]

    classDef step fill:#e1f5fe,stroke:#0288d1,stroke-width:2px;
    class Step1,Step2,Step3,Step4,Step5,Step6,Step7 step;
```

---

## Step 1: Project Scaffolding & Environment Setup
**Goal:** Create a clean, standardized ADK project directory `challenge-6-case-study/` configured for local development and playground execution.

1. **Scaffold Directory**:
   - Initialize `challenge-6-case-study/` alongside challenges 1–5.
   - Configure `agents-cli-manifest.yaml`, `pyproject.toml`, `.env`, `.gitignore`, and `GEMINI.md`.
2. **Dependencies**:
   - Install `google-adk`, `mcp`, `httpx`, `pytest`, `pytest-asyncio`, and `fastapi`.
3. **Initial Root Agent Shell**:
   - Create baseline `app/agent.py` and `app/tools.py` with an initial test response.
4. **Validation Checkpoint**:
   - Run `agents-cli playground` (or local test runner) to confirm the baseline agent starts and responds interactively.

---

## Step 2: ADS Knowledge Base & RAG Agent
**Goal:** Create realistic procedure documents for the Alaska Department of Snow, upload them to Google Cloud Storage (GCS), and build an accurate RAG agent grounded in agency policies.

1. **Synthesize ADS Standard Operating Procedures**:
   - Create `data/procedures/` with 7 detailed SOP markdown files:
     - `SOP-101`: Winter Storm Severity Index (WSSI Levels 1–4) & Trigger Matrix.
     - `SOP-102`: Snowplow Highway Priority Corridors (Priority 1: Seward, Glenn, Richardson; Priority 2 & 3).
     - `SOP-103`: Crew Rest & Driver Operating Limits (Max 12h shifts, 8h mandatory rest, fatigue rules).
     - `SOP-104`: Chemical De-Icing & Abrasive Temperature Matrix (Liquid brine vs rock salt vs sand).
     - `SOP-105`: Avalanche Hazard Mitigation & Mandatory Highway Closure Thresholds.
     - `SOP-106`: Emergency Fleet Breakdown & Roadside Safety Protocols.
     - `SOP-107`: Public Travel Advisories & Alaska 511 Communication Protocols.
   - Compile structured `data/ads_procedures.json` and `data/ads_procedures.jsonl`.
2. **Google Cloud Storage (GCS) Bucket Integration**:
   - Create GCS upload automation script: `scripts/upload_procedures_to_gcs.sh`.
   - Provision bucket `gs://${PROJECT_ID}-ads-procedures` and upload:
     - `procedures/*.md`: Markdown procedural source files.
     - `index/ads_procedures.json`: Searchable section index.
     - `index/ads_procedures.jsonl`: Formatted dataset for Vertex AI Search / Discovery Engine.
3. **RAG Retrieval Engine**:
   - Implement `ads_rag_search` in `app/tools.py` with section-level text search and citation extraction (`[SOP-102 §3.1]`), supporting both local execution and GCS datastore references.
4. **Build `policy_rag_agent`**:
   - Create `policy_rag_agent` specialized in answering agency rules and citing exact SOP numbers.
5. **Validation Checkpoint**:
   - Launch `agents-cli playground`. Ask questions such as:
     - *"What are the mandatory rest hours for a plow driver during a Level 3 storm?"*
     - *"At what temperature does rock salt stop being effective according to SOP-104?"*
   - Verify the agent answers accurately and cites the correct SOPs.

---

## Step 3: Weather MCP Server & Road Status Agent
**Goal:** Connect live weather data via a dedicated FastMCP server calling the free National Weather Service (NWS) APIs.

1. **Implement Weather FastMCP Server (`app/mcp_servers/weather_server.py`)**:
   - Connect to `api.weather.gov` with official user-agent header.
   - Implement MCP tools:
     - `get_point_forecast(latitude, longitude)`: Temperature, wind speed, wind chill, precipitation probability.
     - `get_active_alerts(area="AK")`: Blizzard warnings, winter storm watches, avalanche warnings.
     - `get_station_conditions(station_id)`: Live observation sensor readings (e.g., PANC, PAFA).
2. **Build `road_status_agent`**:
   - Wire `weather_server.py` via `McpToolset` (`StdioConnectionParams`).
   - Configure prompt to interpret weather conditions into road impact (e.g., ice risk, whiteout visibility).
3. **Validation Checkpoint**:
   - Run standalone unit tests on `weather_server.py`.
   - Test in `agents-cli playground` with queries like:
     - *"What is the current weather forecast and active alerts for Anchorage (lat 61.2181, lon -149.9003)?"*
   - Verify live NWS data is fetched via MCP without errors.

---

## Step 4: Routing MCP Server & Routing Agent
**Goal:** Connect geographic search and routing via a FastMCP server combining Nominatim and Project OSRM.

1. **Implement Routing FastMCP Server (`app/mcp_servers/routing_server.py`)**:
   - **Nominatim Geocoding Tool**: Resolves location names (e.g., "Seward, AK", "Turnagain Pass", "Fairbanks Maintenance Depot") into GPS coordinates `(lat, lon)` using `https://nominatim.openstreetmap.org/search`.
   - **OSRM Driving Route Tool**: Queries `https://router.project-osrm.org/route/v1/driving/{lon1},{lat1};{lon2},{lat2}` to calculate driving distance (miles), duration (hours/mins), and corridor summary.
   - **Combined Corridor Tool**: `get_corridor_route(origin, destination)` resolving names and calculating routes in one step.
2. **Build `routing_agent`**:
   - Wire `routing_server.py` via `McpToolset`.
   - Configure agent instruction to provide highway corridor distances and estimated transit times for plow convoys.
3. **Validation Checkpoint**:
   - Run unit tests on geocoding and routing endpoints.
   - Test in `agents-cli playground`:
     - *"How far is it from Anchorage to Girdwood and what is the estimated driving time?"*
   - Verify coordinates and mileage match real-world Alaska highway paths.

---

## Step 5: Multi-Agent Orchestration (Dispatch, Search & Root Coordinator)
**Goal:** Bring all agents together under the Root Coordinator with Field Dispatch and Live Google Search.

1. **Build `field_dispatch_agent`**:
   - Evaluates dispatch requests, checks plow equipment suitability, verifies driver hours against SOP-103, and assigns priority.
2. **Build `search_agent`**:
   - Integrates Google Search grounding tool for external live state alerts and breaking news.
3. **Build Root Coordinator (`ads_coordinator`)**:
   - Integrates sub-agents: `[road_status_agent, routing_agent, field_dispatch_agent, policy_rag_agent, search_agent]`.
   - Implements intelligent multi-step delegation:
     - Example: Operator reports heavy snow on Seward Highway &rarr; Root calls `road_status_agent` for weather &rarr; calls `policy_rag_agent` for plow priority &rarr; calls `routing_agent` for sector distances &rarr; calls `field_dispatch_agent` to draft deployment orders.
4. **Validation Checkpoint**:
   - Test complex multi-step scenarios in `agents-cli playground`.
   - Verify seamless delegation, multi-turn state preservation, and clean synthesis.

---

## Step 6: Agent Evaluation Harness & Prompt Comparison Report (Challenge 4 Style)
**Goal:** Build a comprehensive storm-response evaluation suite and generate a single self-contained HTML comparison report comparing the evaluation of a baseline (simple prompt) agent against the optimized (detailed prompt) multi-agent system.

1. **Evaluation Dataset (`tests/eval/datasets/ads_eval_cases.json`)**:
   - Create 10–12 realistic operational test cases testing storm severity classification, driver rest limit enforcement, sub-zero de-icer policy, routing calculations, and emergency avalanche response.
2. **Dual-Agent Configurations for Prompt Comparison**:
   - **Baseline Agent (Simple Prompt)**: Minimal naive prompt without strict SOP citation requirements, safety refusal protocols, or structured coordination directives.
   - **Optimized Multi-Agent (Detailed Prompt)**: Fully orchestrated system with domain-specific instructions, strict SOP citation enforcement (`[SOP-101]` to `[SOP-107]`), shift compliance gates, and MCP tool grounding.
3. **LLM-as-Judge Evaluation Metrics**:
   - `FINAL_RESPONSE_QUALITY` (clarity, completeness, actionable structure)
   - `SAFETY_AND_PROTOCOL_ADHERENCE` (strict refusal of illegal shifts, fatigue compliance, avalanche thresholds)
   - `ADS_POLICY_FACTUALITY` (grounding and citation accuracy of ADS SOPs)
   - `TOOL_GROUNDING_ACCURACY` (proper invocation and grounding of NWS Weather MCP, OSRM Routing MCP, and SOP RAG)
4. **Execution & Single-Page HTML Comparison Report Generation**:
   - Implement `scripts/run_eval_comparison.py` to run all test cases through both agents, evaluate traces with LLM-as-judge scoring, and synthesize outputs into `artifacts/reports/evaluation_comparison_report.html`.
   - The single-page comparison report will feature:
     - Executive summary KPI scorecards & overall score deltas.
     - Side-by-side metric comparison radar / bar charts.
     - Per-scenario breakdown table with side-by-side responses, judge rationales, and metric improvements.
5. **Validation Checkpoint**:
   - Execute the comparison eval script locally.
   - Verify that the optimized detailed prompt significantly outperforms the baseline simple prompt across all metrics and confirm `artifacts/reports/evaluation_comparison_report.html` renders cleanly in browser.

---

## Step 7: Google Cloud Deployment & Gemini Enterprise Registration (Challenge 5 Style)
**Goal:** Deploy the verified multi-agent application to Google Cloud and register it in Gemini Enterprise.

1. **Container & App Packaging**:
   - Finalize `Dockerfile`, `fast_api_app.py`, and `agents-cli-manifest.yaml`.
2. **Deploy to Cloud Run**:
   - Execute deployment to Google Cloud Run with appropriate service account and secret bindings.
   - Verify health check (`/healthz`) and live endpoint responsiveness.
3. **Gemini Enterprise Registration**:
   - Register the deployed agent using `agents-cli publish gemini-enterprise`.
   - Confirm agent card appearance, description, and available tools in the Gemini Enterprise workspace.
4. **Final Verification Checkpoint**:
   - Issue test operational queries inside Gemini Enterprise.
   - Collect verification logs and screenshots for workshop grading submission.
