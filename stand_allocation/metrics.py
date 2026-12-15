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
        "bus_passengers": bus_passengers(results, stands),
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
    """Most aircraft on a stand at once. A flight without a stand is not on the ground."""
    flights = [result.flight for result in results if result.stand_id is not None]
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


def bus_passengers(results: list[Allocation], stands: list[Stand]) -> dict:
    """Passengers who need a bus because their flight is on a remote stand.

    Unassigned flights are not counted: they are not on the ground, so nobody boards.
    """
    remote_ids = {s.stand_id for s in stands if s.stand_type == "REMOTE"}
    on_remote = [r.flight for r in results if r.stand_id in remote_ids]
    by_bus = sum(config.PASSENGERS_PER_SIZE[f.fit_size] for f in on_remote)
    everyone = sum(
        config.PASSENGERS_PER_SIZE[r.flight.fit_size] for r in results if r.stand_id is not None
    )
    by_size = {}
    for size, per_flight in config.PASSENGERS_PER_SIZE.items():
        count = sum(f.fit_size == size for f in on_remote)
        by_size[size] = {"flights": count, "passengers": count * per_flight}
    return {
        "passengers": by_bus,
        "flights": len(on_remote),
        "of_parked_passengers": everyone,
        "by_size": by_size,  # a flight with no size is counted under L
    }


def _time_in_window(result: Allocation) -> timedelta:
    """Time on the stand up to the end of the window. The buffer is not counted."""
    departure = result.flight.departure
    end = config.WINDOW_END if departure is None else min(departure, config.WINDOW_END)
    return end - result.flight.arrival


def _ratio(part, whole) -> float | None:
    return round(part / whole, 3) if whole else None
