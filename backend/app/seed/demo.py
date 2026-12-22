"""Demo data sets of SDD Section 2.

D1: the demo account and the demo team with its workspace; a Default project in each
workspace; "Careful Ayşe", used by "Sign-up flow" and "Checkout as guest"; "Curious Mert",
used by no test; more saved personas for the limit tests (13 in My personas); one persona in
the team's shared library; tests whose target URLs are the paths of the test web server TS.
D0: a second demo account whose workspace has no personas and no tests.

Ids are fixed (uuid5), so a reset keeps the ids the web client remembers.

    python -m app.seed.demo            # reload D0 and D1
    python -m app.seed.demo --if-empty # only when the demo account does not exist yet
"""

import argparse
import logging
from datetime import UTC, date, datetime, timedelta
from uuid import NAMESPACE_URL, UUID, uuid5

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.config import settings
from app.repositories import tables as t
from app.repositories.sql import first_of_next_month

log = logging.getLogger(__name__)

DEMO_EMAIL, EMPTY_EMAIL = "demo@jester.test", "empty@jester.test"
NO_LOGIN = "!no-login-in-the-first-increment"


def sid(name: str) -> UUID:
    return uuid5(NAMESPACE_URL, f"https://jester.test/seed/{name}")


# name, O, C, E, A, N, age, gender, country, occupation, device, tech familiarity
MY_PERSONAS = [
    ("Careful Ayşe", 40, 85, 30, 60, 65, 34, "female", "TR", "Accountant", "laptop", "experienced"),
    (
        "Curious Mert",
        90,
        45,
        70,
        55,
        30,
        27,
        "male",
        "TR",
        "Graphic designer",
        "phone",
        "tech-native",
    ),
    # the three profiles of the summer prototype (the summer scores x 100)
    (
        "Methodical Meltem",
        35,
        85,
        30,
        50,
        20,
        41,
        "female",
        "TR",
        "Pharmacist",
        "desktop",
        "experienced",
    ),
    (
        "Impulsive Ahmet",
        75,
        20,
        80,
        70,
        75,
        22,
        "male",
        "TR",
        "University student",
        "phone",
        "tech-native",
    ),
    (
        "Calm Ahmet",
        75,
        20,
        80,
        70,
        20,
        58,
        "male",
        "TR",
        "Retired teacher",
        "tablet",
        "inexperienced",
    ),
    ("Busy Lena", 55, 70, 65, 50, 45, 38, "female", "DE", "Sales manager", "phone", "experienced"),
    ("Patient Can", 45, 55, 35, 90, 20, 66, "male", "TR", "Shop owner", "tablet", "inexperienced"),
    ("Anxious Derya", 40, 65, 30, 60, 85, 29, "female", "TR", "Nurse", "phone", "experienced"),
    (
        "Quiet Leo",
        60,
        50,
        10,
        55,
        50,
        19,
        "male",
        "GB",
        "High school student",
        "laptop",
        "tech-native",
    ),
    ("Critical Sofia", 70, 80, 50, 20, 55, 45, "female", "ES", "Lawyer", "desktop", "experienced"),
    ("Hasty Emre", 65, 20, 60, 40, 70, 31, "male", "TR", "Waiter", "phone", "experienced"),
    (
        "Chatty Maria",
        80,
        40,
        90,
        70,
        35,
        36,
        "female",
        "IT",
        "Real estate agent",
        "phone",
        "tech-native",
    ),
    ("Cautious Kemal", 15, 75, 40, 65, 60, 72, "male", "TR", "Farmer", "phone", "inexperienced"),
]
TEAM_PERSONAS = [
    (
        "Patient Zeynep",
        50,
        70,
        45,
        85,
        25,
        44,
        "female",
        "TR",
        "Customer support agent",
        "desktop",
        "experienced",
    ),
]

