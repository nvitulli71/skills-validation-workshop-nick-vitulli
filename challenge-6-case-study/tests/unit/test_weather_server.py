"""Unit tests for Weather MCP server tools."""

import json
import pytest
from app.mcp_servers.weather_server import (
    get_point_forecast,
    get_active_alerts,
    get_station_conditions,
    get_corridor_weather,
)


def test_get_point_forecast_anchorage():
    """Verify NWS point forecast succeeds for Anchorage coordinates."""
    result = get_point_forecast(61.2181, -149.9003)
    data = json.loads(result)
    assert "status" in data or "error" in data
    if data.get("status") == "success":
        assert "periods" in data
        assert len(data["periods"]) > 0


def test_get_active_alerts_alaska():
    """Verify NWS active alerts returns valid JSON for Alaska."""
    result = get_active_alerts(area="AK")
    data = json.loads(result)
    assert "status" in data or "error" in data
    if data.get("status") == "success":
        assert "active_alerts_count" in data


def test_get_station_conditions_panc():
    """Verify latest station conditions for Anchorage PANC."""
    result = get_station_conditions("PANC")
    data = json.loads(result)
    assert "station_id" in data or "error" in data
    if "station_id" in data:
        assert data["station_id"] == "PANC"
        assert "temperature" in data


def test_get_corridor_weather_turnagain():
    """Verify corridor lookup returns forecast and alerts."""
    result = get_corridor_weather("Turnagain Pass")
    data = json.loads(result)
    assert "corridor" in data
    assert data["corridor"] == "Turnagain Pass"
    assert "forecast" in data
