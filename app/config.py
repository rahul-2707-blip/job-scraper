from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "postgresql://postgres:postgres@localhost:5432/jobs_db"
    test_database_url: str = "postgresql://postgres:postgres@localhost:5432/test_jobs_db"
    scrape_interval_hours: int = 24
    max_jobs_per_source: int = 100
    log_level: str = "INFO"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


settings = Settings()
