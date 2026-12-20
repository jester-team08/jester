from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "local"
    database_url: str = "postgresql+psycopg://jester:jester@localhost:5432/jester"

    # Object storage: "s3" (MinIO locally, Amazon S3 on staging) or "memory" (no MinIO)
    file_storage: str = "s3"
    s3_endpoint_url: str = "http://localhost:9000"
    s3_bucket: str = "jester-fixtures"
    s3_access_key: str = "jester"
    s3_secret_key: str = "jester-secret"
    s3_region: str = "eu-central-1"

    cors_origins: list[str] = ["http://localhost:3000"]

    # Fernet key for test passwords (SRS-NFR-SEC-01). Never in the repository.
    credential_key: str = ""

    # Demo setup of SRS B v2: no login; the Demo menu switches accounts and reloads D1
    demo_mode: bool = False

    # Hosts the target URL check may reach although they resolve to a private address,
    # e.g. the test web server in Docker ("test-server"). Comma separated.
    trusted_target_hosts: str = ""
    test_server_url: str = "http://localhost:4000"

    # Staging-only fault switch for SDD-ST-ERR-01: name of one endpoint that raises an error
    fault_endpoint: str = ""

    @field_validator("database_url")
    @classmethod
    def _psycopg_driver(cls, v: str) -> str:
        # RDS gives postgresql://...; SQLAlchemy needs the psycopg 3 driver name
        if v.startswith("postgresql://"):
            return "postgresql+psycopg://" + v.removeprefix("postgresql://")
        return v

    @property
    def trusted_hosts(self) -> list[str]:
        return [h.strip() for h in self.trusted_target_hosts.split(",") if h.strip()]


settings = Settings()
