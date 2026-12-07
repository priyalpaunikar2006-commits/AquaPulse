"""
db.py — SQLite initialization, cache lookup, and telemetry persistence for AquaPulse.
"""

import sqlite3
import os
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), "aquapulse.db")


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create all tables if they don't exist."""
    conn = get_conn()
    cur = conn.cursor()

    cur.executescript("""
        CREATE TABLE IF NOT EXISTS semantic_cache (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            normalized_prompt TEXT NOT NULL,
            raw_prompt TEXT NOT NULL,
            response TEXT NOT NULL,
            model_used TEXT NOT NULL,
            hit_count INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS query_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            raw_prompt TEXT,
            slimmed_prompt TEXT,
            mode TEXT,
            route_taken TEXT,
            model_used TEXT,
            tokens_baseline INTEGER,
            tokens_actual INTEGER,
            water_baseline_ml REAL,
            water_actual_ml REAL,
            water_saved_ml REAL,
            cost_saved_usd REAL,
            latency_ms INTEGER,
            is_demo INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS image_cache (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            normalized_prompt TEXT NOT NULL,
            quality_tier TEXT NOT NULL,
            raw_prompt TEXT NOT NULL,
            image_data_url TEXT NOT NULL,
            model_used TEXT NOT NULL,
            hit_count INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)

    # Safe migration for existing aquapulse.db files
    try:
        cur.execute("ALTER TABLE query_logs ADD COLUMN is_demo INTEGER DEFAULT 0")
    except sqlite3.OperationalError:
        pass

    conn.commit()
    conn.close()
    print("DB initialized successfully.")


def cache_lookup(normalized_prompt: str, threshold: float = 0.88):
    """Return (row_id, response, model_used) if a cached entry exists above threshold, else None."""
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT id, normalized_prompt, response, model_used FROM semantic_cache")
    rows = cur.fetchall()
    conn.close()
    return rows  # caller handles cosine similarity


def cache_insert(normalized_prompt: str, raw_prompt: str, response: str, model_used: str):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO semantic_cache (normalized_prompt, raw_prompt, response, model_used, hit_count, created_at)
           VALUES (?, ?, ?, ?, 0, ?)""",
        (normalized_prompt, raw_prompt, response, model_used, datetime.utcnow()),
    )
    conn.commit()
    conn.close()


def cache_increment_hit(row_id: int):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("UPDATE semantic_cache SET hit_count = hit_count + 1 WHERE id = ?", (row_id,))
    conn.commit()
    conn.close()


def image_cache_lookup(quality_tier: str):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "SELECT id, normalized_prompt, image_data_url, model_used FROM image_cache WHERE quality_tier = ?",
        (quality_tier,),
    )
    rows = cur.fetchall()
    conn.close()
    return rows


def image_cache_insert(
    normalized_prompt: str, quality_tier: str, raw_prompt: str, image_data_url: str, model_used: str
):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """INSERT INTO image_cache
           (normalized_prompt, quality_tier, raw_prompt, image_data_url, model_used, hit_count, created_at)
           VALUES (?, ?, ?, ?, ?, 0, ?)""",
        (normalized_prompt, quality_tier, raw_prompt, image_data_url, model_used, datetime.utcnow()),
    )
    conn.commit()
    conn.close()


def image_cache_increment_hit(row_id: int):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("UPDATE image_cache SET hit_count = hit_count + 1 WHERE id = ?", (row_id,))
    conn.commit()
    conn.close()


