"""Tools and RAG retrieval functions for Alaska Department of Snow (ADS)."""

import json
import math
import os
import re
from pathlib import Path
from typing import Any, Dict, List

DATA_FILE = Path(__file__).parent.parent / "data" / "ads_procedures.json"
PROCEDURES_DIR = Path(__file__).parent.parent / "data" / "procedures"


def _tokenize(text: str) -> List[str]:
    """Tokenize and normalize text into lowercase alphanumeric words."""
    return re.findall(r"\b[a-z0-9]+\b", text.lower())


class SimpleBM25:
    """In-memory BM25 retrieval index for ADS procedure documents."""

    def __init__(self, docs: List[Dict[str, Any]], k1: float = 1.5, b: float = 0.75):
        self.docs = docs
        self.k1 = k1
        self.b = b
        self.corpus_size = len(docs)
        self.doc_tokens = [_tokenize(f"{d.get('full_header', '')} {d.get('title', '')} {d.get('content', '')}") for d in docs]
        self.doc_lens = [len(tokens) for tokens in self.doc_tokens]
        self.avg_doc_len = sum(self.doc_lens) / self.corpus_size if self.corpus_size > 0 else 1.0

        # Term document frequencies
        self.df: Dict[str, int] = {}
        for tokens in self.doc_tokens:
            for term in set(tokens):
                self.df[term] = self.df.get(term, 0) + 1

        # Precompute IDF
        self.idf: Dict[str, float] = {}
        for term, freq in self.df.items():
            self.idf[term] = math.log(1.0 + (self.corpus_size - freq + 0.5) / (freq + 0.5))

    def search(self, query: str, top_k: int = 4) -> List[Dict[str, Any]]:
        query_tokens = _tokenize(query)
        if not query_tokens:
            return self.docs[:top_k]

        scores = []
        for idx, tokens in enumerate(self.doc_tokens):
            score = 0.0
            doc_len = self.doc_lens[idx]
            token_counts: Dict[str, int] = {}
            for t in tokens:
                token_counts[t] = token_counts.get(t, 0) + 1

            for q in query_tokens:
                if q not in token_counts:
                    continue
                tf = token_counts[q]
                idf = self.idf.get(q, 0.1)
                numerator = tf * (self.k1 + 1.0)
                denominator = tf + self.k1 * (1.0 - self.b + self.b * (doc_len / self.avg_doc_len))
                score += idf * (numerator / denominator)

            scores.append((score, idx))

        scores.sort(key=lambda x: x[0], reverse=True)
        results = []
        for score, idx in scores[:top_k]:
            if score > 0:
                doc_copy = dict(self.docs[idx])
                doc_copy["relevance_score"] = round(score, 3)
                results.append(doc_copy)

        if not results:
            results = [dict(d) for d in self.docs[:top_k]]
        return results


# Global index cache
_INDEX: SimpleBM25 | None = None


def _get_index() -> SimpleBM25:
    global _INDEX
    if _INDEX is None:
        docs = []
        if DATA_FILE.exists():
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                docs = json.load(f)
        _INDEX = SimpleBM25(docs)
    return _INDEX


def ads_rag_search(query: str) -> str:
    """Searches official Alaska Department of Snow (ADS) Standard Operating Procedures (SOPs).
    
    Use this tool whenever you need policy rules, severity level definitions,
    snowplow corridor priorities, crew rest hours, chemical de-icing temperature thresholds,
    avalanche hazard closure rules, breakdown protocols, or Alaska 511 travel tiers.

    Args:
        query: Search keywords or question regarding ADS rules, procedures, or limits.

    Returns:
        Formatted text containing matching policy sections and citations.
    """
    index = _get_index()
    matches = index.search(query, top_k=4)

    if not matches:
        return "No specific ADS standard operating procedure found matching the query."

    output_lines = [f"Found {len(matches)} matching ADS procedure sections for query: '{query}':\n"]
    for i, m in enumerate(matches, 1):
        sop_id = m.get("sop_id", "SOP")
        title = m.get("title", "")
        content = m.get("content", "").strip()
        file_ref = m.get("file", "")
        output_lines.append(f"--- Result {i} [{sop_id}] {title} (Source: {file_ref}) ---")
        output_lines.append(content)
        output_lines.append("")

    return "\n".join(output_lines)


# -----------------------------------------------------------------------------
# Dispatch Management Tools (SOP-102, SOP-103, SOP-104)
# -----------------------------------------------------------------------------

