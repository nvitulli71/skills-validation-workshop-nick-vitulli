# app/agent.py
"""Challenge 3: MCP-enabled ADK Multi-Agent System.

Integrates:
1. Custom FastMCP server (places_server.py) for tracking visited places.
2. External OpenStreetMap MCP server (osm-mcp-server) for calculating distances & routes.
3. Root Routing Agent (challenge_3_mcp) delegating to specialized sub-agents.
"""

import os
import sys

from dotenv import load_dotenv

load_dotenv()

from google.adk.agents import Agent
from google.adk.apps import App
from google.adk.models import Gemini
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from google.genai import types
from mcp import StdioServerParameters

MODEL = "gemini-2.5-flash"

# Current python executable path
python_executable = sys.executable

# Path to custom FastMCP places server script
places_script_path = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "places_server.py")
)

# -----------------------------------------------------------------------------
# 1. Custom MCP Toolset (Visited Places Tracker)
# -----------------------------------------------------------------------------
places_mcp_toolset = McpToolset(
    connection_params=StdioConnectionParams(
        server_params=StdioServerParameters(
            command=python_executable,
            args=[places_script_path],
        )
    )
)

places_agent = Agent(
    name="places_tracker_agent",
    model=Gemini(
        model=MODEL,
        retry_options=types.HttpRetryOptions(attempts=3),
    ),
    description="Manages and queries the user's recorded visited places (stores name, lat, long, date, reason).",
    instruction="""You are a visited places specialist.
Use the custom MCP tools to record new places the user has visited (recording name, latitude, longitude, date, and reason)
and to retrieve or search through previously recorded visited places.""",
    tools=[places_mcp_toolset],
)

# -----------------------------------------------------------------------------
# 2. External MCP Toolset (OpenStreetMap for Distance & Routing)
# -----------------------------------------------------------------------------
osm_mcp_toolset = McpToolset(
    connection_params=StdioConnectionParams(
        server_params=StdioServerParameters(
            command=python_executable,
            args=["-m", "osm_mcp_server"],
        )
    )
)

osm_agent = Agent(
    name="osm_distance_agent",
    model=Gemini(
        model=MODEL,
        retry_options=types.HttpRetryOptions(attempts=3),
    ),
    description="Calculates geographic distances, routes, and location information using OpenStreetMap.",
    instruction="""You are an OpenStreetMap distance and geography specialist.
Use the OpenStreetMap MCP tools to search locations, calculate distances between coordinates or cities, and generate routes.""",
    tools=[osm_mcp_toolset],
)

# -----------------------------------------------------------------------------
# 3. Root Agent (Travel Manager Router)
# -----------------------------------------------------------------------------
root_agent = Agent(
    name="challenge_3_mcp",
    model=Gemini(
        model=MODEL,
        retry_options=types.HttpRetryOptions(attempts=3),
    ),
    instruction="""You are a Travel Manager AI assistant.
You coordinate between two specialized sub-agents:
1. `places_tracker_agent`: Handles recording visited places (with name, lat, long, date, reason) and querying visited history.
2. `osm_distance_agent`: Handles location search, route generation, and calculating distances using OpenStreetMap.

Rules:
- Route requests about adding, listing, or searching visited places to `places_tracker_agent`.
- Route requests about distances, routes, or OpenStreetMap location searches to `osm_distance_agent`.
- For multi-step requests (e.g. 'How far apart are the places I visited in NYC and Boston?'), first query `places_tracker_agent` to get their coordinates/details, then ask `osm_distance_agent` to calculate the distance or route between them.""",
    sub_agents=[places_agent, osm_agent],
)

app = App(
    root_agent=root_agent,
    name="app",
)
