from fastapi import FastAPI

from app.monitors import Monitor, MonitorCreate, create_monitor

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
