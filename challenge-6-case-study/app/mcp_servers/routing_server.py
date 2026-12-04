"""FastMCP Server for Alaska Department of Snow - Nominatim Geocoding and Project OSRM Routing."""

import json
from typing import Dict, Tuple
import httpx
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("ADS-Routing-Server")

HEADERS = {
    "User-Agent": "AlaskaDeptOfSnow-RoutingAgent/1.0 (contact@alaska.gov)",
    "Accept": "application/json",
}

# Pre-cached coordinates for major Alaska maintenance depots, corridors, and junctions
ALASKA_LOCATIONS: Dict[str, Tuple[float, float, str]] = {
    "anchorage": (61.2181, -149.9003, "Anchorage Central Dispatch Depot, AK"),
    "anchorage dispatch": (61.2181, -149.9003, "Anchorage Central Dispatch Depot, AK"),
    "girdwood": (60.9422, -149.1681, "Girdwood Maintenance Station (Seward Hwy MP 90), AK"),
    "girdwood maintenance station": (60.9422, -149.1681, "Girdwood Maintenance Station, AK"),
    "turnagain pass": (60.7833, -149.2333, "Turnagain Pass Summit (Seward Hwy MP 68), AK"),
    "seward": (60.1042, -149.4422, "Seward Maintenance Depot (Seward Hwy MP 0), AK"),
    "fairbanks": (64.8378, -147.7164, "Fairbanks Northern Region Headquarters, AK"),
    "valdez": (61.1308, -146.3483, "Valdez Maintenance Depot (Richardson Hwy MP 0), AK"),
    "thompson pass": (61.1308, -145.5414, "Thompson Pass Maintenance Camp (Richardson Hwy MP 26), AK"),
    "palmer": (61.5997, -149.1128, "Palmer Maintenance Depot (Glenn Hwy), AK"),
    "wasilla": (61.5814, -149.4394, "Wasilla Operations Center (Parks Hwy), AK"),
    "glennallen": (62.1097, -145.5328, "Glennallen Junction Depot (Glenn/Richardson Hwys), AK"),
    "cantwell": (63.3889, -148.9500, "Cantwell Maintenance Station (Parks Hwy MP 210), AK"),
    "coldfoot": (67.2522, -150.1772, "Coldfoot Camp (Dalton Hwy MP 175), AK"),
    "deadhorse": (70.2002, -148.4597, "Deadhorse / Prudhoe Bay Station (Dalton Hwy MP 414), AK"),
    "soldotna": (60.4878, -151.0583, "Soldotna Maintenance Depot (Sterling Hwy), AK"),
    "homer": (59.6425, -151.5483, "Homer Maintenance Station (Sterling Hwy MP 169), AK"),
}


@mcp.tool()
def geocode_location(location_name: str) -> str:
    """Resolves an Alaska location name, highway milepost, depot, or city into GPS coordinates using Nominatim.

    Args:
        location_name: Name of town, station, or landmark (e.g. 'Anchorage', 'Girdwood', 'Turnagain Pass', 'Seward').

    Returns:
        JSON string with latitude, longitude, and formal display name.
    """
    cleaned = location_name.lower().strip()

    # Check local Alaska cache first for instant resolution
    for key, (lat, lon, desc) in ALASKA_LOCATIONS.items():
        if key in cleaned or cleaned in key:
            return json.dumps({
                "status": "success",
                "source": "ADS Alaska Location Registry",
                "query": location_name,
                "latitude": lat,
                "longitude": lon,
                "display_name": desc
            }, indent=2)

    # Fallback to OpenStreetMap Nominatim
    search_query = location_name if "alaska" in cleaned or "ak" in cleaned else f"{location_name}, Alaska"
    try:
        with httpx.Client(headers=HEADERS, timeout=10.0) as client:
            resp = client.get(
                "https://nominatim.openstreetmap.org/search",
                params={"q": search_query, "format": "json", "limit": 1}
            )
            if resp.status_code == 200 and resp.json():
                item = resp.json()[0]
                return json.dumps({
                    "status": "success",
                    "source": "OpenStreetMap Nominatim",
                    "query": location_name,
                    "latitude": float(item["lat"]),
                    "longitude": float(item["lon"]),
                    "display_name": item.get("display_name", location_name)
                }, indent=2)
            else:
                return json.dumps({
                    "status": "error",
                    "message": f"Could not geocode location '{location_name}'.",
                    "query": location_name
                })
    except Exception as e:
        return json.dumps({"status": "error", "message": f"Nominatim geocoding error: {str(e)}"})


