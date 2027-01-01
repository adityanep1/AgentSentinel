"""Local infrastructure settings, deliberately separate from model credentials."""
import os
import secrets
from pathlib import Path

from dotenv import dotenv_values
from sqlalchemy import URL

ENV = Path(__file__).resolve().parents[2] / ".env.backend"


def secret(name: str) -> str:
    value = os.environ.get(name, dotenv_values(ENV, interpolate=False).get(name))
    if not value:
        raise RuntimeError("Missing backend configuration")
    return value


def database_url() -> URL:
    return URL.create("postgresql+psycopg", username="sentinel",
                      password=secret("SENTINEL_DB_PASSWORD"),
                      host=os.getenv("DB_HOST", "127.0.0.1"),
                      port=int(os.getenv("DB_PORT", "55437")), database="sentinel")


if __name__ == "__main__":
    existing = dotenv_values(ENV, interpolate=False)
    with ENV.open("a", encoding="ascii") as stream:
        for key in ("SENTINEL_DB_PASSWORD", "SENTINEL_REDIS_PASSWORD", "METRICS_TOKEN",
                    "GRAFANA_PASSWORD"):
            if key not in existing:
                stream.write(f"\n{key}={secrets.token_hex(32)}\n")
    ENV.with_name(".env.metrics").write_text("METRICS_TOKEN=" + secret("METRICS_TOKEN") + "\n",
                                            encoding="ascii")
    ENV.with_name(".env.scrape").write_text(secret("METRICS_TOKEN"), encoding="ascii")
