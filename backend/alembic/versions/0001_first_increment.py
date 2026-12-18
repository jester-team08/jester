"""First Increment tables: the 13 tables of SDD Tables 2 to 5 and 8 to 16.

The tables of the later increments (invitation, api_token, test_execution, run, ...) are
added by the migrations of those increments.

Revision ID: 0001
"""

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

TABLES = """
CREATE TABLE user_account (
    user_id        UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email          VARCHAR(254) NOT NULL UNIQUE,
    name           VARCHAR(80)  NOT NULL,
    password_hash  VARCHAR(255) NOT NULL,
    email_verified BOOLEAN      NOT NULL DEFAULT FALSE,
    failed_logins  SMALLINT     NOT NULL DEFAULT 0 CHECK (failed_logins >= 0),
    locked_until   TIMESTAMPTZ  NULL,
    created_at     TIMESTAMPTZ  NOT NULL DEFAULT now()
);

CREATE TABLE team (
    team_id    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name       VARCHAR(60) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE workspace (
    workspace_id     UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    type             VARCHAR(10) NOT NULL CHECK (type IN ('individual','team')),
    owner_user_id    UUID NULL UNIQUE REFERENCES user_account ON DELETE CASCADE,
    team_id          UUID NULL UNIQUE REFERENCES team ON DELETE CASCADE,
    monthly_quota    INTEGER NOT NULL CHECK (monthly_quota >= 0),
    quota_reset_date DATE NOT NULL,
    CHECK ((type = 'individual' AND owner_user_id IS NOT NULL AND team_id IS NULL)
        OR (type = 'team' AND team_id IS NOT NULL AND owner_user_id IS NULL))
);

CREATE TABLE team_membership (
    team_id   UUID REFERENCES team ON DELETE CASCADE,
    user_id   UUID REFERENCES user_account ON DELETE CASCADE,
    role      VARCHAR(6) NOT NULL CHECK (role IN ('admin','member')),
    joined_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (team_id, user_id)
);

CREATE TABLE project (
    project_id   UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id UUID NOT NULL REFERENCES workspace ON DELETE CASCADE,
    name         VARCHAR(80) NOT NULL,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE persona_library (
    library_id   UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    workspace_id UUID NOT NULL UNIQUE REFERENCES workspace ON DELETE CASCADE
);

CREATE TABLE persona (
    persona_id        UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    library_id        UUID NULL REFERENCES persona_library ON DELETE CASCADE,
    name              VARCHAR(40) NOT NULL CHECK (char_length(name) >= 1),
    openness          SMALLINT NOT NULL CHECK (openness BETWEEN 0 AND 100),
    conscientiousness SMALLINT NOT NULL CHECK (conscientiousness BETWEEN 0 AND 100),
    extraversion      SMALLINT NOT NULL CHECK (extraversion BETWEEN 0 AND 100),
    agreeableness     SMALLINT NOT NULL CHECK (agreeableness BETWEEN 0 AND 100),
    neuroticism       SMALLINT NOT NULL CHECK (neuroticism BETWEEN 0 AND 100),
    age               SMALLINT NOT NULL CHECK (age BETWEEN 13 AND 90),
    gender            VARCHAR(20) NOT NULL
                      CHECK (gender IN ('female','male','non-binary','prefer not to say')),
    country           CHAR(2) NOT NULL,
    occupation        VARCHAR(80) NOT NULL,
    usual_device      VARCHAR(7) NOT NULL
                      CHECK (usual_device IN ('phone','tablet','laptop','desktop')),
    tech_familiarity  VARCHAR(14) NOT NULL
                      CHECK (tech_familiarity IN ('tech-native','experienced','inexperienced')),
    source            VARCHAR(9) NOT NULL CHECK (source IN ('built','generated')),
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE test (
    test_id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    project_id        UUID NOT NULL REFERENCES project ON DELETE CASCADE,
    name              VARCHAR(80) NOT NULL,
    target_url        TEXT NOT NULL CHECK (target_url ~ '^https?://'),
    is_local          BOOLEAN NOT NULL DEFAULT FALSE,
    goal              VARCHAR(500) NOT NULL CHECK (char_length(goal) >= 10),
    success_condition VARCHAR(300) NOT NULL CHECK (char_length(success_condition) >= 10),
    viewport          VARCHAR(7) NOT NULL CHECK (viewport IN ('mobile','tablet','desktop')),
    form_submission   BOOLEAN NOT NULL DEFAULT FALSE,
    extra_coverage    BOOLEAN NOT NULL DEFAULT FALSE,
    video_recording   BOOLEAN NOT NULL DEFAULT FALSE,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE test_checkpoint (
    test_id     UUID REFERENCES test ON DELETE CASCADE,
    position    SMALLINT CHECK (position BETWEEN 1 AND 5),
    description VARCHAR(200) NOT NULL,
    PRIMARY KEY (test_id, position)
);

CREATE TABLE test_allowed_domain (
    test_id UUID REFERENCES test ON DELETE CASCADE,
    host    VARCHAR(253),  -- host name only, no scheme, port or path (checked by the application)
    PRIMARY KEY (test_id, host)
);

CREATE TABLE test_persona (
    test_id    UUID REFERENCES test ON DELETE CASCADE,
    persona_id UUID REFERENCES persona ON DELETE CASCADE,
    PRIMARY KEY (test_id, persona_id)
);

CREATE TABLE test_credentials (
    test_id            UUID PRIMARY KEY REFERENCES test ON DELETE CASCADE,
    username           VARCHAR(255) NOT NULL,
    encrypted_password BYTEA NOT NULL  -- encrypted, never returned to clients
);

CREATE TABLE fixture_file (
    test_id     UUID REFERENCES test ON DELETE CASCADE,
    file_name   VARCHAR(255),
    size_bytes  INTEGER NOT NULL CHECK (size_bytes BETWEEN 1 AND 10485760),
    storage_key TEXT NOT NULL,  -- object storage reference
    PRIMARY KEY (test_id, file_name)
);

CREATE INDEX ix_project_workspace ON project (workspace_id);
CREATE INDEX ix_persona_library ON persona (library_id);
CREATE INDEX ix_test_project ON test (project_id);
CREATE INDEX ix_test_persona_persona ON test_persona (persona_id);
"""

