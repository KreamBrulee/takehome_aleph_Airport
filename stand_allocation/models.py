"""The records that move between the loader, the allocator and the API."""

from dataclasses import dataclass
from datetime import datetime

from stand_allocation import config


@dataclass(frozen=True)
class Stand:
    stand_id: str
    stand_type: str  # one of config.STAND_TYPES
    max_size: str  # a key of config.SIZE_RANK


@dataclass(frozen=True)
class Flight:
    flight_id: str
    aircraft_size: str | None  # a key of config.SIZE_RANK; None means not given
    arrival: datetime
    departure: datetime | None  # None means the departure time is not known yet

    @property
    def fit_size(self) -> str:
        """The size to use when checking a stand. Unknown counts as the largest."""
        return self.aircraft_size or max(config.SIZE_RANK, key=config.SIZE_RANK.get)


@dataclass(frozen=True)
class DataIssue:
    file: str
    line: int  # line number in the CSV file; the header is line 1
    record_id: str  # flight_id or stand_id, empty if the row has none
    action: str  # "dropped", "fixed" or "kept"
    reasons: list[str]


@dataclass(frozen=True)
class Allocation:
    flight: Flight
    stand_id: str | None  # None means unassigned
    reason: str | None  # why it is unassigned; None when it has a stand
