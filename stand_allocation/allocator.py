"""Give each flight a stand, or a reason why it has none.

Flights are placed one at a time and never moved again. Hard rules: the
aircraft fits the stand, one aircraft at a time, and the buffer between them.
"""

from datetime import datetime, timezone

from stand_allocation import config
from stand_allocation.models import Allocation, Flight, Stand

PREFERRED_STAND_TYPE = "PLB"
FALLBACK_STAND_TYPE = "REMOTE"

# Used as the end of a stay when the departure is unknown: the stand is never freed.
NO_END = datetime.max.replace(tzinfo=timezone.utc)

# What each ordering sorts by; the smallest value is placed first.
ORDERINGS = {
    "fcfs": lambda flight: flight.arrival,  # first come, first served
    "sjf": lambda flight: flight.departure - flight.arrival,  # shortest stay
    "edf": lambda flight: flight.departure,  # earliest departure
}


def allocate(
    flights: list[Flight], stands: list[Stand], ordering: str = config.ORDERING
) -> list[Allocation]:
    """Return one Allocation per flight, in arrival order."""
    order_by = ORDERINGS[ordering]
    preferred_stands = sorted(stands, key=_stand_preference)
    bookings: dict[str, list[Flight]] = {stand.stand_id: [] for stand in stands}
    results = []

    for flight in sorted(flights, key=lambda f: _queue_position(f, order_by)):
        stand = next(
            (s for s in preferred_stands
             if _allowed(flight, s) and _is_free(flight, bookings[s.stand_id])),
            None,
        )
        if stand is None:
            results.append(Allocation(flight, None, _why_unassigned(flight, stands)))
        else:
            bookings[stand.stand_id].append(flight)
            results.append(Allocation(flight, stand.stand_id, None))

    return sorted(results, key=lambda r: (r.flight.arrival, r.flight.flight_id))


def _is_incomplete(flight: Flight) -> bool:
    return flight.aircraft_size is None or flight.departure is None


def _queue_position(flight: Flight, order_by) -> tuple:
    """Complete flights first, then unknown size, then unknown departure."""
    if flight.departure is None:
        # There is no departure to sort by, so these always go by arrival.
        group, rank = 2, flight.arrival
    else:
        group, rank = (1 if flight.aircraft_size is None else 0), order_by(flight)
    # Arrival and ID break ties, so the same input gives the same result.
    return group, rank, flight.arrival, flight.flight_id


def _stand_preference(stand: Stand) -> tuple:
    """PLB first, then the smallest stand, to keep big ones free."""
    return (
        stand.stand_type != PREFERRED_STAND_TYPE,  # False sorts before True
        config.SIZE_RANK[stand.max_size],
        stand.stand_id,
    )


def _allowed(flight: Flight, stand: Stand) -> bool:
    """Is this stand big enough, and of a type this flight may use?"""
    if _is_incomplete(flight) and stand.stand_type != FALLBACK_STAND_TYPE:
        return False
    return config.SIZE_RANK[flight.fit_size] <= config.SIZE_RANK[stand.max_size]


def _is_free(flight: Flight, booked: list[Flight]) -> bool:
    """Is there at least the buffer between this flight and every booking?"""
    return all(
        flight.arrival - _end(other) >= config.BUFFER
        or other.arrival - _end(flight) >= config.BUFFER
        for other in booked
    )


def _end(flight: Flight) -> datetime:
    return NO_END if flight.departure is None else flight.departure


def _why_unassigned(flight: Flight, stands: list[Stand]) -> str:
    kind = "remote stand" if _is_incomplete(flight) else "stand"
    if not any(_allowed(flight, stand) for stand in stands):
        reason = f"no {kind} is large enough"
    else:
        reason = f"no suitable {kind} is free, including the gap between aircraft"

    if flight.departure is None:
        reason += " (departure unknown, so the stand must stay free from arrival onwards)"
    if flight.aircraft_size is None:
        reason += " (size unknown, so treated as the largest)"
    return reason
