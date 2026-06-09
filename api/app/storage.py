import json
import sqlite3
import threading
from datetime import UTC, datetime
from pathlib import Path

from app.models import LeadCreate, LeadRecord, LeadStatus


class LeadStorage:
    """Минимальное SQLite-хранилище для демо-бота менеджера."""

    def __init__(self, db_path: str) -> None:
        self.db_path = db_path
        self._lock = threading.Lock()
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS leads (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    created_at TEXT NOT NULL,
                    status TEXT NOT NULL,
                    lead_json TEXT NOT NULL,
                    qualification_json TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def create(self, payload: LeadCreate) -> LeadRecord:
        created_at = datetime.now(UTC).isoformat()
        with self._lock, self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO leads (created_at, status, lead_json, qualification_json)
                VALUES (?, ?, ?, ?)
                """,
                (
                    created_at,
                    LeadStatus.NEW.value,
                    payload.lead.model_dump_json(),
                    payload.qualification.model_dump_json(),
                ),
            )
            conn.commit()
            lead_id = int(cursor.lastrowid)
        record = self.get(lead_id)
        if record is None:
            raise RuntimeError("Лид был создан, но не найден в SQLite")
        return record

    def get(self, lead_id: int) -> LeadRecord | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM leads WHERE id = ?", (lead_id,)
            ).fetchone()
        return self._row_to_record(row) if row else None

    def list_recent(self, limit: int = 10) -> list[LeadRecord]:
        safe_limit = max(1, min(limit, 50))
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM leads ORDER BY id DESC LIMIT ?", (safe_limit,)
            ).fetchall()
        return [self._row_to_record(row) for row in rows]

    def update_status(self, lead_id: int, status: LeadStatus) -> LeadRecord | None:
        with self._lock, self._connect() as conn:
            conn.execute(
                "UPDATE leads SET status = ? WHERE id = ?", (status.value, lead_id)
            )
            conn.commit()
        return self.get(lead_id)

    @staticmethod
    def _row_to_record(row: sqlite3.Row) -> LeadRecord:
        return LeadRecord(
            id=row["id"],
            created_at=datetime.fromisoformat(row["created_at"]),
            status=LeadStatus(row["status"]),
            lead=json.loads(row["lead_json"]),
            qualification=json.loads(row["qualification_json"]),
        )