SIGNUP_GOAL = "Create an account with an email address and reach the dashboard."
SIGNUP_SUCCESS = 'The dashboard page shows the message "Welcome" and the user\'s name.'


def _tests(ts: str) -> list[dict]:
    """name, target URL, goal, success condition, viewport, persona names, extras."""
    return [
        dict(
            name="Sign-up flow",
            url="https://myapp.com/signup",
            goal=SIGNUP_GOAL,
            success=SIGNUP_SUCCESS,
            viewport="desktop",
            personas=["Careful Ayşe", "Impulsive Ahmet", "Calm Ahmet"],
            checkpoints=["The sign-up form is shown", "The email verification notice is shown"],
            domains=["accounts.google.com"],
            credentials=("ayse@example.com", "Demo!pass2026"),
        ),
        dict(
            name="Checkout as guest",
            url="https://myapp.com/checkout",
            goal="Buy one product without creating an account.",
            success="The order confirmation page shows an order number.",
            viewport="mobile",
            personas=["Careful Ayşe", "Busy Lena"],
            checkpoints=["The cart shows one product"],
        ),
        dict(
            name="Landing page",
            url=f"{ts}/ok",
            goal="Find out what the product does and open the sign-up page.",
            success="The sign-up page is open.",
            viewport="desktop",
            personas=["Quiet Leo"],
        ),
        dict(
            name="Old pricing page",
            url=f"{ts}/missing",
            goal="Find the price of the team plan.",
            success="The page shows the monthly price of the team plan.",
            viewport="desktop",
            personas=["Critical Sofia"],
        ),
        dict(
            name="Report export",
            url=f"{ts}/error",
            goal="Export the monthly report as a PDF.",
            success="A PDF file of the monthly report is downloaded.",
            viewport="desktop",
            personas=["Methodical Meltem"],
        ),
        dict(
            name="Slow search",
            url=f"{ts}/slow",
            goal="Search for a blue winter jacket.",
            success="The results page lists at least one blue jacket.",
            viewport="tablet",
            personas=["Hasty Emre"],
        ),
        dict(
            name="Unreachable staging",
            url="https://jester-check.invalid",
            goal="Log in with the test account and open the settings.",
            success="The settings page of the account is shown.",
            viewport="desktop",
            personas=["Patient Can"],
        ),
    ]


def _persona_row(library_id: UUID, values: tuple, created: datetime) -> dict:
    name, o, c, e, a, n, age, gender, country, occ, device, tech = values
    return dict(
        persona_id=sid(f"persona/{library_id}/{name}"),
        library_id=library_id,
        name=name,
        openness=o,
        conscientiousness=c,
        extraversion=e,
        agreeableness=a,
        neuroticism=n,
        age=age,
        gender=gender,
        country=country,
        occupation=occ,
        usual_device=device,
        tech_familiarity=tech,
        source="built",
        created_at=created,
    )


def _account(s: Session, key: str, name: str, email: str) -> tuple[UUID, UUID, UUID]:
    user_id, ws_id, lib_id = sid(f"user/{key}"), sid(f"workspace/{key}"), sid(f"library/{key}")
    s.execute(
        t.user_account.insert().values(
            user_id=user_id, email=email, name=name, password_hash=NO_LOGIN, email_verified=True
        )
    )
    s.execute(
        t.workspace.insert().values(
            workspace_id=ws_id,
            type="individual",
            owner_user_id=user_id,
            monthly_quota=100,
            quota_reset_date=first_of_next_month(),
        )
    )
    s.execute(t.persona_library.insert().values(library_id=lib_id, workspace_id=ws_id))
    s.execute(
        t.project.insert().values(
            project_id=sid(f"project/{key}"), workspace_id=ws_id, name="Default project"
        )
    )
    return user_id, ws_id, lib_id


