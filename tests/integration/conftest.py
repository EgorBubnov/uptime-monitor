from pathlib import Path
from uuid import uuid4

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from psycopg import sql

from app.database import database_url, get_engine
from app.main import app


@pytest.fixture
def database(monkeypatch):
    name = f"uptime_test_{uuid4().hex}"
    identifier = sql.Identifier(name)
    settings = database_url().translate_connect_args(username="user", database="dbname")
    settings["dbname"] = "postgres"

    with psycopg.connect(**settings, autocommit=True) as admin:
        admin.execute(sql.SQL("CREATE DATABASE {}").format(identifier))
        try:
            monkeypatch.setenv("POSTGRES_DB", name)
            get_engine.cache_clear()
            config = Config(str(Path(__file__).resolve().parents[2] / "alembic.ini"))
            command.upgrade(config, "head")
            yield get_engine()
        finally:
            get_engine().dispose()
            get_engine.cache_clear()
            admin.execute(sql.SQL("DROP DATABASE {}").format(identifier))


@pytest.fixture
def client(database):
    with TestClient(app) as test_client:
        yield test_client
