"""Database connection helper.  Reads .env, never hardcodes credentials."""
from __future__ import annotations

import os
from pathlib import Path

from sqlalchemy import create_engine, text

ROOT = Path(__file__).resolve().parents[2]


def _load_env():
    env = ROOT / ".env"
    if env.exists():
        for line in env.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


_load_env()


def url() -> str:
    u = os.getenv("CIQ_DB_USER", "postgres")
    p = os.getenv("CIQ_DB_PASSWORD", "")
    h = os.getenv("CIQ_DB_HOST", "localhost")
    port = os.getenv("CIQ_DB_PORT", "5432")
    db = os.getenv("CIQ_DB_NAME", "commerceiq")
    auth = f"{u}:{p}" if p else u
    return f"postgresql+psycopg2://{auth}@{h}:{port}/{db}"


def engine():
    return create_engine(url(), future=True)


def exec_sql(sql: str, **params):
    with engine().begin() as con:
        return con.execute(text(sql), params)


def scalar(sql: str, **params):
    with engine().connect() as con:
        return con.execute(text(sql), params).scalar()
