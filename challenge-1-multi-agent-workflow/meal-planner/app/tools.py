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

"""Tools for meal planning, allergen verification, and grocery list export."""

import os
import re
from typing import Any

from google.adk.tools import ToolContext

# Standard allergen dictionary with hidden/derivative ingredient keywords
ALLERGEN_TAXONOMY = {
    "peanut": ["peanut", "groundnut", "arachis", "peanut butter", "peanut oil"],
    "tree nut": [
        "almond", "walnut", "cashew", "pecan", "pistachio", "macadamia",
        "hazelnut", "brazil nut", "pine nut", "praline", "pesto", "marzipan"
    ],
    "dairy": [
        "milk", "cheese", "butter", "cream", "yogurt", "ghee", "casein",
        "whey", "parmesan", "mozzarella", "cheddar", "heavy cream", "sour cream"
    ],
    "gluten": [
        "wheat", "barley", "rye", "flour", "bread", "pasta", "soy sauce",
        "semolina", "couscous", "spelt", "breadcrumbs", "malt"
    ],
    "egg": ["egg", "albumin", "mayonnaise", "meringue", "ovalbumin"],
    "soy": ["soy", "soya", "tofu", "edamame", "soy sauce", "tamari", "miso", "tempeh"],
    "fish": ["salmon", "tuna", "cod", "tilapia", "halibut", "anchovy", "fish sauce", "worcestershire"],
    "shellfish": ["shrimp", "prawn", "crab", "lobster", "clam", "mussel", "oyster", "scallop"],
    "sesame": ["sesame", "tahini", "sesame oil", "halvah", "gomashio"],
}


def check_allergen_conflicts(ingredients: list[str], allergens: list[str]) -> dict[str, Any]:
    """Inspects recipe ingredients against user-specified allergies and hidden allergen derivatives.

    Args:
        ingredients: A list of recipe ingredient names (e.g. ["2 cups whole milk", "fresh basil pesto"]).
        allergens: A list of user allergens to check against (e.g. ["dairy", "tree nuts", "gluten"]).

    Returns:
        A dictionary with:
        - has_conflicts: Boolean indicating if any allergen conflicts were found.
        - conflicts: List of detailed conflict descriptions.
        - flagged_ingredients: List of specific ingredient strings that triggered warnings.
        - suggested_substitutions: Recommended safe alternatives for flagged ingredients.
    """
    conflicts = []
    flagged_ingredients = []
    substitutions = {}

    clean_allergens = [a.lower().strip() for a in allergens if a.strip()]

    for ingredient in ingredients:
        ing_lower = ingredient.lower()
        for allergen in clean_allergens:
            # Check direct match
            is_conflict = allergen in ing_lower

            # Check taxonomy derivative matches
            matched_keywords = []
            for tax_key, keywords in ALLERGEN_TAXONOMY.items():
                if allergen in tax_key or tax_key in allergen:
                    for kw in keywords:
                        if re.search(r"\b" + re.escape(kw) + r"\b", ing_lower):
                            is_conflict = True
                            matched_keywords.append(kw)

            if is_conflict:
                flagged_ingredients.append(ingredient)
                reason = f"Ingredient '{ingredient}' conflicts with reported allergen '{allergen}'"
                if matched_keywords:
                    reason += f" (matched: {', '.join(set(matched_keywords))})"
                conflicts.append(reason)

                # Provide common substitutions
                if "dairy" in allergen or "milk" in allergen:
                    substitutions[ingredient] = "Use unsweetened oat/almond milk, coconut cream, or vegan plant-based butter/cheese."
                elif "nut" in allergen:
                    substitutions[ingredient] = "Use sunflower seed butter, toasted pumpkin seeds (pepitas), or nut-free seed pesto."
                elif "gluten" in allergen or "wheat" in allergen:
                    substitutions[ingredient] = "Use certified gluten-free pasta/flour, tamari instead of standard soy sauce, or quinoa/rice."
                elif "egg" in allergen:
                    substitutions[ingredient] = "Use flax egg (1 tbsp ground flaxseed + 3 tbsp water), applesauce, or silken tofu."
                elif "soy" in allergen:
                    substitutions[ingredient] = "Use coconut aminos in place of soy sauce, and chickpea or hemp tofu."
                else:
                    substitutions[ingredient] = f"Omit or substitute with an allergen-safe equivalent for {allergen}."

    return {
        "status": "success",
        "has_conflicts": len(conflicts) > 0,
        "conflicts": conflicts,
        "flagged_ingredients": list(set(flagged_ingredients)),
        "suggested_substitutions": substitutions,
        "allergen_checked_count": len(clean_allergens),
    }


def save_meal_plan(plan_title: str, plan_markdown: str, tool_context: ToolContext) -> dict[str, str]:
    """Saves the completed weekly meal plan to a local markdown file.

    Args:
        plan_title: Title or summary of the meal plan.
        plan_markdown: The full meal plan formatted in markdown.

    Returns:
        Status dictionary with the saved filepath.
    """
    safe_title = re.sub(r"[^\w\-]", "_", plan_title.lower()).strip("_") or "weekly_meal_plan"
    filename = f"{safe_title}.md"
    
    # Save in current working directory
    with open(filename, "w", encoding="utf-8") as f:
        f.write(plan_markdown)

    # Persist in session state
    if tool_context and hasattr(tool_context, "state"):
        tool_context.state["saved_meal_plan_path"] = os.path.abspath(filename)
        tool_context.state["meal_plan"] = plan_markdown

    return {
        "status": "success",
        "message": f"Meal plan successfully saved to '{filename}'.",
        "filepath": os.path.abspath(filename),
    }


def export_grocery_list(grocery_markdown: str, filename: str, tool_context: ToolContext) -> dict[str, str]:
    """Exports the categorized grocery shopping list to a local markdown file.

    Args:
        grocery_markdown: The categorized grocery list in markdown.
        filename: Destination filename.

    Returns:
        Status dictionary with the saved filepath.
    """
    with open(filename, "w", encoding="utf-8") as f:
        f.write(grocery_markdown)

    # Persist in session state
    if tool_context and hasattr(tool_context, "state"):
        tool_context.state["saved_grocery_list_path"] = os.path.abspath(filename)
        tool_context.state["grocery_list"] = grocery_markdown

    return {
        "status": "success",
        "message": f"Grocery list successfully saved to '{filename}'.",
        "filepath": os.path.abspath(filename),
    }
