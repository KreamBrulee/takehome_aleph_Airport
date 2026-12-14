"""The hard rules must hold, whatever the ordering."""

from datetime import datetime, timedelta, timezone

import pytest

from stand_allocation import config
from stand_allocation.allocator import ORDERINGS, allocate
from stand_allocation.loader import load_flights, load_stands
from stand_allocation.models import Flight, Stand

PLB = Stand("P1", "PLB", "L")
REMOTE = Stand("R1", "REMOTE", "L")


def at(hour, minute=0):
    return datetime(2027, 1, 15, hour, minute, tzinfo=timezone.utc)


def parked(results):
    return sorted(r.flight.flight_id for r in results if r.stand_id)


@pytest.mark.parametrize(
    "gap, both_fit",
    [(config.BUFFER - timedelta(minutes=1), False), (config.BUFFER, True)],
)
def test_gap_between_aircraft_must_be_at_least_the_buffer(gap, both_fit):
    first = Flight("A", "S", at(8), at(9))
    second = Flight("B", "S", at(9) + gap, at(11))

    results = allocate([first, second], [PLB])

    assert parked(results) == (["A", "B"] if both_fit else ["A"])


def test_aircraft_never_goes_on_a_stand_that_is_too_small():
    stands = [Stand("S1", "PLB", "S"), Stand("M1", "REMOTE", "M")]

    (result,) = allocate([Flight("BIG", "L", at(8), at(9))], stands)

    assert result.stand_id is None
    assert "large enough" in result.reason


@pytest.mark.parametrize("ordering", ORDERINGS)
def test_hard_rules_hold_on_the_included_data(ordering):
    flights, _ = load_flights()
    stands = {stand.stand_id: stand for stand in load_stands()[0]}

    results = allocate(flights, list(stands.values()), ordering)

    assert len(results) == len(flights)  # every flight gets an answer
    for stand_id, stand in stands.items():
        booked = [r.flight for r in results if r.stand_id == stand_id]  # arrival order
        for flight in booked:
            assert config.SIZE_RANK[flight.fit_size] <= config.SIZE_RANK[stand.max_size]
        for earlier, later in zip(booked, booked[1:]):
            assert earlier.departure is not None  # otherwise nothing may follow it
            assert later.arrival - earlier.departure >= config.BUFFER


@pytest.mark.parametrize(
    "incomplete",
    [Flight("NOSIZE", None, at(8), at(11)), Flight("NOEND", "S", at(8), None)],
)
def test_incomplete_flight_is_remote_only_and_placed_last(incomplete):
    complete = Flight("FULL", "S", at(9), at(10))

    assert parked(allocate([incomplete], [PLB])) == []
    # It arrives first, but the complete flight still gets the only remote stand.
    assert parked(allocate([incomplete, complete], [REMOTE])) == ["FULL"]


@pytest.mark.parametrize(
    "ordering, expected", [("fcfs", ["A"]), ("sjf", ["B", "C"]), ("edf", ["B", "C"])]
)
def test_the_example_in_the_readme(ordering, expected):
    flights = [
        Flight("A", "S", at(8), at(11)),
        Flight("B", "S", at(8, 10), at(9)),
        Flight("C", "S", at(9, 20), at(10, 30)),
    ]

    assert parked(allocate(flights, [PLB], ordering)) == expected
