"""Unit tests for Routing MCP server tools (Nominatim & OSRM)."""

import json
import pytest
from app.mcp_servers.routing_server import (
    geocode_location,
    calculate_route,
    get_corridor_route,
    estimate_plow_convoy_time,
)


def test_geocode_location_anchorage():
    """Verify geocoding succeeds for Anchorage."""
    res = geocode_location("Anchorage")
    data = json.loads(res)
    assert data.get("status") == "success"
    assert "latitude" in data
    assert "longitude" in data
    assert abs(data["latitude"] - 61.2181) < 0.1


def test_calculate_route_anchorage_to_girdwood():
    """Verify OSRM route calculation between Anchorage and Girdwood."""
    res = calculate_route(61.2181, -149.9003, 60.9422, -149.1681)
    data = json.loads(res)
    assert data.get("status") == "success"
    assert "distance_miles" in data
    assert 35.0 <= data["distance_miles"] <= 45.0
    assert "duration_minutes" in data


def test_get_corridor_route_combined():
    """Verify combined corridor route returns resolved places and mileage."""
    res = get_corridor_route("Anchorage", "Girdwood")
    data = json.loads(res)
    assert data.get("status") == "success"
    assert data["origin"]["name"] == "Anchorage"
    assert data["destination"]["name"] == "Girdwood"
    assert data["distance_miles"] > 30.0


def test_estimate_plow_convoy_time():
    """Verify plow convoy transit calculations at storm level 3."""
    res = estimate_plow_convoy_time(40.0, storm_level=3)
    data = json.loads(res)
    assert data["convoy_speed_mph"] == 16.0
    assert data["one_way_transit_hours"] == 2.5
    assert data["round_trip_clearing_cycle_hours"] == 5.0
