"""No bad row may get through, and none may disappear without a reason."""

import pytest

from stand_allocation import config
from stand_allocation.loader import load_flights

HEADER = "flight_id,aircraft_size,arrival_time,departure_time"
DAY = "2027-01-15T"
GOOD_ROW = f"OK1,S,{DAY}07:00:00Z,{DAY}08:00:00Z"


@pytest.mark.parametrize(
    "row, action, reason",
    [
        (f",S,{DAY}09:00:00Z,{DAY}10:00:00Z", "dropped", "flight_id is missing"),
        (f"OK1,S,{DAY}07:30:00Z,{DAY}09:00:00Z", "dropped", "overlaps the visit"),
        (f"A1,XL,{DAY}09:00:00Z,{DAY}10:00:00Z", "dropped", "unknown aircraft_size"),
        (f"A1,S,,{DAY}10:00:00Z", "dropped", "arrival time is missing"),
        (f"A1,S,{DAY}09:00:00Z,{DAY}08:00:00Z", "dropped", "not after arrival"),
        (f"A1,S,{DAY}09:00:00Z,{DAY}25:99:00Z", "dropped", "not a valid time"),
        (f"A1,S,{DAY}12:00:00Z,{DAY}13:00:00Z", "dropped", "outside the planning window"),
        (f"A1,S,{DAY}09:00:00Z,{DAY}10:00:00Z,extra", "dropped", "more values"),
        (f"A1, s ,{DAY}09:00:00Z,{DAY}10:00:00Z", "fixed", "changed to 'S'"),
        (f"A1,,{DAY}09:00:00Z,{DAY}10:00:00Z", "kept", "size is missing"),
        (f"A1,S,{DAY}09:00:00Z,", "kept", "departure time is missing"),
    ],
)
def test_problem_row_gets_an_action_and_a_reason(tmp_path, row, action, reason):
    path = tmp_path / "flights.csv"
    path.write_text(f"{HEADER}\n{GOOD_ROW}\n{row}\n")

    flights, issues = load_flights(path)

    assert [(issue.line, issue.action) for issue in issues] == [(3, action)]
    assert reason in "; ".join(issues[0].reasons)
    assert len(flights) == (1 if action == "dropped" else 2)


def test_same_flight_may_visit_again_if_the_times_do_not_overlap(tmp_path):
    path = tmp_path / "flights.csv"
    path.write_text(f"{HEADER}\n{GOOD_ROW}\nOK1,S,{DAY}09:00:00Z,{DAY}10:00:00Z\n")

    flights, issues = load_flights(path)

    assert (len(flights), issues) == (2, [])


def test_every_row_of_the_included_data_is_accounted_for():
    rows = config.FLIGHTS_FILE.read_text().strip().splitlines()[1:]

    flights, issues = load_flights()
    dropped = [issue for issue in issues if issue.action == "dropped"]

    assert (len(flights), len(dropped)) == (22, 7)
    assert len(flights) + len(dropped) == len(rows)
