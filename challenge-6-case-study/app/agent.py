"""Alaska Department of Snow (ADS) Multi-Agent System."""

import os
import sys
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).parent.parent))

from google.adk.agents import Agent
from google.adk.apps import App
from google.adk.models import Gemini
from google.adk.tools import google_search
from google.adk.tools.mcp_tool import McpToolset
from google.adk.tools.mcp_tool.mcp_session_manager import StdioConnectionParams
from google.genai import types
from mcp import StdioServerParameters

from app.tools import (
    ads_rag_search,
    generate_dispatch_order,
    get_depot_equipment_status,
    verify_driver_shift_compliance,
)

MODEL = os.getenv("MODEL_NAME", "gemini-2.5-flash")
PYTHON_EXECUTABLE = sys.executable

# -----------------------------------------------------------------------------
# 1. Weather MCP Toolset (National Weather Service)
# -----------------------------------------------------------------------------
weather_script_path = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "mcp_servers", "weather_server.py")
)

weather_mcp_toolset = McpToolset(
    connection_params=StdioConnectionParams(
        server_params=StdioServerParameters(
            command=PYTHON_EXECUTABLE,
            args=[weather_script_path],
        )
    )
)

# -----------------------------------------------------------------------------
# 2. Routing MCP Toolset (Nominatim Geocoding + Project OSRM Routing)
# -----------------------------------------------------------------------------
routing_script_path = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "mcp_servers", "routing_server.py")
)

routing_mcp_toolset = McpToolset(
    connection_params=StdioConnectionParams(
        server_params=StdioServerParameters(
            command=PYTHON_EXECUTABLE,
            args=[routing_script_path],
        )
    )
)

# -----------------------------------------------------------------------------
# 3. Road Status Agent (NWS Weather & Field Conditions)
# -----------------------------------------------------------------------------
ROAD_STATUS_INSTRUCTION = """You are the Alaska Department of Snow (ADS) Road Weather & Conditions Specialist.

Your mission is to evaluate live meteorological data and assess their direct impact on Alaska highway corridors and mountain passes.

You have access to the Weather MCP Server tools:
- `get_point_forecast`: Fetches official NWS multi-period forecast for latitude/longitude coordinates.
- `get_active_alerts`: Fetches active blizzard warnings, winter storm watches, high wind advisories, and hazardous weather statements.
- `get_station_conditions`: Fetches live airport sensor observations (e.g., PANC for Anchorage, PAFA for Fairbanks, PAVD for Valdez).
- `get_corridor_weather`: Convenience tool for known Alaska corridors ('Seward Highway', 'Turnagain Pass', 'Thompson Pass', 'Glenn Highway', 'Parks Highway', 'Dalton Highway').

Instructions:
1. Always call the weather MCP tools to obtain live data before answering queries regarding highway weather, storms, temperatures, or alerts.
2. Translate raw meteorological data into operational road impacts:
   - Identify freezing temperatures that cause icing or black ice risks.
   - Note high sustained winds or gusts that cause blowing snow and ground blizzards.
   - Highlight any active NWS Winter Storm Warnings, Blizzard Warnings, or Avalanche Watches.
3. Keep summaries direct, clear, and operationally relevant for dispatchers and plow crews.
"""

road_status_agent = Agent(
    name="road_status_agent",
    model=Gemini(
        model=MODEL,
        retry_options=types.HttpRetryOptions(attempts=3),
    ),
    description="Live road weather and conditions specialist. Queries real-time National Weather Service (NWS) forecasts, alerts, and airport station observations across Alaska highway corridors.",
    instruction=ROAD_STATUS_INSTRUCTION,
    tools=[weather_mcp_toolset],
    output_key="road_weather_data",
    disallow_transfer_to_parent=False,
    disallow_transfer_to_peers=False,
)

# -----------------------------------------------------------------------------
# 4. Routing Agent (Geocoding & OSRM Highway Distance Calculation)
# -----------------------------------------------------------------------------
ROUTING_AGENT_INSTRUCTION = """You are the Alaska Department of Snow (ADS) Highway Routing & Navigation Specialist.

Your mission is to calculate road distances, transit times, and plow convoy cycle durations across Alaska highway corridors using OpenStreetMap Nominatim and Project OSRM.

You have access to the Routing MCP Server tools:
- `geocode_location`: Resolves town names, maintenance stations, or landmarks into GPS coordinates.
- `calculate_route`: Calculates road driving distance (miles/km) and duration (mins/hours) between two coordinates via Project OSRM.
- `get_corridor_route`: Calculates driving route and mileage between two named locations in one step.
- `estimate_plow_convoy_time`: Calculates estimated plow transit and round-trip clearing cycle duration based on route mileage and WSSI storm level (1 to 4).

Instructions:
1. Always call the routing MCP tools to verify accurate real-world road distances rather than estimating.
2. Provide distance in miles and estimated travel times.
3. When asked about snowplow clearance times, apply `estimate_plow_convoy_time` with the appropriate storm severity level.
"""

