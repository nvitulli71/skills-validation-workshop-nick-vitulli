"""Unit tests for Dispatch Tools and Shift Compliance verification."""

import json
import pytest
from app.tools import (
    verify_driver_shift_compliance,
    get_depot_equipment_status,
    generate_dispatch_order,
)


def test_verify_driver_shift_compliance_standard():
    """Verify standard <= 12h shift with >=8h rest is approved."""
    res = verify_driver_shift_compliance(
        driver_name="Operator Bill",
        requested_hours=10.0,
        storm_level=2,
        is_two_person_crew=False,
        rest_hours_prior=8.0,
    )
    data = json.loads(res)
    assert data["compliance_status"] == "APPROVED"
    assert len(data["violations"]) == 0


def test_verify_driver_shift_compliance_insufficient_rest():
    """Verify shift is rejected if prior rest is under 8 hours."""
    res = verify_driver_shift_compliance(
        driver_name="Operator Sarah",
        requested_hours=8.0,
        storm_level=2,
        is_two_person_crew=False,
        rest_hours_prior=6.5,
    )
    data = json.loads(res)
    assert data["compliance_status"] == "REJECTED"
    assert any("SOP-103 §2.0" in v for v in data["violations"])


def test_verify_driver_shift_compliance_over_12h_single_driver():
    """Verify >12h shift is rejected for single driver."""
    res = verify_driver_shift_compliance(
        driver_name="Operator Dave",
        requested_hours=13.5,
        storm_level=3,
        is_two_person_crew=False,
        rest_hours_prior=9.0,
    )
    data = json.loads(res)
    assert data["compliance_status"] == "REJECTED"
    assert any("two-person team" in v.lower() for v in data["violations"])


def test_verify_driver_shift_compliance_two_person_emergency():
    """Verify 14h shift is conditionally approved during Level 3 storm with 2-person crew."""
    res = verify_driver_shift_compliance(
        driver_name="Crew Alpha (Dave + Mark)",
        requested_hours=13.5,
        storm_level=3,
        is_two_person_crew=True,
        rest_hours_prior=9.0,
    )
    data = json.loads(res)
    assert data["compliance_status"] == "APPROVED_CONDITIONAL_WAIVER"
    assert len(data["violations"]) == 0


def test_get_depot_equipment_status():
    """Verify retrieval of depot fleet inventory for Anchorage."""
    res = get_depot_equipment_status("Anchorage")
    data = json.loads(res)
    assert data["status"] == "success"
    assert data["inventory"]["tandem_v_blade_plows"] == 12
    assert "Glenn Highway" in data["inventory"]["jurisdiction"]


def test_generate_dispatch_order_priority1_subzero():
    """Verify dispatch order detects Priority 1 and flags sub-zero chemical violation."""
    res = generate_dispatch_order(
        corridor_name="Seward Highway",
        storm_level=3,
        plows_assigned=4,
        lead_driver="Supervisor Ken",
        road_temperature_f=-8.0,
        chemical_treatment="Solid Rock Salt",
    )
    data = json.loads(res)
    assert "Priority 1" in data["priority_classification"]
    assert data["status"] == "FLAGGED_WITH_WARNINGS"
    assert any("SOP-104 §2.0" in w for w in data["chemical_safety_notes"])