@mcp.tool()
def calculate_route(origin_lat: float, origin_lon: float, dest_lat: float, dest_lon: float) -> str:
    """Calculates driving distance and travel duration between two GPS coordinates using Project OSRM.

    Args:
        origin_lat: Origin latitude coordinate.
        origin_lon: Origin longitude coordinate.
        dest_lat: Destination latitude coordinate.
        dest_lon: Destination longitude coordinate.

    Returns:
        JSON string with distance in miles and km, duration in minutes and hours, and route status.
    """
    # Note: OSRM uses {lon},{lat} ordering
    osrm_url = (
        f"https://router.project-osrm.org/route/v1/driving/"
        f"{origin_lon:.6f},{origin_lat:.6f};{dest_lon:.6f},{dest_lat:.6f}?overview=false"
    )

    try:
        with httpx.Client(headers=HEADERS, timeout=12.0) as client:
            resp = client.get(osrm_url)
            if resp.status_code != 200:
                return json.dumps({
                    "status": "error",
                    "message": f"OSRM API returned HTTP status {resp.status_code}",
                    "details": resp.text[:200]
                })

            data = resp.json()
            if data.get("code") != "Ok" or not data.get("routes"):
                return json.dumps({
                    "status": "error",
                    "message": f"OSRM route calculation failed with code: {data.get('code')}"
                })

            route = data["routes"][0]
            distance_meters = route["distance"]
            duration_seconds = route["duration"]

            distance_miles = round(distance_meters / 1609.344, 1)
            distance_km = round(distance_meters / 1000.0, 1)
            duration_minutes = round(duration_seconds / 60.0, 1)
            duration_hours = round(duration_seconds / 3600.0, 2)

            return json.dumps({
                "status": "success",
                "origin": {"latitude": origin_lat, "longitude": origin_lon},
                "destination": {"latitude": dest_lat, "longitude": dest_lon},
                "distance_miles": distance_miles,
                "distance_km": distance_km,
                "duration_minutes": duration_minutes,
                "duration_hours": duration_hours,
                "average_speed_mph": round(distance_miles / (duration_hours or 0.01), 1)
            }, indent=2)

    except Exception as e:
        return json.dumps({"status": "error", "message": f"Failed to calculate OSRM route: {str(e)}"})


@mcp.tool()
def get_corridor_route(origin_name: str, dest_name: str) -> str:
    """Calculates highway driving distance and estimated transit time between two named Alaska locations.

    Combines Nominatim geocoding and Project OSRM routing in a single call.

    Args:
        origin_name: Starting town, station, or landmark (e.g. 'Anchorage', 'Palmer', 'Fairbanks').
        dest_name: Destination town, station, or landmark (e.g. 'Girdwood', 'Seward', 'Turnagain Pass').

    Returns:
        JSON string containing resolved coordinates, highway distance (miles), and travel duration.
    """
    origin_geo = json.loads(geocode_location(origin_name))
    dest_geo = json.loads(geocode_location(dest_name))

    if origin_geo.get("status") != "success":
        return json.dumps({"status": "error", "message": f"Could not resolve origin '{origin_name}'."})
    if dest_geo.get("status") != "success":
        return json.dumps({"status": "error", "message": f"Could not resolve destination '{dest_name}'."})

    route_res = json.loads(calculate_route(
        origin_geo["latitude"], origin_geo["longitude"],
        dest_geo["latitude"], dest_geo["longitude"]
    ))

    if route_res.get("status") != "success":
        return json.dumps(route_res)

    return json.dumps({
        "status": "success",
        "origin": {
            "name": origin_name,
            "display_name": origin_geo["display_name"],
            "latitude": origin_geo["latitude"],
            "longitude": origin_geo["longitude"]
        },
        "destination": {
            "name": dest_name,
            "display_name": dest_geo["display_name"],
            "latitude": dest_geo["latitude"],
            "longitude": dest_geo["longitude"]
        },
        "distance_miles": route_res["distance_miles"],
        "distance_km": route_res["distance_km"],
        "standard_travel_duration_hours": route_res["duration_hours"],
        "standard_travel_duration_minutes": route_res["duration_minutes"]
    }, indent=2)


@mcp.tool()
def estimate_plow_convoy_time(distance_miles: float, storm_level: int = 2) -> str:
    """Calculates estimated snowplow convoy transit and clearance cycle time based on storm severity.

    Plow Convoy Speed Guidelines by WSSI Storm Level:
    - Level 1: 32 mph (Routine patrol / clearing)
    - Level 2: 24 mph (Full blade deployment / pre-wet spreading)
    - Level 3: 16 mph (Tandem plowing / wing plow deployed / blowing snow)
    - Level 4: 10 mph (Convoy plow escort / near-zero visibility)

    Args:
        distance_miles: Route distance in miles.
        storm_level: Winter Storm Severity Index Level (1 to 4).

    Returns:
        JSON string with convoy speed, estimated transit time, and cycle duration.
    """
    speeds = {1: 32.0, 2: 24.0, 3: 16.0, 4: 10.0}
    effective_level = min(max(storm_level, 1), 4)
    speed = speeds[effective_level]

    one_way_hours = round(distance_miles / speed, 2)
    round_trip_cycle_hours = round(one_way_hours * 2.0, 2)

    return json.dumps({
        "distance_miles": distance_miles,
        "storm_severity_level": effective_level,
        "convoy_speed_mph": speed,
        "one_way_transit_hours": one_way_hours,
        "one_way_transit_minutes": round(one_way_hours * 60, 1),
        "round_trip_clearing_cycle_hours": round_trip_cycle_hours,
        "guidance": f"Under Level {effective_level} storm conditions, convoy plowing operates at {speed} mph. A round-trip clearing cycle requires approximately {round_trip_cycle_hours} hours."
    }, indent=2)


if __name__ == "__main__":
    mcp.run()
