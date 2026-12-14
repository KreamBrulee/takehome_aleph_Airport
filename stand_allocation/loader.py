"""Read the CSV files and check every row.

Each row is either accepted or dropped. Anything dropped, changed or unusual
is returned as a DataIssue with a reason a planner can read.
"""

import csv
import re
from datetime import datetime, timezone
from pathlib import Path

from stand_allocation import config
from stand_allocation.models import DataIssue, Flight, Stand

TIME_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
STAND_COLUMNS = ("stand_id", "stand_type", "max_size")
FLIGHT_COLUMNS = ("flight_id", "aircraft_size", "arrival_time", "departure_time")


def dataset_path(dataset_id: str) -> Path:
    """The flight file for a dataset name: "test" means data/flights_test.csv."""
    # Only plain names are allowed, so a request cannot reach files outside data/.
    if not re.fullmatch(r"[A-Za-z0-9_-]+", dataset_id):
        raise ValueError("dataset name may only use letters, numbers, - and _")
    return config.DATA_DIR / f"flights_{dataset_id}.csv"


def load_stands(path: Path = config.STANDS_FILE) -> tuple[list[Stand], list[DataIssue]]:
    stands, issues = [], []
    seen_ids: dict[str, int] = {}  # stand_id -> line it was first accepted on

    for line, row in _read_rows(path, STAND_COLUMNS):
        values, fixes = _clean(row, STAND_COLUMNS)
        stand_id = values["stand_id"]
        problems = _stand_problems(row, values, seen_ids)

        if problems:
            issues.append(DataIssue(path.name, line, stand_id, "dropped", problems))
            continue

        stands.append(Stand(stand_id, values["stand_type"], values["max_size"]))
        seen_ids[stand_id] = line
        if fixes:
            issues.append(DataIssue(path.name, line, stand_id, "fixed", fixes))

    return stands, issues


def load_flights(path: Path = config.FLIGHTS_FILE) -> tuple[list[Flight], list[DataIssue]]:
    flights, issues = [], []
    seen_ids: dict[str, int] = {}  # flight_id -> line it was first accepted on

    for line, row in _read_rows(path, FLIGHT_COLUMNS):
        values, fixes = _clean(row, FLIGHT_COLUMNS)
        flight_id = values["flight_id"]
        problems = _flight_problems(row, values, seen_ids)
        arrival = _parse_time(values, "arrival_time", problems)
        departure = _parse_time(values, "departure_time", problems)
        problems += _time_problems(values, arrival, departure)

        if problems:
            issues.append(DataIssue(path.name, line, flight_id, "dropped", problems))
            continue

        size = values["aircraft_size"] or None
        flights.append(Flight(flight_id, size, arrival, departure))
        seen_ids[flight_id] = line

        notes = list(fixes)
        if size is None:
            notes.append("aircraft size is missing; treated as the largest size until confirmed")
        if departure is None:
            notes.append("departure time is missing; a stand is held with no end time")
        if notes:
            action = "fixed" if fixes else "kept"
            issues.append(DataIssue(path.name, line, flight_id, action, notes))

    return flights, issues


def _read_rows(path: Path, columns: tuple[str, ...]):
    """Yield (line number, row). Fails loudly if the header is wrong."""
    # utf-8-sig also accepts files saved by Excel, which start with a hidden mark.
    with path.open(newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        missing = [name for name in columns if name not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"{path.name} is missing columns: {', '.join(missing)}")
        for row in reader:
            yield reader.line_num, row


def _clean(row: dict, columns: tuple[str, ...]) -> tuple[dict[str, str], list[str]]:
    """Trim spaces, and upper-case everything except times."""
    values, fixes = {}, []
    for column in columns:
        original = row[column] or ""  # None when the row is too short
        cleaned = original.strip()
        if not column.endswith("_time"):
            cleaned = cleaned.upper()
        if cleaned != original:
            fixes.append(f"{column} {original!r} changed to {cleaned!r}")
        values[column] = cleaned
    return values, fixes


def _shape_problems(row: dict) -> list[str]:
    # csv.DictReader puts values beyond the header under the key None.
    return ["row has more values than the header"] if None in row else []


def _stand_problems(row: dict, values: dict, seen_ids: dict) -> list[str]:
    problems = _shape_problems(row)
    stand_id, stand_type, size = (values[column] for column in STAND_COLUMNS)

    if not stand_id:
        problems.append("stand_id is missing")
    elif stand_id in seen_ids:
        problems.append(f"stand_id already used on line {seen_ids[stand_id]}")
    if stand_type not in config.STAND_TYPES:
        problems.append(f"unknown stand_type {stand_type!r}")
    if size not in config.SIZE_RANK:
        problems.append(f"unknown max_size {size!r}")
    return problems


def _flight_problems(row: dict, values: dict, seen_ids: dict) -> list[str]:
    """Checks on everything except the times."""
    problems = _shape_problems(row)
    flight_id, size = values["flight_id"], values["aircraft_size"]

    if not flight_id:
        problems.append("flight_id is missing")
    elif flight_id in seen_ids:
        problems.append(f"flight_id already used on line {seen_ids[flight_id]}")
    # An empty size is allowed; a size that does not exist is not.
    if size and size not in config.SIZE_RANK:
        problems.append(f"unknown aircraft_size {size!r}")
    return problems


def _parse_time(values: dict, column: str, problems: list[str]) -> datetime | None:
    """Return the time, or None if it is empty or unreadable."""
    text = values[column]
    if not text:
        return None
    try:
        return datetime.strptime(text, TIME_FORMAT).replace(tzinfo=timezone.utc)
    except ValueError:
        problems.append(f"{column} {text!r} is not a valid time like 2027-01-15T06:05:00Z")
        return None


def _time_problems(values: dict, arrival: datetime | None, departure: datetime | None) -> list[str]:
    # An empty departure is allowed; an empty arrival is not.
    problems = []
    if not values["arrival_time"]:
        problems.append("arrival time is missing")
    if arrival is None:
        return problems
    if not config.WINDOW_START <= arrival < config.WINDOW_END:
        problems.append("arrival is outside the planning window")
    if departure is not None and departure <= arrival:
        problems.append("departure is not after arrival")
    return problems