DEPOT_INVENTORY = {
    "anchorage": {
        "depot_name": "Anchorage Central Dispatch Depot",
        "jurisdiction": "Glenn Highway MP 0-35, Seward Highway MP 110-127, ANC Airport Corridors",
        "tandem_v_blade_plows": 12,
        "tow_plows": 4,
        "rotary_snow_blowers": 3,
        "liquid_brine_spreaders": 6,
        "sand_abrasive_spreaders": 8,
        "active_operators": 18,
    },
    "girdwood": {
        "depot_name": "Girdwood Maintenance Station (Seward Hwy MP 90)",
        "jurisdiction": "Seward Highway MP 75-110, Turnagain Arm, Alyeska Access",
        "tandem_v_blade_plows": 6,
        "tow_plows": 2,
        "rotary_snow_blowers": 2,
        "liquid_brine_spreaders": 3,
        "sand_abrasive_spreaders": 4,
        "active_operators": 8,
    },
    "seward": {
        "depot_name": "Seward Maintenance Depot (Seward Hwy MP 0)",
        "jurisdiction": "Seward Highway MP 0-37, Resurrection Bay Corridors",
        "tandem_v_blade_plows": 5,
        "tow_plows": 1,
        "rotary_snow_blowers": 1,
        "liquid_brine_spreaders": 2,
        "sand_abrasive_spreaders": 4,
        "active_operators": 6,
    },
    "palmer": {
        "depot_name": "Palmer Maintenance Depot (Glenn Hwy)",
        "jurisdiction": "Glenn Highway MP 35-100, Palmer-Wasilla Expressways",
        "tandem_v_blade_plows": 8,
        "tow_plows": 2,
        "rotary_snow_blowers": 2,
        "liquid_brine_spreaders": 4,
        "sand_abrasive_spreaders": 6,
        "active_operators": 10,
    },
    "fairbanks": {
        "depot_name": "Fairbanks Northern Region Headquarters",
        "jurisdiction": "Parks Highway MP 300-358, Richardson Highway MP 300-362, Steese Highway",
        "tandem_v_blade_plows": 14,
        "tow_plows": 4,
        "rotary_snow_blowers": 4,
        "liquid_brine_spreaders": 5,
        "sand_abrasive_spreaders": 10,
        "active_operators": 20,
    },
    "valdez": {
        "depot_name": "Valdez Maintenance Depot (Richardson Hwy MP 0)",
        "jurisdiction": "Richardson Highway MP 0-25, Port of Valdez Corridors",
        "tandem_v_blade_plows": 6,
        "tow_plows": 2,
        "rotary_snow_blowers": 3,
        "liquid_brine_spreaders": 2,
        "sand_abrasive_spreaders": 5,
        "active_operators": 8,
    },
    "thompson pass": {
        "depot_name": "Thompson Pass Maintenance Camp (Richardson Hwy MP 26)",
        "jurisdiction": "Richardson Highway MP 25-65 (Thompson Pass Summit / Avalanche Chutes)",
        "tandem_v_blade_plows": 8,
        "tow_plows": 2,
        "rotary_snow_blowers": 5,
        "liquid_brine_spreaders": 2,
        "sand_abrasive_spreaders": 6,
        "active_operators": 12,
    },
}


def verify_driver_shift_compliance(
    driver_name: str,
    requested_hours: float,
    storm_level: int = 2,
    is_two_person_crew: bool = False,
    rest_hours_prior: float = 8.0,
) -> str:
    """Verifies snowplow operator shift eligibility against ADS SOP-103 crew rest rules.

    Args:
        driver_name: Name or ID of the operator.
        requested_hours: Total scheduled shift duration in hours.
        storm_level: Winter Storm Severity Index level (1 to 4).
        is_two_person_crew: Whether the plow is staffed with a certified primary + relief driver.
        rest_hours_prior: Continuous off-duty rest hours accumulated prior to shift start.

    Returns:
        JSON string with compliance determination, status, and citing SOP-103 sections.
    """
    violations = []
    status = "APPROVED"

    # Rest period check
    if rest_hours_prior < 8.0:
        status = "REJECTED"
        violations.append(
            f"VIOLATION [SOP-103 §2.0]: Driver has only {rest_hours_prior} hours of rest. "
            f"Mandatory minimum is 8 consecutive hours of off-duty rest. No supervisor override permitted."
        )

    # Shift length checks
    if requested_hours > 14.0:
        status = "REJECTED"
        violations.append(
            f"VIOLATION [SOP-103 §3.0]: Requested shift of {requested_hours} hours exceeds absolute state limit of 14.0 hours."
        )
    elif requested_hours > 12.0:
        if storm_level < 3:
            status = "REJECTED"
            violations.append(
                f"VIOLATION [SOP-103 §2.0 & §3.0]: Shifts over 12 hours ({requested_hours}h requested) are only permitted "
                f"during Level 3 or Level 4 storm emergencies (current storm level: {storm_level})."
            )
        elif not is_two_person_crew:
            status = "REJECTED"
            violations.append(
                f"VIOLATION [SOP-103 §3.0]: Extended shifts up to 14 hours during Level {storm_level} storms STRICTLY require "
                f"a certified two-person team crew (primary driver + secondary safety observer/alternating relief driver). "
                f"Single driver is capped at 12 hours max."
            )
        else:
            status = "APPROVED_CONDITIONAL_WAIVER"

    response = {
        "driver_name": driver_name,
        "requested_shift_hours": requested_hours,
        "storm_level": storm_level,
        "is_two_person_crew": is_two_person_crew,
        "rest_hours_prior": rest_hours_prior,
        "compliance_status": status,
        "violations": violations,
        "sop_reference": "ADS SOP-103 (Crew Operating Limits & Fatigue Management)",
        "guidance": (
            "Shift approved for dispatch under ADS SOP-103."
            if status == "APPROVED"
            else "Shift authorized under two-person Level 3/4 emergency extension [SOP-103 §3.0]."
            if status == "APPROVED_CONDITIONAL_WAIVER"
            else "DISPATCH REJECTED: Schedule adjustment required to comply with mandatory safety rules."
        ),
    }
    return json.dumps(response, indent=2)


