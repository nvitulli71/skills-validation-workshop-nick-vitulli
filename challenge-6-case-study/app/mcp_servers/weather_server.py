"""FastMCP Server for Alaska Department of Snow - National Weather Service (NWS) APIs."""

import json
from typing import Optional
import httpx
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("ADS-Weather-Server")

NWS_HEADERS = {
    "User-Agent": "(AlaskaDeptOfSnow-OperationsAgent/1.0, contact@alaska.gov)",
    "Accept": "application/geo+json, application/json",
}

# Known Alaska Highway Sector coordinates for convenience lookup
ALASKA_CORRIDORS = {
    "seward highway": (60.9167, -149.1667),       # Turnagain Arm / Bird Creek
    "turnagain pass": (60.7833, -149.2333),       # Seward Hwy MP 68 (Saddle)
    "glenn highway": (61.5583, -149.2833),        # Palmer/Mat-Su
    "richardson highway": (61.1308, -145.5414),   # Thompson Pass / Keystone Canyon
    "thompson pass": (61.1308, -145.5414),       # Richardson Hwy MP 26
    "parks highway": (62.3214, -150.3161),        # Talkeetna/Denali approach
    "dalton highway": (66.5658, -150.8164),       # Arctic Circle / Coldfoot
    "anchorage": (61.2181, -149.9003),
    "fairbanks": (64.8378, -147.7164),
    "valdez": (61.1308, -146.3483),
    "seward": (60.1042, -149.4422),
    "girdwood": (60.9422, -149.1681),
}


@mcp.tool()
def get_point_forecast(latitude: float, longitude: float) -> str:
    """Retrieves official National Weather Service (NWS) forecast for given latitude and longitude coordinates.

    Args:
        latitude: Latitude coordinate (e.g. 61.2181 for Anchorage, 60.7833 for Turnagain Pass).
        longitude: Longitude coordinate (e.g. -149.9003 for Anchorage, -149.2333 for Turnagain Pass).

    Returns:
        JSON string containing forecast periods with temperature, wind, snow/precipitation, and detailed forecasts.
    """
    try:
        with httpx.Client(headers=NWS_HEADERS, timeout=12.0) as client:
            # 1. Resolve point metadata
            point_url = f"https://api.weather.gov/points/{latitude:.4f},{longitude:.4f}"
            pt_resp = client.get(point_url)
            if pt_resp.status_code != 200:
                return json.dumps({
                    "error": f"NWS points API returned status {pt_resp.status_code}",
                    "details": pt_resp.text[:200],
                    "location": {"latitude": latitude, "longitude": longitude}
                })

            pt_data = pt_resp.json()
            forecast_url = pt_data.get("properties", {}).get("forecast")
            if not forecast_url:
                return json.dumps({"error": "No forecast URL available for these coordinates."})

            # 2. Fetch forecast
            fc_resp = client.get(forecast_url)
            if fc_resp.status_code != 200:
                return json.dumps({"error": f"NWS forecast API returned status {fc_resp.status_code}"})

            fc_data = fc_resp.json()
            periods = fc_data.get("properties", {}).get("periods", [])[:5]  # Next 5 periods

            formatted_periods = []
            for p in periods:
                formatted_periods.append({
                    "name": p.get("name"),
                    "temperature": f"{p.get('temperature')}°{p.get('temperatureUnit')}",
                    "windSpeed": p.get("windSpeed"),
                    "windDirection": p.get("windDirection"),
                    "shortForecast": p.get("shortForecast"),
                    "detailedForecast": p.get("detailedForecast"),
                })

            return json.dumps({
                "status": "success",
                "coordinates": {"latitude": latitude, "longitude": longitude},
                "periods": formatted_periods
            }, indent=2)

    except Exception as e:
        return json.dumps({"error": f"Failed to retrieve NWS forecast: {str(e)}"})


@mcp.tool()
def get_active_alerts(area: str = "AK", point: Optional[str] = None) -> str:
    """Retrieves active weather advisories, blizzard warnings, winter storm watches, and hazards from NWS.

    Args:
        area: Two-letter state or territory code (default 'AK' for Alaska).
        point: Optional 'lat,lon' string (e.g. '61.2181,-149.9003') to query alerts affecting a specific coordinate.

    Returns:
        JSON string listing active alerts with severity, urgency, headlines, and instructions.
    """
    try:
        url = "https://api.weather.gov/alerts/active"
        params = {}
        if point:
            params["point"] = point
        else:
            params["area"] = area

        with httpx.Client(headers=NWS_HEADERS, timeout=12.0) as client:
            resp = client.get(url, params=params)
            if resp.status_code != 200:
                return json.dumps({"error": f"NWS alerts API returned status {resp.status_code}"})

            data = resp.json()
            features = data.get("features", [])

            if not features:
                return json.dumps({
                    "status": "success",
                    "active_alerts_count": 0,
                    "message": f"No active NWS weather alerts for {point or area}."
                })

            alerts = []
            for f in features[:8]:  # Limit to 8 most urgent
                props = f.get("properties", {})
                alerts.append({
                    "event": props.get("event"),
                    "headline": props.get("headline"),
                    "severity": props.get("severity"),
                    "urgency": props.get("urgency"),
                    "certainty": props.get("certainty"),
                    "areaDesc": props.get("areaDesc"),
                    "description": props.get("description", "")[:400] + "...",
                    "instruction": props.get("instruction", "")[:300] if props.get("instruction") else None
                })

            return json.dumps({
                "status": "success",
                "active_alerts_count": len(features),
                "alerts": alerts
            }, indent=2)

    except Exception as e:
        return json.dumps({"error": f"Failed to retrieve NWS alerts: {str(e)}"})


