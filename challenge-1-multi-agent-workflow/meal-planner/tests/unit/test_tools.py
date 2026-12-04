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

"""Unit tests for meal planning tools and allergen checking."""

import os

from app.tools import (
    check_allergen_conflicts,
    export_grocery_list,
    save_meal_plan,
)


def test_check_allergen_conflicts_detected() -> None:
    """Tests that allergens are properly identified with recommendations."""
    ingredients = [
        "2 cups whole milk",
        "1/2 cup fresh basil pesto",
        "1 lb chicken breast",
        "2 cloves garlic",
    ]
    allergens = ["dairy", "tree nuts"]

    result = check_allergen_conflicts(ingredients, allergens)
    assert result["has_conflicts"] is True
    assert len(result["conflicts"]) >= 2
    assert any("milk" in c.lower() for c in result["conflicts"])
    assert any("pesto" in c.lower() or "nut" in c.lower() for c in result["conflicts"])
    assert len(result["suggested_substitutions"]) >= 2


def test_check_allergen_conflicts_clear() -> None:
    """Tests that safe ingredients pass without conflict."""
    ingredients = [
        "1 lb grass-fed beef",
        "2 cups jasmine rice",
        "1 cup broccoli florets",
        "2 tbsp olive oil",
    ]
    allergens = ["dairy", "peanuts", "shellfish"]

    result = check_allergen_conflicts(ingredients, allergens)
    assert result["has_conflicts"] is False
    assert len(result["conflicts"]) == 0
    assert len(result["flagged_ingredients"]) == 0


class MockToolContext:
    def __init__(self) -> None:
        self.state = {}


def test_save_meal_plan(tmp_path: str) -> None:
    """Tests saving meal plan markdown output."""
    plan_title = "Family Italian & Mexican Dinner Plan"
    content = "# Weekly Meal Plan\n\n## Monday\n- Chicken Fajitas"
    ctx = MockToolContext()

    res = save_meal_plan(plan_title, content, tool_context=ctx)  # type: ignore[arg-type]
    assert res["status"] == "success"
    assert os.path.exists(res["filepath"])
    assert ctx.state.get("meal_plan") == content

    # Clean up test file
    if os.path.exists(res["filepath"]):
        os.remove(res["filepath"])


def test_export_grocery_list() -> None:
    """Tests exporting categorized grocery list."""
    grocery_md = "# Grocery Shopping List\n\n### Produce\n- 2 avocados\n- 1 lime"
    ctx = MockToolContext()
    res = export_grocery_list(grocery_md, filename="test_grocery.md", tool_context=ctx)  # type: ignore[arg-type]
    assert res["status"] == "success"
    assert os.path.exists(res["filepath"])
    assert ctx.state.get("grocery_list") == grocery_md

    # Clean up test file
    if os.path.exists(res["filepath"]):
        os.remove(res["filepath"])
