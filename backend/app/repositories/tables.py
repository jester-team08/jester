"""SQLAlchemy Core descriptions of the 13 First Increment tables (SDD Tables 2-5, 8-16).

The schema itself (CHECK constraints, triggers, ON DELETE rules) is created by the Alembic
migration 0001; these descriptions are only used to build queries.
"""

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    LargeBinary,
    MetaData,
    SmallInteger,
    String,
    Table,
    Text,
    Uuid,
)

metadata = MetaData()

user_account = Table(
    "user_account",
    metadata,
    Column("user_id", Uuid, primary_key=True),
    Column("email", String(254)),
    Column("name", String(80)),
    Column("password_hash", String(255)),
    Column("email_verified", Boolean),
    Column("failed_logins", SmallInteger),
    Column("locked_until", DateTime(timezone=True)),
    Column("created_at", DateTime(timezone=True)),
)
team = Table(
    "team",
    metadata,
    Column("team_id", Uuid, primary_key=True),
    Column("name", String(60)),
    Column("created_at", DateTime(timezone=True)),
)
workspace = Table(
    "workspace",
    metadata,
    Column("workspace_id", Uuid, primary_key=True),
    Column("type", String(10)),
    Column("owner_user_id", Uuid, ForeignKey("user_account.user_id")),
    Column("team_id", Uuid, ForeignKey("team.team_id")),
    Column("monthly_quota", Integer),
    Column("quota_reset_date", Date),
)
team_membership = Table(
    "team_membership",
    metadata,
    Column("team_id", Uuid, ForeignKey("team.team_id"), primary_key=True),
    Column("user_id", Uuid, ForeignKey("user_account.user_id"), primary_key=True),
    Column("role", String(6)),
    Column("joined_at", DateTime(timezone=True)),
)
project = Table(
    "project",
    metadata,
    Column("project_id", Uuid, primary_key=True),
    Column("workspace_id", Uuid, ForeignKey("workspace.workspace_id")),
    Column("name", String(80)),
    Column("created_at", DateTime(timezone=True)),
)
persona_library = Table(
    "persona_library",
    metadata,
    Column("library_id", Uuid, primary_key=True),
    Column("workspace_id", Uuid, ForeignKey("workspace.workspace_id")),
)
persona = Table(
    "persona",
    metadata,
    Column("persona_id", Uuid, primary_key=True),
    Column("library_id", Uuid, ForeignKey("persona_library.library_id")),
    Column("name", String(40)),
    Column("openness", SmallInteger),
    Column("conscientiousness", SmallInteger),
    Column("extraversion", SmallInteger),
    Column("agreeableness", SmallInteger),
    Column("neuroticism", SmallInteger),
    Column("age", SmallInteger),
    Column("gender", String(20)),
    Column("country", String(2)),
    Column("occupation", String(80)),
    Column("usual_device", String(7)),
    Column("tech_familiarity", String(14)),
    Column("source", String(9)),
    Column("created_at", DateTime(timezone=True)),
)
test = Table(
    "test",
    metadata,
    Column("test_id", Uuid, primary_key=True),
    Column("project_id", Uuid, ForeignKey("project.project_id")),
    Column("name", String(80)),
    Column("target_url", Text),
    Column("is_local", Boolean),
    Column("goal", String(500)),
    Column("success_condition", String(300)),
    Column("viewport", String(7)),
    Column("form_submission", Boolean),
    Column("extra_coverage", Boolean),
    Column("video_recording", Boolean),
    Column("created_at", DateTime(timezone=True)),
    Column("updated_at", DateTime(timezone=True)),
)
test_checkpoint = Table(
    "test_checkpoint",
    metadata,
    Column("test_id", Uuid, ForeignKey("test.test_id"), primary_key=True),
    Column("position", SmallInteger, primary_key=True),
    Column("description", String(200)),
)
test_allowed_domain = Table(
    "test_allowed_domain",
    metadata,
    Column("test_id", Uuid, ForeignKey("test.test_id"), primary_key=True),
    Column("host", String(253), primary_key=True),
)
test_persona = Table(
    "test_persona",
    metadata,
    Column("test_id", Uuid, ForeignKey("test.test_id"), primary_key=True),
    Column("persona_id", Uuid, ForeignKey("persona.persona_id"), primary_key=True),
)
test_credentials = Table(
    "test_credentials",
    metadata,
    Column("test_id", Uuid, ForeignKey("test.test_id"), primary_key=True),
    Column("username", String(255)),
    Column("encrypted_password", LargeBinary),
)
fixture_file = Table(
    "fixture_file",
    metadata,
    Column("test_id", Uuid, ForeignKey("test.test_id"), primary_key=True),
    Column("file_name", String(255), primary_key=True),
    Column("size_bytes", Integer),
    Column("storage_key", Text),
)

# The API sends enum identifiers; the tables store the SDD values (plan, layer rule 6)
GENDER_TO_DB = {
    "female": "female",
    "male": "male",
    "non_binary": "non-binary",
    "prefer_not_to_say": "prefer not to say",
}
GENDER_FROM_DB = {v: k for k, v in GENDER_TO_DB.items()}
TECH_TO_DB = {
    "tech_native": "tech-native",
    "experienced": "experienced",
    "inexperienced": "inexperienced",
}
TECH_FROM_DB = {v: k for k, v in TECH_TO_DB.items()}
