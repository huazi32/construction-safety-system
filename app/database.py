import json
import sqlite3
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from .config import settings


FALLBACK_DB_PATH = Path(tempfile.gettempdir()) / "construction-safety-system-runtime" / "safety_system.db"
ACTIVE_DB_PATH = Path(settings.db_path)


def _row_to_dict(cursor: sqlite3.Cursor, row: sqlite3.Row) -> dict[str, Any]:
    return {column[0]: row[index] for index, column in enumerate(cursor.description)}


def _is_readonly_error(exc: Exception) -> bool:
    return isinstance(exc, sqlite3.OperationalError) and "readonly" in str(exc).lower()


def _set_active_db_path(path: Path) -> None:
    global ACTIVE_DB_PATH
    ACTIVE_DB_PATH = path


def _connect(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(str(db_path))
    connection.row_factory = _row_to_dict
    return connection


def _ensure_schema(connection: sqlite3.Connection) -> None:
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS inspections (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            site_name TEXT NOT NULL,
            image_path TEXT,
            created_at TEXT NOT NULL,
            total_workers INTEGER NOT NULL,
            helmet_compliant INTEGER NOT NULL,
            vest_compliant INTEGER NOT NULL,
            gloves_compliant INTEGER NOT NULL,
            mask_compliant INTEGER NOT NULL,
            risk_level TEXT NOT NULL,
            score REAL NOT NULL,
            violations_json TEXT NOT NULL,
            recommendations_json TEXT NOT NULL,
            summary_json TEXT NOT NULL
        )
        """
    )


@contextmanager
def get_connection() -> Iterator[sqlite3.Connection]:
    connection = _connect(ACTIVE_DB_PATH)
    try:
        yield connection
        connection.commit()
    finally:
        connection.close()


def init_db() -> None:
    global ACTIVE_DB_PATH

    try:
        with _connect(ACTIVE_DB_PATH) as connection:
            _ensure_schema(connection)
            connection.commit()
    except sqlite3.OperationalError as exc:
        if not _is_readonly_error(exc):
            raise
        _set_active_db_path(FALLBACK_DB_PATH)
        with _connect(ACTIVE_DB_PATH) as connection:
            _ensure_schema(connection)
            connection.commit()


def insert_inspection(payload: dict[str, Any]) -> int:
    try:
        with get_connection() as connection:
            cursor = connection.execute(
                """
                INSERT INTO inspections (
                    site_name,
                    image_path,
                    created_at,
                    total_workers,
                    helmet_compliant,
                    vest_compliant,
                    gloves_compliant,
                    mask_compliant,
                    risk_level,
                    score,
                    violations_json,
                    recommendations_json,
                    summary_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    payload["site_name"],
                    payload.get("image_path"),
                    payload["created_at"],
                    payload["total_workers"],
                    payload["helmet_compliant"],
                    payload["vest_compliant"],
                    payload["gloves_compliant"],
                    payload["mask_compliant"],
                    payload["risk_level"],
                    payload["score"],
                    json.dumps(payload["violations"], ensure_ascii=False),
                    json.dumps(payload["recommendations"], ensure_ascii=False),
                    json.dumps(payload["summary"], ensure_ascii=False),
                ),
            )
            return int(cursor.lastrowid)
    except sqlite3.OperationalError as exc:
        if not _is_readonly_error(exc):
            raise
        _set_active_db_path(FALLBACK_DB_PATH)
        init_db()
        with get_connection() as connection:
            cursor = connection.execute(
                """
                INSERT INTO inspections (
                    site_name,
                    image_path,
                    created_at,
                    total_workers,
                    helmet_compliant,
                    vest_compliant,
                    gloves_compliant,
                    mask_compliant,
                    risk_level,
                    score,
                    violations_json,
                    recommendations_json,
                    summary_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    payload["site_name"],
                    payload.get("image_path"),
                    payload["created_at"],
                    payload["total_workers"],
                    payload["helmet_compliant"],
                    payload["vest_compliant"],
                    payload["gloves_compliant"],
                    payload["mask_compliant"],
                    payload["risk_level"],
                    payload["score"],
                    json.dumps(payload["violations"], ensure_ascii=False),
                    json.dumps(payload["recommendations"], ensure_ascii=False),
                    json.dumps(payload["summary"], ensure_ascii=False),
                ),
            )
            return int(cursor.lastrowid)


def list_inspections(limit: int = 20) -> list[dict[str, Any]]:
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT *
            FROM inspections
            ORDER BY datetime(created_at) DESC, id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return _decode_rows(rows)


def dashboard_stats() -> dict[str, Any]:
    with get_connection() as connection:
        aggregate = connection.execute(
            """
            SELECT
                COUNT(*) AS inspection_count,
                COALESCE(SUM(total_workers), 0) AS worker_count,
                COALESCE(SUM(helmet_compliant), 0) AS helmet_count,
                COALESCE(SUM(vest_compliant), 0) AS vest_count,
                COALESCE(SUM(gloves_compliant), 0) AS gloves_count,
                COALESCE(SUM(mask_compliant), 0) AS mask_count,
                COALESCE(AVG(score), 0) AS avg_score
            FROM inspections
            """
        ).fetchone()
        risk_rows = connection.execute(
            """
            SELECT risk_level, COUNT(*) AS count
            FROM inspections
            GROUP BY risk_level
            """
        ).fetchall()

    risk_breakdown = {row["risk_level"]: row["count"] for row in risk_rows}
    worker_count = aggregate["worker_count"] or 0
    helmet_count = aggregate["helmet_count"] or 0

    def rate(value: int) -> float:
        if worker_count == 0:
            return 0.0
        return round(value / worker_count * 100, 1)

    return {
        "inspection_count": aggregate["inspection_count"] or 0,
        "worker_count": worker_count,
        "average_score": round(float(aggregate["avg_score"] or 0), 1),
        "helmet_rate": rate(helmet_count),
        "helmet_missing_count": max(worker_count - helmet_count, 0),
        "vest_rate": rate(aggregate["vest_count"] or 0),
        "gloves_rate": rate(aggregate["gloves_count"] or 0),
        "mask_rate": rate(aggregate["mask_count"] or 0),
        "risk_breakdown": risk_breakdown,
    }


def _decode_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    decoded = []
    for row in rows:
        row["violations"] = json.loads(row.pop("violations_json"))
        row["recommendations"] = json.loads(row.pop("recommendations_json"))
        row["summary"] = json.loads(row.pop("summary_json"))
        decoded.append(row)
    return decoded
