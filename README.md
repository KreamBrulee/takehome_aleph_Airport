# Airport stand allocation

Reads a list of airport stands and a list of aircraft visits, checks the data,
and (once built) assigns each flight to a stand.

## Current status

| Part | Status |
|---|---|
| Input data (test set) | Done |
| Settings | Done |
| Loading and data checks | Done |
| API | Routes defined, all return `501 Not built yet` |
| Stand allocation | Not built |
| Metrics | Not built |
| Tests | Not written |

# Decisions and work (Use of AI)

| line | Decisions |
|---|---|
| 1 | Used simple CSV for easy data change and testing|
| 2 | Added extra POST funtion to choose adn reload what dataset is used for flights|
| 3 | Kept flights that have missing departure or size, rrest are discarded, since flisght has to leave eventually and flight might have mis registerd size so allocated last and missing size is trated as L and missing departures are relegated to remote since it might stay longer than usual|
| 4 | used Claude to make the loader.py applying previous logic |  
| 5 | Used dataclasses to make transfer of data of stands and flights easier |
| 6 | Used FastAPI insted of flask becasue i have more experience in and is used more often |
| 7 | also used Claude to build standard templte for config, api routes and models (standard names and what they mean in the dataset and defaults)|

## Setup

Needs Python 3.10 or newer (developed on 3.13).

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

The data files are fixed CSV files included in the repository, so there is no
generation step.

## Running

Run these from the project root.

Check the flight data and print every issue found:

```bash
python -c "from stand_allocation.loader import load_flights; print(*load_flights()[1], sep='\n')"
```

Start the API:

```bash
uvicorn stand_allocation.api:app --reload
```

Interactive API docs are then at <http://127.0.0.1:8000/docs>.

## Project layout

| Path | Contents |
|---|---|
| `data/stands.csv`, `data/flights.csv` | Input data |
| `stand_allocation/config.py` | Settings: file paths, planning window, buffer, sizes, stand types |
| `stand_allocation/models.py` | Record types: `Stand`, `Flight`, `DataIssue` |
| `stand_allocation/loader.py` | Reads the CSV files and checks every row |
| `stand_allocation/api.py` | HTTP API (FastAPI) |

## Input files

All times are UTC, written like `2027-01-15T06:05:00Z`. The planning window is
06:00 to 12:00 UTC on 2027-01-15.

**`stands.csv`**

| Column | Values |
|---|---|
| `stand_id` | Unique name, such as `C01` |
| `stand_type` | `PLB` (passenger loading bridge) or `REMOTE` |
| `max_size` | `S`, `M` or `L`: the largest aircraft the stand takes |

**`flights.csv`**

| Column | Values |
|---|---|
| `flight_id` | Unique name, such as `BQ891` |
| `aircraft_size` | `S`, `M` or `L`; may be empty if not yet known |
| `arrival_time` | When the aircraft reaches the stand |
| `departure_time` | When it leaves; may be empty if not yet known |

## Data checks

Every row is either accepted or dropped. Each issue records the file, the line
number (the header is line 1), the ID, the action taken and the reasons. A row
with several problems lists all of them.

| Problem | Action |
|---|---|
| ID missing | Dropped |
| ID already used by an accepted row | Dropped |
| Aircraft size unknown, such as `XL` | Dropped |
| Stand size missing or unknown | Dropped |
| Unknown stand type | Dropped |
| Arrival time missing | Dropped |
| Time not in the expected format | Dropped |
| Departure not after arrival | Dropped |
| Arrival before 06:00, or at or after 12:00 | Dropped |
| More values than the header | Dropped |
| Departure time missing | **Kept**, and reported |
| Aircraft size missing | **Kept**, reported, and treated as `L` |
| Extra spaces, or lower case in an ID, size or type | **Fixed**, and reported |

A flight that arrives inside the window and departs after 12:00 is accepted.

A missing column in the header stops loading with an error that names it.

### Result on the included data

All 5 stands load. Of the 6 flights, 3 are accepted and 3 are dropped.

| Line | Flight | Result |
|---|---|---|
| 2 | (none) | Dropped: flight ID missing |
| 3 | BQ891 | Kept: size missing, treated as `L` |
| 4 | AX132 | Dropped: arrival time missing |
| 5 | CZ411 | Kept: departure time missing |
| 6 | DL902 | Dropped: arrival time missing |
| 7 | EV318 | Accepted, no issues |

## API

| Endpoint | Will return |
|---|---|
| `GET /allocations` | Every flight with its stand, or why it has none |
| `GET /stands/{stand_id}` | The flights on one stand, in time order |
| `GET /metrics` | Figures computed from the allocation |
| `GET /data-issues` | Rows that were dropped, fixed or flagged |
| `POST /flights/{dataset_id}` | Switches to `data/flights_<dataset_id>.csv` without restarting |

None of these return data yet.
