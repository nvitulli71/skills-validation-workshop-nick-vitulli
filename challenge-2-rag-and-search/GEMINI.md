# Slap-Ball RAG and Google Search Multi-Agent System

This project contains a multi-agent system built with Google ADK (Agent Development Kit).

## Agent Architecture
- **Root Agent**: `app.agent.root_agent` (or `rag_and_search.agent.root_agent`)
- **Sub-agents**:
  - `rag_agent`: Specialist for private Slap-Ball knowledge retrieval (`search_slap_ball_rag` / `VertexAiSearchTool`).
  - `search_agent`: Specialist for live web information (`google_search`).

## Running
- Playground: `agents-cli playground` or `adk web`
- CLI Run: `python3 main.py`
