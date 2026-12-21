from __future__ import annotations

import json
import sqlite3
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from ..config import JOBS_DIR

DB_PATH = JOBS_DIR / "jobs.sqlite"
_lock = threading.Lock()


def _connect() -> sqlite3.Connection:
    JOBS_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with _lock:
        conn = _connect()
        try:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS jobs (
                    id TEXT PRIMARY KEY,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    filename TEXT,
                    test_id TEXT,
                    error TEXT,
                    meta_json TEXT
                )
                """
            )
            conn.commit()
        finally:
            conn.close()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def create_job(filename: str, test_id: str | None = None) -> str:
    job_id = uuid.uuid4().hex[:12]
    now = _now()
    job_dir = JOBS_DIR / job_id
    job_dir.mkdir(parents=True, exist_ok=True)
    with _lock:
        conn = _connect()
        try:
            conn.execute(
                "INSERT INTO jobs (id, status, created_at, updated_at, filename, test_id, error, meta_json) VALUES (?,?,?,?,?,?,?,?)",
                (job_id, "queued", now, now, filename, test_id, None, "{}"),
            )
            conn.commit()
        finally:
            conn.close()
    return job_id


def update_job(
    job_id: str,
    *,
    status: str | None = None,
    error: str | None = None,
    meta: dict[str, Any] | None = None,
) -> None:
    with _lock:
        conn = _connect()
        try:
            row = conn.execute("SELECT meta_json FROM jobs WHERE id=?", (job_id,)).fetchone()
            if not row:
                return
            current_meta = json.loads(row["meta_json"] or "{}")
            if meta:
                current_meta.update(meta)
            fields = ["updated_at=?"]
            values: list[Any] = [_now()]
            if status is not None:
                fields.append("status=?")
                values.append(status)
            if error is not None:
                fields.append("error=?")
                values.append(error)
            fields.append("meta_json=?")
            values.append(json.dumps(current_meta))
            values.append(job_id)
            conn.execute(f"UPDATE jobs SET {', '.join(fields)} WHERE id=?", values)
            conn.commit()
        finally:
            conn.close()


def get_job(job_id: str) -> dict[str, Any] | None:
    with _lock:
        conn = _connect()
        try:
            row = conn.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
            if not row:
                return None
            data = dict(row)
            data["meta"] = json.loads(data.pop("meta_json") or "{}")
            return data
        finally:
            conn.close()


def job_dir(job_id: str) -> Path:
    path = JOBS_DIR / job_id
    path.mkdir(parents=True, exist_ok=True)
    return path


def run_in_background(fn: Callable[[], None]) -> None:
    thread = threading.Thread(target=fn, daemon=True)
    thread.start()
