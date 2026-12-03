# places_server.py
"""Custom MCP server for adding and tracking visited places."""

import json
import os
from typing import List, Dict, Any
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Visited-Places-Server")

# Save file path next to server script
DATA_FILE = os.path.join(os.path.dirname(__file__), "visited_places.json")


def load_places() -> List[Dict[str, Any]]:
    """Load visited places from the local JSON file."""
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []


def save_places(places: List[Dict[str, Any]]) -> None:
    """Save visited places to the local JSON file."""
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(places, f, indent=2)


@mcp.tool()
def add_visited_place(
    name: str,
    latitude: float,
    longitude: float,
    date: str = "",
    reason: str = ""
) -> str:
    """Record a place that the user has visited.

    Args:
        name: Name of the place, city, or landmark.
        latitude: Latitude coordinate.
        longitude: Longitude coordinate.
        date: Date of visit (e.g., YYYY-MM-DD).
        reason: Reason for visit or personal notes.

    Returns:
        Confirmation message.
    """
    places = load_places()
    entry = {
        "name": name,
        "latitude": latitude,
        "longitude": longitude,
        "date": date,
        "reason": reason
    }
    places.append(entry)
    save_places(places)
    return f"Successfully added '{name}' (lat: {latitude}, long: {longitude}, date: {date}, reason: {reason}) to visited places."


@mcp.tool()
def get_visited_places() -> str:
    """Retrieve all places the user has visited.

    Returns:
        JSON formatted string list of visited places.
    """
    places = load_places()
    if not places:
        return "No visited places recorded yet."
    return json.dumps(places, indent=2)


@mcp.tool()
def search_visited_places(query: str) -> str:
    """Search recorded visited places by name or reason.

    Args:
        query: Text query to search in place names or reasons.

    Returns:
        JSON formatted string list of matching places.
    """
    places = load_places()
    query_lower = query.lower()
    results = [
        p for p in places
        if query_lower in p.get("name", "").lower() or query_lower in p.get("reason", "").lower()
    ]
    if not results:
        return f"No visited places found matching query '{query}'."
    return json.dumps(results, indent=2)


if __name__ == "__main__":
    mcp.run()
