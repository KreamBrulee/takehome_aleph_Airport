from pathlib import Path

from fastapi import FastAPI, HTTPException

from stand_allocation import config
from stand_allocation.loader import dataset_path, load_flights, load_stands

app = FastAPI(title="Stand allocation")

NOT_BUILT = HTTPException(status_code=501, detail="Not built yet")


def read_data(flights_file: Path) -> dict:
    """Load both files. The result is held in memory until replaced."""
    stands, stand_issues = load_stands()
    flights, flight_issues = load_flights(flights_file)
    return {"stands": stands, "flights": flights, "issues": stand_issues + flight_issues}


data = read_data(config.FLIGHTS_FILE)  # loaded once, when the server starts


@app.get("/allocations")
def get_allocations():
    raise NOT_BUILT


@app.get("/stands/{stand_id}")
def get_stand(stand_id: str):
    raise NOT_BUILT


@app.get("/metrics")
def get_metrics():
    raise NOT_BUILT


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
