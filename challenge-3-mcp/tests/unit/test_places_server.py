# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
"""Unit tests for the Visited Places FastMCP server tools."""

import json
from unittest.mock import patch

from app.places_server import (
    add_visited_place,
    get_visited_places,
    search_visited_places,
)


def test_add_and_get_visited_places(tmp_path):
    """Test adding a visited place and retrieving the list."""
    test_data_file = str(tmp_path / "visited_places.json")

    with patch("app.places_server.DATA_FILE", test_data_file):
        # Initial check
        empty_res = get_visited_places()
        assert "No visited places recorded yet" in empty_res

        # Add a place
        res = add_visited_place(
            name="Paris",
            latitude=48.8566,
            longitude=2.3522,
            date="2026-06-01",
            reason="Sightseeing"
        )
        assert "Successfully added 'Paris'" in res

        # Retrieve places
        places_json = get_visited_places()
        places = json.loads(places_json)
        assert len(places) == 1
        assert places[0]["name"] == "Paris"
        assert places[0]["latitude"] == 48.8566
        assert places[0]["longitude"] == 2.3522
        assert places[0]["reason"] == "Sightseeing"


def test_search_visited_places(tmp_path):
    """Test searching through recorded visited places."""
    test_data_file = str(tmp_path / "visited_places.json")

    with patch("app.places_server.DATA_FILE", test_data_file):
        add_visited_place("New York City", 40.7128, -74.0060, "2026-05-15", "Tech Conference")
        add_visited_place("Tokyo", 35.6762, 139.6503, "2025-11-10", "Vacation")

        # Search by name match
        ny_results = json.loads(search_visited_places("York"))
        assert len(ny_results) == 1
        assert ny_results[0]["name"] == "New York City"

        # Search by reason match
        tech_results = json.loads(search_visited_places("Conference"))
        assert len(tech_results) == 1
        assert tech_results[0]["name"] == "New York City"

        # Search non-matching query
        no_results = search_visited_places("London")
        assert "No visited places found matching query 'London'" in no_results
