# Airport stand allocation

Reads a list of airport stands and a list of aircraft visits, checks the data,
and assigns each flight to a stand. Results are served by a small HTTP API and
held in memory; there is no database.

## Current status

| Part | Status |
|---|---|
| Input data (test set) | Done |
| Settings | Done |
| Loading and data checks | Done |
| Stand allocation | Done |
| API | Done |
| Metrics | Done |
| Tests | Done |

# Decisions and work (Use of AI)

| line | Decisions |
|---|---|
| 1 | Used simple CSV for easy data change and testing|
| 2 | Added extra POST function to choose and reload what dataset is used for flights|
| 3 | Kept flights that have missing departure or size, rest are discarded, since flight has to leave eventually and flight might have mis registered size so allocated last and missing size is treated as L and missing departures are relegated to remote since it might stay longer than usual|
| 4 | used Claude to make the loader.py applying previous logic |  
| 5 | Used dataclasses to make transfer of data of stands and flights easier |
| 6 | Used FastAPI instead of flask because I have more experience in and is used more often |
| 7 | also used Claude to build standard template for config, api routes and models (standard names and what they mean in the dataset and defaults)|
| 8 | While deciding the exact allocation algo, I realised some OS scheduling Algos could be used so added a POST that allows to change the allocation type at runtime between FCFS, SJF, EDF.
| 9 | needed another dataclass to store allocation data.
| 10 | Used Claude to generate the allocation script and first flight, stand CSV.
| 11 | The technical Documentation of this Readme (except this section) was also made with Claude but after testing implemented changes. 
| 12 | issue in deciding which allocation is best, if multiple small flights could use the PLB it reduces the cost of a Remote Stand, but it might cause starvation for the longer flights (in the real world aviation fuel is also expensive even though not mentioned here) |
| 13 | Claude made the metrics script based on these decisions,<br>PLB_rate: since the planner aims to reduce cost,<br>peak_demand: if max number of flights on the ground is low inefficiency comes from the algo,<br>stand_utilization: to show wrt time which stand type is used more,<br>assigned_rate: how many flights were left unassigned |
| 14 | used Claude to Generate Data with even more issues |
| 15 | Test cases were Generated and Suggested by Claude, on these factors: missing data/broken data, broken rules, metrics verification using small dataset, unknown request breakdown. 
| 16 | Realised a little late that an actuall flight can return aslong as the same flight id dosent overlap with another flight with the same id(the one in the CSV that is seen later is dropped)|
| 17 | Chose FCFS as default because it is simple to explain and change, though it can leave more flights unassigned |
| 18 | I rejected Claude's seeded data generator and its plan to drop flights with missing data. I wrote the POST route definitions, the decisions and the assumptions |

# Asumptions
|Line|assumptions|
|---|---|
| 1 | A flight with missing size isnt dropped but considerd L|
| 2 | If no Departure is given flight stays till 12:00|
| 3 | Delays are not considered, so a late departure could eat into the 15 min gap (happens in real life)|
| 4 | Flight is not rejected if departure is beyond 12:00 maybe |
| 5 | for SFJ and EDF, it is assumeed the whole 6hr schedule is known before hand (and NON-preemptive)|
| 6 | If a flight is not rejected even with missing data its priority is dropped|
| 7 | only stand types given in the situation are used, also all are considerd active|

## With one more day
- Try an allocation method that can revisit earlier choices, to leave fewer flights unassigned.
- Flag departures far beyond 12:00 as possible typos.
- Save the FCFS/SJF/EDF comparison as a script.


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

Run the tests:

```bash
pytest
```

Start the API:

```bash
uvicorn stand_allocation.api:app --reload
```

Interactive API docs are then at <http://127.0.0.1:8000/docs>.

With the server running, in a second terminal:

```bash
curl http://127.0.0.1:8000/allocations
curl -X POST http://127.0.0.1:8000/allocations/sjf
curl -X POST http://127.0.0.1:8000/flights/sample
```

## Project layout