TRIGGERS = """
-- Table 14 note: at most 10 personas per test (SRS-FR-PLT-28)
CREATE FUNCTION check_personas_per_test() RETURNS trigger AS $$
BEGIN
    IF (SELECT count(*) FROM test_persona WHERE test_id = NEW.test_id) >= 10 THEN
        RAISE EXCEPTION 'a test can have at most 10 personas' USING ERRCODE = 'check_violation';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_personas_per_test BEFORE INSERT ON test_persona
    FOR EACH ROW EXECUTE FUNCTION check_personas_per_test();

-- Table 16 note: at most 5 fixture files per test (SRS-FR-SET-42)
CREATE FUNCTION check_fixture_files_per_test() RETURNS trigger AS $$
BEGIN
    IF (SELECT count(*) FROM fixture_file WHERE test_id = NEW.test_id) >= 5 THEN
        RAISE EXCEPTION 'a test can have at most 5 fixture files' USING ERRCODE = 'check_violation';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_fixture_files_per_test BEFORE INSERT ON fixture_file
    FOR EACH ROW EXECUTE FUNCTION check_fixture_files_per_test();
"""


def upgrade() -> None:
    op.execute(TABLES)
    op.execute(TRIGGERS)


def downgrade() -> None:
    op.execute("""
        DROP TABLE IF EXISTS fixture_file, test_credentials, test_persona, test_allowed_domain,
            test_checkpoint, test, persona, persona_library, project, team_membership,
            workspace, team, user_account CASCADE;
        DROP FUNCTION IF EXISTS check_personas_per_test, check_fixture_files_per_test;
    """)
