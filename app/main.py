from fastapi import FastAPI, HTTPException

from app.incidents import list_incidents
from app.monitors import (
    Monitor, MonitorCreate, MonitorStatus, create_monitor, delete_monitor,
    get_monitor, list_monitors, update_monitor,
)

from app.notifications import ChannelCreate, register_channel

from app.reports import router as reports_router

app = FastAPI(title="Uptime Monitor")
app.include_router(reports_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/monitors", status_code=201)
def add_monitor(data: MonitorCreate) -> Monitor:
    return create_monitor(data)


@app.post("/notification-channels")
def add_channel(data: ChannelCreate) -> dict[str, int]:
    return {"id": register_channel(data.webhook_url)}


@app.get("/monitors")
def show_monitors() -> list[MonitorStatus]:
    return list_monitors()


@app.get("/monitors/{monitor_id}")
def show_monitor(monitor_id: int) -> MonitorStatus:
    monitor = get_monitor(monitor_id)
    if monitor is None:
        raise HTTPException(status_code=404, detail="Monitor not found")
    return monitor


@app.put("/monitors/{monitor_id}")
def edit_monitor(monitor_id: int, data: MonitorCreate) -> MonitorStatus:
    monitor = update_monitor(monitor_id, data)
    if monitor is None:
        raise HTTPException(status_code=404, detail="Monitor not found")
    return monitor


@app.delete("/monitors/{monitor_id}", status_code=204)
def remove_monitor(monitor_id: int):
    if not delete_monitor(monitor_id):
        raise HTTPException(status_code=404, detail="Monitor not found")


@app.get("/monitors/{monitor_id}/incidents")
def show_incidents(monitor_id: int) -> list[dict]:
    incidents = list_incidents(monitor_id)
    if incidents is None:
        raise HTTPException(status_code=404, detail="Monitor not found")
    return incidents
