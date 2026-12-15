from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles

from stand_allocation import config
from stand_allocation.allocator import ORDERINGS, allocate
from stand_allocation.loader import dataset_path, load_flights, load_stands
from stand_allocation.metrics import compute_metrics

app = FastAPI(title="Stand allocation")


def read_data(flights_file: Path) -> dict:
    """Load both files. The result is held in memory until replaced."""
    stands, stand_issues = load_stands()
    flights, flight_issues = load_flights(flights_file)
    return {"stands": stands, "flights": flights, "issues": stand_issues + flight_issues}


data = read_data(config.FLIGHTS_FILE)  # loaded once, when the server starts
ordering = config.ORDERING  # changed by POST /allocations/{type_id}


def current_allocations():
    """Worked out on each request, so it always matches the data and ordering."""
    return allocate(data["flights"], data["stands"], ordering)


@app.get("/allocations")
def get_allocations():
    return {"ordering": ordering, "allocations": current_allocations()}

@app.post("/allocations/{type_id}")
def post_allocations(type_id: str):
    global ordering
    name = type_id.lower()
    if name not in ORDERINGS:
        raise HTTPException(400, f"Unknown ordering {type_id!r}; use one of {', '.join(ORDERINGS)}")
    ordering = name
    results = current_allocations()
    parked = sum(result.stand_id is not None for result in results)
    return {"ordering": ordering, "assigned": parked, "unassigned": len(results) - parked}


@app.get("/stands/{stand_id}")
def get_stand(stand_id: str):
    stand = next((s for s in data["stands"] if s.stand_id == stand_id.upper()), None)
    if stand is None:
        raise HTTPException(404, f"No stand called {stand_id!r}")
    # current_allocations() is already in arrival order.
    flights = [a.flight for a in current_allocations() if a.stand_id == stand.stand_id]
    return {"stand": stand, "ordering": ordering, "flights": flights}


@app.get("/metrics")
def get_metrics():
    return {
        "ordering": ordering,
        "window": {"start": config.WINDOW_START, "end": config.WINDOW_END},
        **compute_metrics(current_allocations(), data["stands"]),
    }


@app.get("/data-issues")
def get_data_issues():
    return data["issues"]


@app.post("/flights/{dataset_id}")
def post_flights(dataset_id: str):
    global data
    try:
        data = read_data(dataset_path(dataset_id))
    except FileNotFoundError:
        raise HTTPException(404, f"No flight file for dataset {dataset_id!r}")
    except ValueError as error:  # bad name or wrong header
        raise HTTPException(400, str(error))
    return {"flights": len(data["flights"]), "issues": len(data["issues"])}


# Simple front end, opened at /ui. Mounted last so it never hides an API route.
app.mount("/ui", StaticFiles(directory=Path(__file__).parent.parent / "frontend", html=True), name="ui")