| Path | Contents |
|---|---|
| `data/stands.csv`, `data/flights.csv` | Default input data |
| `data/flights_sample.csv` | Six rows for quick testing, loaded by name `sample` |
| `data/flights_data2.csv` | The six rows plus a repeated ID, loaded by name `data2` |
| `stand_allocation/config.py` | Settings: file paths, planning window, buffer, sizes, stand types, default ordering |
| `stand_allocation/models.py` | Record types: `Stand`, `Flight`, `DataIssue`, `Allocation` |
| `stand_allocation/loader.py` | Reads the CSV files and checks every row |
| `stand_allocation/allocator.py` | Gives each flight a stand, or a reason it has none |
| `stand_allocation/metrics.py` | Computes the figures returned by `/metrics` |
| `stand_allocation/api.py` | HTTP API (FastAPI) |
| `tests/` | `pytest` tests; `pytest.ini` lets them find the code |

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
| `flight_id` | Name such as `BQ891`; may repeat for visits that do not overlap |
| `aircraft_size` | `S`, `M` or `L`; may be empty if not yet known |
| `arrival_time` | When the aircraft reaches the stand |
| `departure_time` | When it leaves; may be empty if not yet known |

### How the data was chosen

**Stands:** the five from the assignment's example. Three have a bridge (one of
each size) and two are remote (`L` and `M`). This is few enough to check by
hand, and makes bridges scarce.

**Flights:** `flights.csv` has 29 rows, of which 22 are accepted.

- **Arrivals** run from 06:05 to 11:35, close enough together that up to six
  flights are due at once, one more than there are stands.
- **Ground times** grow with size, as larger aircraft take longer to turn
  around: `S` 40 to 45 minutes, `M` 70 to 85, `L` 100 to 145.
- **Sizes** of accepted flights: 8 `S`, 9 `M`, 4 `L` and 1 not given.
- **Problem rows** are mixed in by hand to exercise the data checks.

These are invented figures, not real airport data.

## Data checks

Every row is either accepted or dropped. Each issue records the file, the line
number (the header is line 1), the ID, the action taken and the reasons. A row
with several problems lists all of them.

| Problem | Action |
|---|---|
| ID missing | Dropped |
| Same flight ID as an accepted visit, with overlapping times | Dropped |
| Stand ID already used | Dropped |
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

All 5 stands load. Of the 29 rows in `flights.csv`, 22 are accepted and 7 are
dropped.

| Line | Flight | Result |
|---|---|---|
| 7 | (none) | Dropped: flight ID missing |
| 10 | DL902 | Dropped: size `XL` does not exist |
| 12 | AX798 | Dropped: overlaps the same flight on line 2 |
| 13 | LM517 | Fixed: size ` m ` changed to `M` |
| 18 | CZ411 | Dropped: departure is not after arrival |
| 21 | EV318 | Dropped: arrival time missing |
| 22 | HK209 | Kept: size missing, treated as `L` |
| 23 | NR415 | Dropped: departure time cannot be read |
| 26 | PT600 | Kept: departure time missing |
| 30 | MN802 | Dropped: arrives outside the window |

With each ordering:

| Ordering | Assigned | On PLB | Unassigned |
|---|---|---|---|
| `fcfs` | 18 of 22 | 12 | HM412, RV845, HK209, PT600 |
| `sjf` | 17 of 22 | 12 | BQ891, NP664, TW193, HK209, PT600 |
| `edf` | 18 of 22 | 12 | BQ891, NP664, HK209, PT600 |

`sjf` and `edf` leave large, long-staying aircraft without a stand.

## How allocation works

Flights are placed one at a time. Once placed, a flight is never moved.

**Rules that are never broken**

- The aircraft fits the stand.
- A stand holds one aircraft at a time.
- There are at least 15 minutes between one aircraft leaving a stand and the
  next arriving (`BUFFER` in `config.py`).

**Which flight goes first**

1. Flights with complete details, in the chosen ordering.
2. Flights with no size, in the chosen ordering.
3. Flights with no departure time, by arrival.

| Ordering | Places first |
|---|---|
| `fcfs` (default) | Earliest arrival |
| `sjf` | Shortest stay |
| `edf` | Earliest departure |

**Which stand it gets**

A PLB stand before a remote one, then the smallest stand that fits, so large
stands stay free. A flight with no size or no departure time may only use a
remote stand. A flight with no size is treated as `L`, and a flight with no
departure time holds its stand from arrival onwards. If no stand is possible,
the flight is unassigned and the reason is returned.

