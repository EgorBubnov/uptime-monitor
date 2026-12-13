from fastapi import FastAPI

from app.monitors import Monitor, MonitorCreate, create_monitor

app = FastAPI(title="Uptime Monitor")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/monitors", status_code=201)
def add_monitor(data: MonitorCreate) -> Monitor:
    return create_monitor(data)