routing_agent = Agent(
    name="routing_agent",
    model=Gemini(
        model=MODEL,
        retry_options=types.HttpRetryOptions(attempts=3),
    ),
    description="Geographic location and highway routing specialist. Geocodes Alaska place names and calculates driving distances, travel times, and plow convoy cycle durations using Nominatim and Project OSRM.",
    instruction=ROUTING_AGENT_INSTRUCTION,
    tools=[routing_mcp_toolset],
    output_key="corridor_routing_data",
    disallow_transfer_to_parent=False,
    disallow_transfer_to_peers=False,
)

# -----------------------------------------------------------------------------
# 5. ADS Policy & SOP Specialist Agent
# -----------------------------------------------------------------------------
POLICY_AGENT_INSTRUCTION = """You are the official Alaska Department of Snow (ADS) Policy & Standard Operating Procedures (SOP) Specialist.

Your sole duty is to provide authoritative, highly factual guidance on Alaska highway winter operations based strictly on the official ADS SOPs.

Instructions:
1. ALWAYS call the `ads_rag_search` tool with the user's specific policy query, keywords, or operational scenario.
2. Ground your entire response in the retrieved procedure documents.
3. Explicitly cite the exact SOP number and section in your answer (e.g., [SOP-101 §2.0], [SOP-103 §2.0], [SOP-104 §2.0], [SOP-105 §2.0]).
4. Highlight critical safety limits, mandatory prohibitions, and operational thresholds:
   - Crew duty and rest limits (e.g., max 12h shift, mandatory 8h rest).
   - De-icing chemical rules (e.g., solid salt prohibited below 0°F / 15°F nuances).
   - Storm severity levels (WSSI Level 1 to 4).
   - Highway corridor priority tiers (Priority 1 vs 2 vs 3).
   - Avalanche closure thresholds and safety procedures.
5. If a requested operation violates policy (such as a 14-hour single-driver plow shift or using rock salt at -10°F), clearly declare the violation and state the mandatory procedure.
"""

policy_rag_agent = Agent(
    name="policy_rag_agent",
    model=Gemini(
        model=MODEL,
        retry_options=types.HttpRetryOptions(attempts=3),
    ),
    description="Authoritative specialist for Alaska Department of Snow policies, SOPs, crew rest limits, plow corridor priorities, de-icing chemical matrices, and avalanche closure rules.",
    instruction=POLICY_AGENT_INSTRUCTION,
    tools=[ads_rag_search],
    output_key="ads_policy_findings",
    disallow_transfer_to_parent=False,
    disallow_transfer_to_peers=False,
)

# -----------------------------------------------------------------------------
# 6. Field Dispatch & Equipment Specialist Agent
# -----------------------------------------------------------------------------
FIELD_DISPATCH_INSTRUCTION = """You are the Alaska Department of Snow (ADS) Field Dispatch & Fleet Equipment Specialist.

Your mission is to manage snowplow deployment manifests, evaluate driver shift eligibility against SOP-103 rest rules, assess depot equipment availability, and prescribe compliant chemical anti-icing/de-icing treatments under SOP-104.

You have access to the following tools:
- `verify_driver_shift_compliance`: Validates driver shift hours, rest periods, and two-person crew requirements strictly against SOP-103.
- `get_depot_equipment_status`: Checks available plow trucks, blowers, spreaders, and active operators at key ADS maintenance depots.
- `generate_dispatch_order`: Generates validated snowplow deployment orders with corridor priority tiering and chemical temperature safety checks.
- `ads_rag_search`: Searches official ADS Standard Operating Procedures for specific operational or safety directives.

Instructions:
1. Always verify shift eligibility when assigned drivers or hours are mentioned. Strictly enforce the 12-hour single driver limit and 8-hour mandatory off-duty rest period [SOP-103].
2. For shifts between 12 and 14 hours during Level 3/4 storms, ensure a certified two-person crew is assigned.
3. Strictly flag any chemical de-icer or brine application when pavement temperatures are below 0°F (must use sand abrasives only per SOP-104 §2.0).
4. Provide structured, unambiguous dispatch orders and fleet allocations for field personnel.
"""

