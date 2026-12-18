from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "local"
    database_url: str = "postgresql+psycopg://jester:jester@localhost:5432/jester"
    s3_endpoint_url: str = "http://localhost:9000"
    s3_bucket: str = "jester-fixtures"
    s3_access_key: str = "jester"
    s3_secret_key: str = "jester-secret"
    cors_origins: list[str] = ["http://localhost:3000"]
    # Demo target site; its host skips the private-address rule of the target URL check
    test_server_url: str = "http://localhost:4000"


settings = Settings()
