"""SDD-IT-SET-09 Web interface API client -> REST API (contract)

The CI contract job regenerates contract/openapi.json and frontend/lib/api/schema.d.ts and
fails on a difference; the frontend job compiles the web interface against the generated
types. This test checks the first half locally.
"""

import json
from pathlib import Path

from app.main import app

CONTRACT = Path(__file__).resolve().parents[3] / "contract" / "openapi.json"


def test_committed_contract_matches_the_backend() -> None:
    assert json.loads(CONTRACT.read_text(encoding="utf-8")) == app.openapi(), (
        "run `make contract` and commit contract/openapi.json and frontend/lib/api/schema.d.ts"
    )