def reset_demo_data(session: Session, file_storage=None) -> None:
    """Delete everything of the First Increment tables and load D0 and D1 again."""
    from app.api.deps import get_cipher  # the key of this deployment

    if file_storage is not None:
        for key in session.execute(select(t.fixture_file.c.storage_key)).scalars():
            try:
                file_storage.delete(key)
            except Exception:  # noqa: BLE001 - a missing object must not stop the reset
                log.warning("could not delete %s", key)
    session.execute(
        text(
            "TRUNCATE fixture_file, test_credentials, test_persona, test_allowed_domain, "
            "test_checkpoint, test, persona, persona_library, project, team_membership, "
            "workspace, team, user_account CASCADE"
        )
    )

    s = session
    demo_user, _, demo_lib = _account(s, "demo", "Demo User", DEMO_EMAIL)
    _account(s, "empty", "Empty Demo", EMPTY_EMAIL)  # D0

    team_id, team_ws, team_lib = sid("team/demo"), sid("workspace/team"), sid("library/team")
    s.execute(t.team.insert().values(team_id=team_id, name="Demo team"))
    s.execute(
        t.workspace.insert().values(
            workspace_id=team_ws,
            type="team",
            team_id=team_id,
            monthly_quota=500,
            quota_reset_date=first_of_next_month(),
        )
    )
    s.execute(t.team_membership.insert().values(team_id=team_id, user_id=demo_user, role="admin"))
    s.execute(t.persona_library.insert().values(library_id=team_lib, workspace_id=team_ws))
    s.execute(
        t.project.insert().values(
            project_id=sid("project/team"), workspace_id=team_ws, name="Default project"
        )
    )

    start = datetime.now(UTC) - timedelta(days=7)
    persona_ids: dict[str, UUID] = {}
    for i, values in enumerate(MY_PERSONAS):
        row = _persona_row(demo_lib, values, start + timedelta(minutes=i))
        s.execute(t.persona.insert().values(**row))
        persona_ids[values[0]] = row["persona_id"]
    for i, values in enumerate(TEAM_PERSONAS):
        s.execute(
            t.persona.insert().values(
                **_persona_row(team_lib, values, start + timedelta(minutes=i))
            )
        )

    cipher = get_cipher()
    ts = settings.test_server_url.rstrip("/")
    for i, d in enumerate(reversed(_tests(ts))):
        test_id = sid(f"test/{d['name']}")
        when = start + timedelta(hours=1 + i)
        s.execute(
            t.test.insert().values(
                test_id=test_id,
                project_id=sid("project/demo"),
                name=d["name"],
                target_url=d["url"],
                goal=d["goal"],
                success_condition=d["success"],
                viewport=d["viewport"],
                created_at=when,
                updated_at=when,
            )
        )
        for pos, cp in enumerate(d.get("checkpoints", []), start=1):
            s.execute(
                t.test_checkpoint.insert().values(test_id=test_id, position=pos, description=cp)
            )
        for host in d.get("domains", []):
            s.execute(t.test_allowed_domain.insert().values(test_id=test_id, host=host))
        for name in d["personas"]:
            s.execute(t.test_persona.insert().values(test_id=test_id, persona_id=persona_ids[name]))
        if "credentials" in d:
            username, password = d["credentials"]
            s.execute(
                t.test_credentials.insert().values(
                    test_id=test_id,
                    username=username,
                    encrypted_password=cipher.encrypt(password).encode("ascii"),
                )
            )
    s.flush()


def main() -> None:
    from app.api.deps import get_file_storage
    from app.infra.db import session_factory

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--if-empty", action="store_true")
    args = parser.parse_args()
    with session_factory()() as session:
        if (
            args.if_empty
            and session.execute(
                select(t.user_account.c.user_id).where(t.user_account.c.email == DEMO_EMAIL)
            ).first()
        ):
            print("demo data already loaded")
            return
        storage = None if args.if_empty else get_file_storage()
        reset_demo_data(session, storage)
        session.commit()
    print(f"demo data D0 and D1 loaded ({date.today()})")


if __name__ == "__main__":
    main()
