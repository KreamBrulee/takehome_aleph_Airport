"""Figures computed from an allocation.

All of them cover the accepted flights, which arrive inside the planning window.
Rates are fractions from 0 to 1, and None when there is nothing to divide by.
"""

from datetime import timedelta

from stand_allocation import config
from stand_allocation.models import Allocation, Stand


def compute_metrics(results: list[Allocation], stands: list[Stand]) -> dict:
    return {
        "assigned_rate": assigned_rate(results),
        "PLB_rate": plb_rate(results, stands),
        "stand_utilization": stand_utilization(results, stands),
        "peak_demand": peak_demand(results, stands),
    }


def assigned_rate(results: list[Allocation]) -> dict:
    """How many flights got a stand, and how many were left without one."""
    assigned = sum(result.stand_id is not None for result in results)
    return {
        "rate": _ratio(assigned, len(results)),
        "assigned": assigned,
        "unassigned": len(results) - assigned,
    }


def plb_rate(results: list[Allocation], stands: list[Stand]) -> dict:
    """Share of all accepted flights that got a passenger loading bridge."""
    plb_ids = {stand.stand_id for stand in stands if stand.stand_type == "PLB"}
    on_plb = sum(result.stand_id in plb_ids for result in results)
    return {"rate": _ratio(on_plb, len(results)), "on_plb": on_plb, "flights": len(results)}


def stand_utilization(results: list[Allocation], stands: list[Stand]) -> dict:
    """For each stand type: time occupied inside the window / time available."""
    window = config.WINDOW_END - config.WINDOW_START
    utilization = {}
    for stand_type in config.STAND_TYPES:
        stand_ids = {s.stand_id for s in stands if s.stand_type == stand_type}
        occupied = sum(
            (_time_in_window(r) for r in results if r.stand_id in stand_ids),
            timedelta(),
        )
        utilization[stand_type] = _ratio(occupied, len(stand_ids) * window)
    return utilization


def peak_demand(results: list[Allocation], stands: list[Stand]) -> dict:
    """Most aircraft on the ground at once, with or without a stand."""
    flights = [result.flight for result in results]
    peak, peak_time = 0, None
    # The count only goes up when an aircraft arrives, so checking arrivals is enough.
    for time in sorted(flight.arrival for flight in flights):
        on_ground = sum(
            f.arrival <= time and (f.departure is None or time < f.departure)
            for f in flights
        )
        if on_ground > peak:
            peak, peak_time = on_ground, time
    return {"aircraft": peak, "first_reached_at": peak_time, "stands": len(stands)}


def _time_in_window(result: Allocation) -> timedelta:
    """Time on the stand up to the end of the window. The buffer is not counted."""
    departure = result.flight.departure
    end = config.WINDOW_END if departure is None else min(departure, config.WINDOW_END)
    return end - result.flight.arrival


def _ratio(part, whole) -> float | None:
    return round(part / whole, 3) if whole else None
