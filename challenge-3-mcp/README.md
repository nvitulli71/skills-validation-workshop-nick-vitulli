# Challenge 3: Model Context Protocol (MCP) Multi-Agent System

This repository contains **Challenge 3**, a multi-agent system powered by Google ADK (Agent Development Kit) and Model Context Protocol (MCP). The root agent acts as a **Travel Manager**, delegating travel and geography requests between a custom local FastMCP server and an external OpenStreetMap MCP server.

---

## 🏗️ System Architecture

```
                                  ┌───────────────────────────────┐
                                  │      Root Router Agent        │
                                  │       (challenge_3_mcp)        │
                                  └───────────────┬───────────────┘
                                                  │
                      ┌───────────────────────────┴───────────────────────────┐
                      ▼                                                       ▼
      ┌───────────────────────────────┐                       ┌───────────────────────────────┐
      │     places_tracker_agent      │                       │      osm_distance_agent       │
      └───────────────┬───────────────┘                       └───────────────┬───────────────┘
                      │ stdio                                                 │ stdio
                      ▼                                                       ▼
      ┌───────────────────────────────┐                       ┌───────────────────────────────┐
      │      Visited-Places-Server    │                       │        osm-mcp-server         │
      │        (FastMCP Tool)         │                       │      (OpenStreetMap MCP)      │
      └───────────────┬───────────────┘                       └───────────────────────────────┘
                      │
                      ▼
            `visited_places.json`
```

```mermaid
flowchart TD
    User([User Request]) --> RootAgent[Root Travel Manager Router]
    RootAgent -->|Visited history & recording| TrackerAgent[places_tracker_agent]
    RootAgent -->|Distance & navigation| OSMAgent[osm_distance_agent]

    TrackerAgent -->|MCP stdio| PlacesServer[Visited-Places FastMCP Server]
    PlacesServer --> Storage[(visited_places.json)]

    OSMAgent -->|MCP stdio| OSMServer[OpenStreetMap MCP Server]
    OSMServer --> ExternalOSM((OpenStreetMap API))
```

---

## 🤖 Specialized Sub-Agents & MCP Servers

| Sub-Agent Name | Model | MCP Server | Capability / Function |
| :--- | :--- | :--- | :--- |
| **`places_tracker_agent`** | `gemini-2.5-flash` | `places_server.py` (FastMCP) | Records visited places (name, lat, long, date, reason) and queries user travel history stored in `visited_places.json`. |
| **`osm_distance_agent`** | `gemini-2.5-flash` | `osm_mcp_server` (OpenStreetMap) | Calculates geographic distance, routes, and coordinates using OpenStreetMap API tools. |

---

## 📁 Directory Structure

```
challenge-3-mcp/
├── app/
│   ├── agent.py               # Multi-agent definitions & MCP toolset wiring
│   ├── places_server.py       # Custom FastMCP server for recording/querying places
│   ├── visited_places.json    # Persistent JSON storage for visited locations
│   ├── fast_api_app.py        # FastAPI server with SSE and A2A endpoints
│   └── app_utils/             # Core application and A2A helpers
├── tests/
│   ├── unit/                  # Unit tests (places_server FastMCP tools)
│   ├── integration/           # Integration tests (agent streaming, server SSE, A2A card)
│   └── eval/                  # Agent evaluation datasets & configs
├── .env                       # Local environment configuration
├── pyproject.toml             # Dependencies & pytest config
└── README.md                  # Challenge 3 documentation
```

---

## ⚙️ Setup & Configuration

### Prerequisites
- Python `>= 3.13`
- `uv` package manager (`curl -LsSf https://astral.sh/uv/install.sh | sh`)

### Environment Variables
Copy `.env.example` to `.env` and verify your Vertex AI configuration:

```env
GOOGLE_GENAI_USE_VERTEXAI=true
GOOGLE_CLOUD_PROJECT=qwiklabs-gcp-03-2737ef5429d6
GOOGLE_CLOUD_LOCATION=us-east1
```

---

## 🧪 Running Tests

Execute the full test suite (unit + integration + end-to-end A2A tests):

```bash
uv run pytest
```

### Individual Test Suites
```bash
# Unit tests
uv run pytest tests/unit

# Integration tests
uv run pytest tests/integration
```

---

## 🚀 Local Development

### 1. Launch Playground / CLI
```bash
uv run agents-cli playground
```

### 2. Run Local FastAPI Server
```bash
uv run uvicorn app.fast_api_app:app --host 0.0.0.0 --port 8000
```

- **SSE Streaming Endpoint:** `POST http://127.0.0.1:8000/run_sse`
- **A2A Agent Card:** `GET http://127.0.0.1:8000/a2a/app/.well-known/agent-card.json`
