"""Integration tests (SDD Table 36): FastAPI test client -> services -> repositories ->
a real PostgreSQL, an S3-compatible bucket (moto) and the test web server TS.

Set TEST_DATABASE_URL (or DATABASE_URL) to a PostgreSQL database that may be wiped, e.g.
postgresql+psycopg://jester:jester@localhost:5432/jester_test. The tests are skipped when the
database cannot be reached.
"""

import os
from collections.abc import Iterator

import boto3
import pytest
from alembic.config import Config
from fastapi.testclient import TestClient
from it_support import Api
from moto import mock_aws
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from alembic import command
from app.api import deps
from app.config import settings
from app.infra.file_storage import S3FileStorage
from app.infra.target_url_checker import HttpTargetUrlChecker
from app.main import app
from app.seed.demo import reset_demo_data

DB_URL = os.environ.get("TEST_DATABASE_URL") or os.environ.get(
    "DATABASE_URL", "postgresql+psycopg://jester:jester@localhost:5432/jester_test"
)
BACKEND = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

pytestmark = pytest.mark.integration


@pytest.fixture(scope="session")
def engine():
    eng = create_engine(DB_URL, pool_pre_ping=True)
    try:
        with eng.connect():
            pass
    except Exception as exc:  # noqa: BLE001
        pytest.skip(f"PostgreSQL not reachable at {DB_URL}: {exc}")
    with eng.begin() as conn:
        conn.execute(text("DROP SCHEMA public CASCADE; CREATE SCHEMA public;"))
    cfg = Config(os.path.join(BACKEND, "alembic.ini"))
    cfg.set_main_option("script_location", os.path.join(BACKEND, "alembic"))
    cfg.attributes["database_url"] = DB_URL
    command.upgrade(cfg, "head")
    yield eng
    eng.dispose()


@pytest.fixture
def storage() -> Iterator[S3FileStorage]:
    with mock_aws():
        client = boto3.client("s3", region_name="eu-central-1")
        yield S3FileStorage("jester-fixtures-test", client=client)


@pytest.fixture
def db(engine, storage) -> Iterator[Session]:
    """Demo data D1 is loaded again before each test case (SDD Section 2)."""
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory() as s:
        reset_demo_data(s, storage)
        s.commit()
    with factory() as s:
        yield s


@pytest.fixture
def client(engine, db, storage, monkeypatch) -> Iterator[TestClient]:
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    monkeypatch.setattr(settings, "demo_mode", True)
    monkeypatch.setattr(settings, "trusted_target_hosts", "localhost,127.0.0.1")

    def session() -> Iterator[Session]:
        s = factory()
        try:
            yield s
            s.commit()
        except Exception:
            s.rollback()
            raise
        finally:
            s.close()

    app.dependency_overrides[deps.get_session] = session
    app.dependency_overrides[deps.get_file_storage] = lambda: storage
    deps.get_file_storage.cache_clear()
    monkeypatch.setattr(deps, "get_file_storage", lambda: storage)
    monkeypatch.setattr(
        deps,
        "get_url_checker",
        lambda: HttpTargetUrlChecker(trusted_hosts=["localhost", "127.0.0.1"]),
    )
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
def api(client) -> Api:
    return Api(client)