def get_depot_equipment_status(depot_name: str) -> str:
    """Returns available snowplows, blowers, spreaders, and active operators at an ADS depot.

    Args:
        depot_name: Name of town or depot (e.g., 'Anchorage', 'Girdwood', 'Seward', 'Palmer', 'Fairbanks', 'Valdez', 'Thompson Pass').

    Returns:
        JSON string containing current depot equipment inventory and jurisdiction.
    """
    cleaned = depot_name.lower().strip()
    for key, data in DEPOT_INVENTORY.items():
        if key in cleaned or cleaned in key:
            return json.dumps({"status": "success", "inventory": data}, indent=2)

    return json.dumps({
        "status": "error",
        "message": f"Depot '{depot_name}' not found. Available depots: {list(DEPOT_INVENTORY.keys())}"
    }, indent=2)


def generate_dispatch_order(
    corridor_name: str,
    storm_level: int,
    plows_assigned: int,
    lead_driver: str,
    road_temperature_f: float,
    chemical_treatment: str,
) -> str:
    """Generates an official ADS snowplow deployment order with policy verification (SOP-102, 103, 104).

    Args:
        corridor_name: Targeted highway (e.g. 'Seward Highway', 'Glenn Highway', 'Parks Highway', 'Dalton Highway').
        storm_level: Winter Storm Severity Index Level (1 to 4).
        plows_assigned: Number of plow units in convoy.
        lead_driver: Name of lead operator.
        road_temperature_f: Current or forecasted pavement temperature in Fahrenheit.
        chemical_treatment: Chemical/abrasive plan (e.g. 'Solid Rock Salt', 'Pre-wetted Rock Salt MgCl2', 'Liquid CaCl2', 'Sand Abrasives').

    Returns:
        JSON string containing the validated dispatch order, priority tier, and chemical safety checks.
    """
    corridor_lower = corridor_name.lower()
    
    # Corridor Priority (SOP-102)
    if any(p1 in corridor_lower for p1 in ["seward", "glenn", "richardson", "anc", "airport"]):
        priority_tier = "Priority 1 (Critical Artery - 24/7 continuous plowing)"
    elif any(p2 in corridor_lower for p2 in ["parks", "sterling", "palmer-wasilla", "kenai"]):
        priority_tier = "Priority 2 (Regional Commuter - 3 to 4 hr plow cycle)"
    else:
        priority_tier = "Priority 3 (Rural/Industrial - secondary response)"

    # Chemical De-icing check (SOP-104)
    chemical_warnings = []
    chem_lower = chemical_treatment.lower()

    if road_temperature_f < 0.0:
        if "salt" in chem_lower or "brine" in chem_lower or "cacl2" in chem_lower or "mgcl2" in chem_lower:
            chemical_warnings.append(
                f"STRICT PROHIBITION [SOP-104 §2.0]: Pavement temp is {road_temperature_f}°F (below 0°F). "
                f"All chemical de-icers and liquid brines are strictly prohibited because they cause instantaneous flash refreezing. "
                f"Use Crushed Mineral Abrasives (Sand) ONLY."
            )
    elif road_temperature_f < 15.0:
        if "solid" in chem_lower and "pre-wet" not in chem_lower and "cacl2" not in chem_lower and "sand" not in chem_lower:
            chemical_warnings.append(
                f"POLICY WARNING [SOP-104 §2.0]: Pavement temp is {road_temperature_f}°F (0°F to 14°F). "
                f"Untreated solid rock salt is ineffective and prohibited. Must use Liquid CaCl2, heavy MgCl2, or 1:1 Salt/Sand blend."
            )

    order_status = "APPROVED" if not chemical_warnings else "FLAGGED_WITH_WARNINGS"

    order = {
        "dispatch_id": f"ADS-DSP-{hash(corridor_name + lead_driver) % 100000:05d}",
        "status": order_status,
        "corridor": corridor_name,
        "priority_classification": priority_tier,
        "storm_severity_level": f"Level {storm_level}",
        "plow_convoy_size": plows_assigned,
        "lead_driver": lead_driver,
        "pavement_temperature_f": road_temperature_f,
        "prescribed_treatment": chemical_treatment,
        "chemical_safety_notes": chemical_warnings or ["Treatment complies with SOP-104 temperature matrix."],
        "operating_directives": [
            f"Operate convoy with hazard beacons and rear warning attenuators engaged [SOP-106 §2.0].",
            f"Adhere to mandatory 15-minute fatigue rest break every 4 hours [SOP-103 §4.0].",
            f"Maintain target Level of Service standard for {priority_tier} [SOP-102 §2.0]."
        ]
    }
    return json.dumps(order, indent=2)
