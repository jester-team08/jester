"""Helpers for the integration tests (ids of demo data D1, short API calls)."""

import os

from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

TS_URL = os.environ.get("TEST_SERVER_URL", "http://localhost:4000").rstrip("/")


class Api:
    """Small helper around the test client with the ids of demo data D1."""

    def __init__(self, client: TestClient) -> None:
        self.c = client
        me = client.get("/api/v1/me").json()
        self.my_ws = next(w for w in me["workspaces"] if w["type"] == "individual")["id"]
        self.team_ws = next((w["id"] for w in me["workspaces"] if w["type"] == "team"), None)

    def get(self, path: str, **kw):
        return self.c.get("/api/v1" + path, **kw)

    def post(self, path: str, **kw):
        return self.c.post("/api/v1" + path, **kw)

    def put(self, path: str, **kw):
        return self.c.put("/api/v1" + path, **kw)

    def delete(self, path: str, **kw):
        return self.c.delete("/api/v1" + path, **kw)

    def personas(self) -> dict[str, dict]:
        return {p["name"]: p for p in self.get(f"/workspaces/{self.my_ws}/personas").json()}

    def tests(self) -> dict[str, dict]:
        return {t["name"]: t for t in self.get(f"/workspaces/{self.my_ws}/tests").json()}

    def create_test(self, **changes) -> dict:
        p = self.personas()
        body = dict(
            name="Integration test",
            targetUrl="https://myapp.com/signup",
            goal="Create a new account with an email address",
            successCondition="The page shows the message Welcome to your account",
            viewport="desktop",
            checkpoints=[],
            personaIds=[p["Quiet Leo"]["id"]],
        )
        body.update(changes)
        r = self.post(f"/workspaces/{self.my_ws}/tests", json=body)
        assert r.status_code == 201, r.text
        return r.json()


def count(db: Session, sql: str, **params) -> int:
    db.rollback()  # see the rows committed by the API
    return db.execute(text(sql), params).scalar_one()