**A case it handles badly**

With one stand and three flights:

| Flight | On the ground |
|---|---|
| A | 08:00 to 11:00 |
| B | 08:10 to 09:00 |
| C | 09:20 to 10:30 |

`fcfs` gives the stand to A, leaving B and C unassigned. Parking B and then C
would serve two flights instead of one. `sjf` and `edf` do that here, but no
ordering guarantees the fewest unassigned flights in every case.

## API

| Endpoint | Returns |
|---|---|
| `GET /allocations` | The ordering in use, and every flight with its stand or the reason it has none |
| `POST /allocations/{type_id}` | Switches the ordering to `fcfs`, `sjf` or `edf`, and returns assigned and unassigned counts |
| `GET /stands/{stand_id}` | The stand and its flights, in arrival order |
| `GET /data-issues` | Rows that were dropped, fixed or flagged |
| `POST /flights/{dataset_id}` | Loads `data/flights_<dataset_id>.csv` without restarting |
| `GET /metrics` | The ordering, the planning window and the five metrics below |

An unknown stand or dataset returns `404`; an unknown ordering, a badly formed
dataset name or a wrong file header returns `400`. Restarting the server goes
back to `flights.csv` and `fcfs`.

## Metrics

All five cover the accepted flights, which are those arriving from 06:00 up to,
but not including, 12:00 UTC. Dropped rows are not counted; see
`/data-issues`. The figures follow the current dataset and ordering. Rates are
fractions, so `0.333` means 33%.

| Metric | What it measures | Why a planner cares |
|---|---|---|
| `assigned_rate` | Flights with a stand divided by all accepted flights, with the assigned and unassigned counts | Unassigned aircraft have nowhere to park and need action |
| `PLB_rate` | Flights on a PLB stand divided by all accepted flights | Shows how many get a bridge. The rest need a bus or have no stand |
| `stand_utilization` | Time occupied divided by time available from 06:00 to 12:00, for PLB and remote stands separately | Shows whether bridges stand empty while remote stands are busy |
| `peak_demand` | The most aircraft on a stand at once, when that first happens, and the number of stands | Shows how close the stands came to being full |
| `bus_passengers` | Passengers on flights parked on a remote stand, who must take a bus or shuttle, with the number of flights, the total for all parked flights and a breakdown by aircraft size | Bus trips cost money and annoy passengers; this is the cost bridges are meant to avoid |

**How they are counted**

- `PLB_rate` counts flights; `stand_utilization` counts time.
- Time after 12:00 is left out of `stand_utilization`. A flight with no
  departure time counts as parked until 12:00.
- The 15-minute gap between aircraft does not count as occupied.
- `bus_passengers` uses `PASSENGERS_PER_SIZE` in `config.py`. Each size stands
  for a typical aircraft: `S` is a Boeing 737 (160 passengers), `M` a Boeing 747
  (410) and `L` an Airbus A380 (520). These are rough typical loads, not real
  data. A flight with no size counts as `L`, in the total and in the `L` line of
  the breakdown `by_size`. Unassigned flights are not counted, since they are
  not on the ground.
- `peak_demand` counts only flights that have a stand (an unassigned flight is
  not on the ground), so it can never go above the number of stands. It ignores
  the gap between aircraft. A peak equal to the number of stands means every
  stand was in use at once.

## Tests

The tests protect three promises: no hard rule is broken, no row is silently
lost, and the figures are right.

| File | What it checks | Why it matters |
|---|---|---|
| `test_loader.py` | Each kind of problem row is dropped, fixed or kept with a reason, and every row of `flights.csv` is accounted for | Planners must be able to see what happened to each row |
| `test_allocator.py` | The 15-minute gap, stand sizes, no overlaps under all three orderings, incomplete flights going last and to remote stands, and the example above | These rules must never be broken |
| `test_metrics.py` | All five metrics against a case worked out by hand | Planners act on these figures |
| `test_api.py` | Unknown stands, datasets and orderings are refused with `404` or `400` | A bad request should get a clear error |

Most tests make their own few rows. Two read `data/flights.csv`: the row count
(22 accepted, 7 dropped) must be updated if that file changes, while the check
for overlaps works on any data.

The run shows one deprecation warning from the web framework about `httpx`; it
does not affect the results.