@mcp.tool()
def get_station_conditions(station_id: str = "PANC") -> str:
    """Retrieves live sensor observations from an official NWS/FAA weather station.

    Common Alaska Stations:
    - PANC: Ted Stevens Anchorage International Airport
    - PAFA: Fairbanks International Airport
    - PAVD: Valdez Airport
    - PAWD: Seward Airport
    - PAGK: Gulkana (Glenn / Richardson Junction)

    Args:
        station_id: 4-letter ICAO station identifier (e.g. 'PANC', 'PAFA', 'PAVD').

    Returns:
        JSON string with real-time temperature, wind speed/gusts, visibility, and weather description.
    """
    station_clean = station_id.strip().upper()
    url = f"https://api.weather.gov/stations/{station_clean}/observations/latest"

    try:
        with httpx.Client(headers=NWS_HEADERS, timeout=12.0) as client:
            resp = client.get(url)
            if resp.status_code != 200:
                return json.dumps({"error": f"NWS station {station_clean} returned status {resp.status_code}"})

            props = resp.json().get("properties", {})

            # Convert temp from C to F
            temp_c = props.get("temperature", {}).get("value")
            temp_f = round(temp_c * 9 / 5 + 32, 1) if temp_c is not None else None

            # Wind speed from km/h to mph
            wind_kmh = props.get("windSpeed", {}).get("value")
            wind_mph = round(wind_kmh * 0.621371, 1) if wind_kmh is not None else None

            # Wind gust from km/h to mph
            gust_kmh = props.get("windGust", {}).get("value")
            gust_mph = round(gust_kmh * 0.621371, 1) if gust_kmh is not None else None

            # Visibility in meters to miles
            vis_m = props.get("visibility", {}).get("value")
            vis_mi = round(vis_m / 1609.34, 1) if vis_m is not None else None

            return json.dumps({
                "station_id": station_clean,
                "timestamp": props.get("timestamp"),
                "textDescription": props.get("textDescription"),
                "temperature": f"{temp_f}°F ({round(temp_c, 1)}°C)" if temp_f is not None else "N/A",
                "windSpeed": f"{wind_mph} mph" if wind_mph is not None else "Calm",
                "windGust": f"{gust_mph} mph" if gust_mph is not None else "None",
                "visibility": f"{vis_mi} miles" if vis_mi is not None else "Unknown",
                "windChill": props.get("windChill", {}).get("value")
            }, indent=2)

    except Exception as e:
        return json.dumps({"error": f"Failed to retrieve observations for {station_clean}: {str(e)}"})


@mcp.tool()
def get_corridor_weather(corridor_name: str) -> str:
    """Convenience tool to get current weather and active alerts for an Alaska highway corridor or city.

    Supported names include: 'Seward Highway', 'Turnagain Pass', 'Glenn Highway',
    'Richardson Highway', 'Thompson Pass', 'Parks Highway', 'Dalton Highway',
    'Anchorage', 'Fairbanks', 'Valdez', 'Seward', 'Girdwood'.

    Args:
        corridor_name: Name of the Alaska corridor or town.

    Returns:
        JSON string containing coordinates, forecast, and any active warnings.
    """
    key = corridor_name.lower().strip()
    coords = None
    for name, c in ALASKA_CORRIDORS.items():
        if name in key or key in name:
            coords = c
            break

    if not coords:
        return json.dumps({
            "error": f"Corridor '{corridor_name}' not found in known sectors.",
            "known_sectors": list(ALASKA_CORRIDORS.keys())
        })

    lat, lon = coords
    forecast = get_point_forecast(lat, lon)
    alerts = get_active_alerts(point=f"{lat:.4f},{lon:.4f}")

    return json.dumps({
        "corridor": corridor_name,
        "resolved_coordinates": {"latitude": lat, "longitude": lon},
        "forecast": json.loads(forecast),
        "alerts": json.loads(alerts)
    }, indent=2)


if __name__ == "__main__":
    mcp.run()