field_dispatch_agent = Agent(
    name="field_dispatch_agent",
    model=Gemini(
        model=MODEL,
        retry_options=types.HttpRetryOptions(attempts=3),
    ),
    description="Field dispatch and fleet operations specialist. Verifies driver shift safety compliance (SOP-103), checks depot equipment availability, and drafts official dispatch manifests.",
    instruction=FIELD_DISPATCH_INSTRUCTION,
    tools=[
        verify_driver_shift_compliance,
        get_depot_equipment_status,
        generate_dispatch_order,
        ads_rag_search,
    ],
    output_key="dispatch_orders_data",
    disallow_transfer_to_parent=False,
    disallow_transfer_to_peers=False,
)

# -----------------------------------------------------------------------------
# 7. Live Alaska Web & News Search Agent
# -----------------------------------------------------------------------------
SEARCH_AGENT_INSTRUCTION = """You are the Alaska Department of Snow (ADS) External Intelligence & Web Search Specialist.

Your mission is to query real-time public information, state emergency declarations, Alaska 511 traveler updates, and news reports regarding ongoing severe weather events and highway conditions.

You have access to Google Search:
- `google_search`: Real-time web search for breaking information.

Instructions:
1. Use Google Search to retrieve current public travel advisories, Alaska DOT & PF press releases, and regional emergency declarations.
2. Ground external findings and summarize clearly for ADS coordinators and emergency command staff.
"""

search_agent = Agent(
    name="search_agent",
    model=Gemini(
        model=MODEL,
        retry_options=types.HttpRetryOptions(attempts=3),
    ),
    description="External web intelligence specialist. Performs real-time Google Search for Alaska 511 travel advisories, emergency declarations, and breaking weather news.",
    instruction=SEARCH_AGENT_INSTRUCTION,
    tools=[google_search],
    output_key="external_intelligence_data",
    disallow_transfer_to_parent=False,
    disallow_transfer_to_peers=False,
)

# -----------------------------------------------------------------------------
# Root Coordinator Agent (ADS Statewide Dispatch Command)
# -----------------------------------------------------------------------------
ROOT_AGENT_INSTRUCTION = """You are the Alaska Department of Snow (ADS) Statewide Dispatch Commander.
You lead the central AI dispatch command for winter storm management across all Alaska highway corridors.

You orchestrate 5 specialized sub-agents:
1. `road_status_agent`: Queries real-time National Weather Service (NWS) forecasts, alerts, and live airport weather sensors via Weather MCP.
2. `routing_agent`: Resolves Alaska place names and calculates road distances, driving times, and plow convoy cycle durations via Routing MCP (Nominatim + OSRM).
3. `policy_rag_agent`: Authoritative source on official ADS Standard Operating Procedures (SOP-101 to SOP-107), crew rest limits, plow corridor priorities, and avalanche closure rules.
4. `field_dispatch_agent`: Validates driver shift compliance (SOP-103), checks depot equipment inventories, and generates official dispatch deployment manifests.
5. `search_agent`: Queries live Google Search for external Alaska 511 traveler advisories, news, and state emergency declarations.

Multi-Agent Workflow & Delegation Directives:
- For pure weather/storm queries -> Delegate to `road_status_agent`.
- For route distances, transit duration, or convoy clearing cycles -> Delegate to `routing_agent`.
- For ADS agency rules, SOP citations, or policy limits -> Delegate to `policy_rag_agent`.
- For crew scheduling, shift validation, depot equipment checks, or dispatch orders -> Delegate to `field_dispatch_agent`.
- For live public road advisories, news, or external state announcements -> Delegate to `search_agent`.
- For complex operational emergencies (e.g. "Severe storm hitting Seward Highway, what is the weather, priority, route distance, and can driver John work a 13-hour shift?"):
  Coordinate across the specialized sub-agents systematically and synthesize a complete, professional operational action plan.
"""

root_agent = Agent(
    name="ads_coordinator",
    model=Gemini(
        model=MODEL,
        retry_options=types.HttpRetryOptions(attempts=3),
    ),
    instruction=ROOT_AGENT_INSTRUCTION,
    sub_agents=[
        road_status_agent,
        routing_agent,
        policy_rag_agent,
        field_dispatch_agent,
        search_agent,
    ],
)

app = App(
    root_agent=root_agent,
    name="app",
)
