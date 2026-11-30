"""Database connection pooling, safe parameterized execution, and pagination helpers.

Uses SQLAlchemy when C-extensions are permitted by the host OS, and seamlessly falls back
to a psycopg2 ThreadedConnectionPool when Windows Application Control blocks SQLAlchemy `.pyd` files.
"""

from __future__ import annotations

import os
import re

os.environ.setdefault("DISABLE_SQLALCHEMY_CEXT", "1")

from decimal import Decimal
from functools import lru_cache
from typing import Any

import pandas as pd

from app_core.config import get_config

_SQLALCHEMY_AVAILABLE = False
try:
    from sqlalchemy import create_engine, text  # type: ignore

    _SQLALCHEMY_AVAILABLE = True
except Exception:
    import psycopg2  # type: ignore
    import psycopg2.pool  # type: ignore

_NAMED_PARAM_RE = re.compile(r"(?<!:):([a-zA-Z_][a-zA-Z0-9_]*)")


def _to_psycopg2_sql(sql: str) -> str:
    """Convert SQLAlchemy :param placeholders to psycopg2 %(param)s while preserving ::type casts."""
    return _NAMED_PARAM_RE.sub(r"%(\1)s", sql)


@lru_cache(maxsize=1)
def get_engine() -> Any:
    """Create and cache a pooled SQLAlchemy engine or psycopg2 ThreadedConnectionPool."""
    cfg = get_config()
    if _SQLALCHEMY_AVAILABLE:
        return create_engine(
            cfg.sqlalchemy_url,
            pool_size=8,
            max_overflow=12,
            pool_pre_ping=True,
            pool_recycle=1800,
        )
    import psycopg2.pool  # type: ignore

    return psycopg2.pool.ThreadedConnectionPool(
        minconn=1,
        maxconn=12,
        host=cfg.pg_host,
        port=cfg.pg_port,
        dbname=cfg.pg_database,
        user=cfg.pg_user,
        password=cfg.pg_password or None,
    )


def _coerce_decimal_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Convert PostgreSQL NUMERIC (Decimal) object columns to float64 for pandas/plotly compatibility."""
    if df.empty:
        return df
    for col in df.columns:
        if df[col].dtype == object:
            sample = df[col].dropna().head(5)
            if not sample.empty and all(isinstance(v, Decimal) for v in sample):
                df[col] = pd.to_numeric(df[col], errors="coerce")
    return df


def run_query(sql: str, params: dict[str, Any] | None = None) -> pd.DataFrame:
    """Execute a parameterized SELECT query and return a DataFrame."""
    pool_or_engine = get_engine()
    if _SQLALCHEMY_AVAILABLE:
        with pool_or_engine.connect() as conn:
            result = conn.execute(text(sql), params or {})
            rows = result.fetchall()
            cols = list(result.keys())
        return _coerce_decimal_columns(pd.DataFrame(rows, columns=cols))

    pg_sql = _to_psycopg2_sql(sql)
    conn = pool_or_engine.getconn()
    try:
        if conn.closed:
            pool_or_engine.putconn(conn, close=True)
            conn = pool_or_engine.getconn()
        with conn.cursor() as cur:
            cur.execute(pg_sql, params or {})
            rows = cur.fetchall()
            cols = [desc[0] for desc in cur.description] if cur.description else []
        conn.commit()
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass
        raise
    finally:
        pool_or_engine.putconn(conn)
    return _coerce_decimal_columns(pd.DataFrame(rows, columns=cols))


def run_scalar(sql: str, params: dict[str, Any] | None = None, default: Any = 0) -> Any:
    """Execute a scalar query safely."""
    pool_or_engine = get_engine()
    if _SQLALCHEMY_AVAILABLE:
        with pool_or_engine.connect() as conn:
            val = conn.execute(text(sql), params or {}).scalar()
        return default if val is None else val

    pg_sql = _to_psycopg2_sql(sql)
    conn = pool_or_engine.getconn()
    try:
        with conn.cursor() as cur:
            cur.execute(pg_sql, params or {})
            row = cur.fetchone()
            val = row[0] if row else None
        conn.commit()
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass
        raise
    finally:
        pool_or_engine.putconn(conn)
    return default if val is None else val


def run_paginated_query(
    base_sql: str,
    order_by_sql: str,
    params: dict[str, Any] | None = None,
    page: int = 1,
    page_size: int = 25,
) -> tuple[pd.DataFrame, int]:
    """Execute a paginated query returning (page_df, total_rows)."""
    p = dict(params or {})
    count_sql = f"SELECT COUNT(*) FROM ({base_sql}) AS _sub"
    total_rows = int(run_scalar(count_sql, p, default=0))
    offset = max(0, (page - 1) * page_size)
    p["_limit"] = page_size
    p["_offset"] = offset
    page_sql = f"SELECT * FROM ({base_sql}) AS _sub ORDER BY {order_by_sql} LIMIT :_limit OFFSET :_offset"
    df = run_query(page_sql, p)
    return df, total_rows


def check_db_health() -> dict[str, Any]:
    """Verify PostgreSQL connectivity and analytics materialized views."""
    try:
        tbl_cnt = run_scalar(
            "SELECT COUNT(*) FROM information_schema.tables "
            "WHERE table_schema NOT IN ('pg_catalog','information_schema','analytics')"
        )
        mv_cnt = run_scalar(
            "SELECT COUNT(*) FROM pg_matviews WHERE schemaname = 'analytics'"
        )
        return {"connected": True, "tables": int(tbl_cnt), "matviews": int(mv_cnt), "error": None}
    except Exception as exc:
        return {"connected": False, "tables": 0, "matviews": 0, "error": str(exc)}