def log_query(
    raw_prompt: str,
    slimmed_prompt: str,
    mode: str,
    route_taken: str,
    model_used: str,
    tokens_baseline: int,
    tokens_actual: int,
    water_baseline_ml: float,
    water_actual_ml: float,
    water_saved_ml: float,
    cost_saved_usd: float,
    latency_ms: int,
    is_demo: int = 0,
    created_at: datetime = None,
):
    conn = get_conn()
    cur = conn.cursor()
    ts = created_at or datetime.utcnow()
    cur.execute(
        """INSERT INTO query_logs
           (raw_prompt, slimmed_prompt, mode, route_taken, model_used,
            tokens_baseline, tokens_actual, water_baseline_ml, water_actual_ml,
            water_saved_ml, cost_saved_usd, latency_ms, is_demo, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (
            raw_prompt, slimmed_prompt, mode, route_taken, model_used,
            tokens_baseline, tokens_actual, water_baseline_ml, water_actual_ml,
            water_saved_ml, cost_saved_usd, latency_ms, is_demo, ts,
        ),
    )
    conn.commit()
    conn.close()


def get_telemetry():
    conn = get_conn()
    cur = conn.cursor()

    cur.execute("""
        SELECT
            COUNT(*) AS queries,
            COALESCE(SUM(water_saved_ml), 0) AS water_saved_ml,
            COALESCE(SUM(cost_saved_usd), 0) AS cost_saved_usd,
            SUM(CASE WHEN route_taken = 'CACHE_HIT' THEN 1 ELSE 0 END) AS cache_hits,
            SUM(CASE WHEN route_taken = 'SLM-Eco' THEN 1 ELSE 0 END) AS slm_routes,
            SUM(CASE WHEN route_taken = 'LLM-Heavy' THEN 1 ELSE 0 END) AS llm_routes
        FROM query_logs
    """)
    totals = dict(cur.fetchone())

    cur.execute("""
        SELECT id, raw_prompt, slimmed_prompt, mode, route_taken, model_used,
               tokens_baseline, tokens_actual, water_baseline_ml, water_actual_ml,
               water_saved_ml, cost_saved_usd, latency_ms, is_demo, created_at
        FROM query_logs
        ORDER BY created_at DESC
        LIMIT 50
    """)
    recent_logs = [dict(r) for r in cur.fetchall()]

    conn.close()
    return {"totals": totals, "recent_logs": recent_logs}


def get_telemetry_rollup(period: str):
    """Aggregate query_logs across daily (24h), weekly (7d), monthly (30d), or yearly (365d)."""
    from datetime import timedelta

    days_map = {
        "daily": 1,
        "weekly": 7,
        "monthly": 30,
        "yearly": 365,
    }
    days = days_map[period]
    cutoff = datetime.utcnow() - timedelta(days=days)

    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        SELECT
            COUNT(*) AS query_count,
            COALESCE(SUM(water_actual_ml), 0.0) AS water_consumed_ml,
            COALESCE(SUM(water_saved_ml), 0.0) AS water_saved_ml,
            COALESCE(SUM(water_baseline_ml), 0.0) AS water_baseline_ml,
            COALESCE(SUM(cost_saved_usd), 0.0) AS cost_saved_usd,
            COALESCE(SUM(CASE WHEN is_demo = 0 THEN 1 ELSE 0 END), 0) AS live_count,
            COALESCE(SUM(CASE WHEN is_demo = 1 THEN 1 ELSE 0 END), 0) AS demo_count
        FROM query_logs
        WHERE created_at >= ?
        """,
        (cutoff,),
    )
    row = dict(cur.fetchone())
    conn.close()

    water_consumed = round(float(row["water_consumed_ml"]), 2)
    water_saved = round(float(row["water_saved_ml"]), 2)
    net_delta = round(water_saved - water_consumed, 2)
    cost_saved = round(float(row["cost_saved_usd"]), 6)
    live_count = int(row["live_count"])
    demo_count = int(row["demo_count"])

    if live_count > 0 and demo_count == 0:
        provenance = "live"
    elif live_count == 0:
        provenance = "demo"
    else:
        provenance = "mixed"

    return {
        "period": period,
        "water_consumed_ml": water_consumed,
        "water_saved_ml": water_saved,
        "water_baseline_ml": round(float(row["water_baseline_ml"]), 2),
        "net_delta_ml": net_delta,
        "cost_saved_usd": cost_saved,
        "query_count": int(row["query_count"]),
        "live_queries": live_count,
        "demo_queries": demo_count,
        "provenance": provenance,
    }


def is_db_empty() -> bool:
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM query_logs")
    count = cur.fetchone()[0]
    conn.close()
    return count == 0
