from fastapi import FastAPI, HTTPException

from app.monitors import Monitor, MonitorCreate, MonitorStatus, create_monitor, get_monitor, list_monitors

from app.notifications import ChannelCreate, register_channel

app = FastAPI(title="Uptime Monitor")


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
