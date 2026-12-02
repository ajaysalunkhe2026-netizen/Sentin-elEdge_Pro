from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", case_sensitive=False)
    GATEWAY_PORT: int = Field(default=8080, ge=1, le=65535)
    REAL_APP_PORT: int = Field(default=3000, ge=1, le=65535)
    HONEYPOT_PORT: int = Field(default=4000, ge=1, le=65535)
    REAL_APP_URL: str = "http://127.0.0.1:3000"
    HONEYPOT_URL: str = "http://127.0.0.1:4000"
    LOG_FILE: str = "logs/sentinel-edge.jsonl"
    LOG_LEVEL: str = "INFO"
    THREAT_THRESHOLD: float = Field(default=0.6, ge=0.0, le=1.0)
    DETECTION_MAX_CHARS: int = Field(default=16384, ge=1024, le=262144)
    UPSTREAM_TIMEOUT_SECONDS: float = Field(default=10.0, gt=0, le=120)

    @field_validator("REAL_APP_URL", "HONEYPOT_URL")
    @classmethod
    def validate_upstream_url(cls, value: str) -> str:
        from urllib.parse import urlsplit
        parsed = urlsplit(value)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            raise ValueError("upstream URLs must be absolute http(s) URLs")
        if parsed.username or parsed.password:
            raise ValueError("credentials must not be embedded in upstream URLs")
        return value.rstrip("/")

settings = Settings()
