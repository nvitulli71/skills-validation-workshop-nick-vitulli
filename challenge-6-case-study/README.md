# Challenge 6: Case Study — Alaska Department of Snow (ADS) Multi-Agent System

An enterprise-grade Emergency Operations Center (EOC) multi-agent system for the Alaska Department of Transportation & Public Facilities / Department of Snow (ADS). Built with Google ADK (Agent Development Kit), FastMCP, and Vertex AI (`gemini-2.5-flash`), this system coordinates real-time emergency responses across Alaska highway corridors (Seward Highway, Turnagain Pass, Thompson Pass, etc.) during severe winter weather events.

---

## 🏗 Architecture Overview

```
                      +---------------------------------------+
                      |       EOC Root Coordinator            |
                      |            (root_agent)               |
                      +-------------------+-------------------+
                                          |
        +------------------+--------------+---------------+------------------+
        |                  |                              |                  |
        v                  v                              v                  v
+---------------+  +---------------+              +---------------+  +---------------+
|  Road Status  |  | Routing Agent |              | Policy Agent  |  | Dispatch Agent|
|     Agent     |  | (OpenRoute)   |              | (ADS SOP RAG) |  | (Fleet Ops)   |
+-------+-------+  +-------+-------+              +-------+-------+  +-------+-------+
        |                  |                              |                  |
        v                  v                              v                  v
+---------------+  +---------------+              +---------------+  +---------------+
| Weather MCP   |  | Routing MCP   |              | Policy Search |  | Shift & Equipment|
| (NWS API)     |  | (OSRM/Nominat)|              | (RAG Tool)    |  | Dispatch Tools|
+---------------+  +---------------+              +---------------+  +---------------+
```

---

## 🤖 Agent Roster & Capabilities

| Agent Name | Role & Responsibility | Core Tools / Integrations |
| :--- | :--- | :--- |
| **`root_agent`** | **EOC Incident Commander**: Synthesizes inputs across weather, routing, policy, and dispatch to generate operational incident briefs and action plans. | Sub-agent transfers (`road_status_agent`, `routing_agent`, `policy_agent`, `dispatch_agent`), `google_search` |
| **`road_status_agent`** | **Road Weather Specialist**: Fetches real-time National Weather Service (NWS) forecasts, alerts, and airport station sensor data. | `weather_mcp_toolset` (`get_point_forecast`, `get_active_alerts`, `get_station_conditions`, `get_corridor_weather`) |
| **`routing_agent`** | **Corridor Navigation Specialist**: Geocodes locations and calculates driving distances, travel times, and alternate routes. | `routing_mcp_toolset` (`geocode_location`, `calculate_route`) |
| **`policy_agent`** | **Standard Operating Procedure Specialist**: Searches ADS policy manuals, plow priority tiers, and emergency protocols. | `ads_rag_search` |
| **`dispatch_agent`** | **Fleet & Crew Operations Specialist**: Verifies driver shift compliance (FMCSA 14-hr rule), checks depot equipment availability, and issues dispatch orders. | `verify_driver_shift_compliance`, `get_depot_equipment_status`, `generate_dispatch_order` |

---

## 🚀 Quick Start

### 1. Requirements & Setup

Ensure you have `uv` installed. Install dependencies and activate the environment:

```bash
uv sync
```

### 2. Environment Configuration

Copy `.env.example` to `.env` and verify GCP project and region configuration:

```bash
cp .env.example .env
```

```env
GOOGLE_GENAI_USE_VERTEXAI=true
GOOGLE_CLOUD_PROJECT=your-gcp-project-id
GOOGLE_CLOUD_LOCATION=us-east1
MODEL_NAME=gemini-2.5-flash
```

---

## 🧪 Testing

Run unit tests:

```bash
uv run pytest tests/unit
```

Run integration and end-to-end server tests:

```bash
uv run pytest tests/integration
```

---

## 📡 API & A2A Interoperability

The service exposes both ADK SSE streaming endpoints and the standard **A2A Protocol** interface for multi-agent interoperability:

- **FastAPI App**: `app/fast_api_app.py`
- **Native ADK SSE Route**: `POST /run_sse`
- **A2A RPC Route**: `POST /a2a/app/`
- **A2A Agent Card**: `GET /a2a/app/.well-known/agent-card.json`
