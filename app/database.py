import os
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import URL, create_engine


def database_url() -> URL:
    load_dotenv(Path(__file__).resolve().parents[1] / ".env")
    return URL.create(
        "postgresql+psycopg",
        username="uptime",
        password=os.environ["POSTGRES_PASSWORD"],
        host=os.getenv("POSTGRES_HOST", "127.0.0.1"),
        port=int(os.getenv("POSTGRES_PORT", "5432")),
        database=os.getenv("POSTGRES_DB", "uptime_monitor"),
    )


@lru_cache
def get_engine():
    return create_engine(database_url(), pool_pre_ping=True)
