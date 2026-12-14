from fastapi import FastAPI, HTTPException

app = FastAPI(title="Stand allocation")

NOT_BUILT = HTTPException(status_code=501, detail="Not built yet")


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
    raise NOT_BUILT

@app.post("/flights/{dataset_id}")
def post_flights(dataset_id: str):
    raise NOT_BUILT