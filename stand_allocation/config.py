"""All settings in one place, so a rule change means editing only this file."""

from datetime import datetime, timedelta, timezone
from pathlib import Path

# Input files, found relative to the project root so the code runs from any folder.
DATA_DIR = Path(__file__).resolve().parent.parent / "data"
STANDS_FILE = DATA_DIR / "stands.csv"
FLIGHTS_FILE = DATA_DIR / "flights.csv"

# Planning window. All times are UTC.
WINDOW_START = datetime(2027, 1, 15, 6, 0, tzinfo=timezone.utc)
WINDOW_END = datetime(2027, 1, 15, 12, 0, tzinfo=timezone.utc)

# Minimum gap between one aircraft leaving a stand and the next arriving on it.
BUFFER = timedelta(minutes=15)

# A bigger number is a bigger aircraft.
# An aircraft fits a stand if its rank is not above the stand's rank.
SIZE_RANK = {"S": 1, "M": 2, "L": 3}

STAND_TYPES = ("PLB", "REMOTE")

# Typical aircraft for each size, and the passengers it carries on a typical flight:
# S is a Boeing 737 (about 160), M a Boeing 747 (about 410), L an Airbus A380 (about 520).
# These are rough, typical figures, not real data. A flight with no size counts as L.
PASSENGERS_PER_SIZE = {"S": 160, "M": 410, "L": 520}

# Order in which flights are given stands: "fcfs", "sjf" or "edf".
ORDERING = "fcfs"
