"""Planners act on these figures, so they are checked against hand calculations."""

from datetime import datetime, timezone

from stand_allocation.metrics import compute_metrics
from stand_allocation.models import Allocation, Flight, Stand


def at(hour, minute=0):
    return datetime(2027, 1, 15, hour, minute, tzinfo=timezone.utc)


def test_metrics_match_a_case_worked_out_by_hand():
    stands = [Stand("P1", "PLB", "L"), Stand("R1", "REMOTE", "L")]
    results = [
        Allocation(Flight("A", "S", at(6), at(9)), "P1", None),  # 3 hours
        Allocation(Flight("B", "S", at(8), at(14)), "R1", None),  # 4 hours before 12:00
        Allocation(Flight("C", "S", at(8, 30), at(10)), None, "no stand"),
    ]

    metrics = compute_metrics(results, stands)

    assert metrics["assigned_rate"] == {"rate": 0.667, "assigned": 2, "unassigned": 1}
    assert metrics["PLB_rate"] == {"rate": 0.333, "on_plb": 1, "flights": 3}
    assert metrics["stand_utilization"] == {"PLB": 0.5, "REMOTE": 0.667}  # of 6 hours
    assert metrics["bus_passengers"] == {
        "passengers": 160,  # S = 160
        "flights": 1,
        "of_parked_passengers": 320,
        "by_size": {
            "S": {"flights": 1, "passengers": 160},
            "M": {"flights": 0, "passengers": 0},
            "L": {"flights": 0, "passengers": 0},
        },
    }
    assert metrics["peak_demand"] == {"aircraft": 2, "first_reached_at": at(8), "stands": 2}  # C has no stand
