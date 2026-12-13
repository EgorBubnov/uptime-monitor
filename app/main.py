from fastapi import FastAPI

app = FastAPI(title="Uptime Monitor")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
