import sqlite3
from datetime import UTC, datetime
from pathlib import Path

from ai_podcast_bot.models import JobStatus, SummaryJob


def utc_now_iso() -> str:
    return datetime.now(UTC).isoformat()


class Database:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA journal_mode=MEMORY")
        return connection

    def init(self) -> None:
        with self.connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY,
                    channel TEXT,
                    last_request_at TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS jobs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    channel TEXT NOT NULL,
                    status TEXT NOT NULL,
                    script_text TEXT,
                    audio_path TEXT,
                    error TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    started_at TEXT,
                    finished_at TEXT
                )
                """
            )

    def mark_interrupted_jobs_failed(self) -> None:
        now = utc_now_iso()
        with self.connect() as connection:
            connection.execute(
                """
                UPDATE jobs
                SET status = ?, error = ?, finished_at = ?, updated_at = ?
                WHERE status IN (?, ?)
                """,
                (
                    JobStatus.FAILED.value,
                    "Задача была прервана при остановке процесса",
                    now,
                    now,
                    JobStatus.QUEUED.value,
                    JobStatus.PROCESSING.value,
                ),
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS jobs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    channel TEXT NOT NULL,
                    status TEXT NOT NULL,
                    script_text TEXT,
                    audio_path TEXT,
                    error TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    started_at TEXT,
                    finished_at TEXT
                )
                """
            )

    def upsert_user(self, user_id: int) -> None:
        now = utc_now_iso()
        with self.connect() as connection:
            connection.execute(
                """
                INSERT INTO users (id, created_at, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET updated_at = excluded.updated_at
                """,
                (user_id, now, now),
            )

    def set_user_channel(self, user_id: int, channel: str) -> None:
        now = utc_now_iso()
        with self.connect() as connection:
            connection.execute(
                """
                INSERT INTO users (id, channel, created_at, updated_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    channel = excluded.channel,
                    updated_at = excluded.updated_at
                """,
                (user_id, channel, now, now),
            )

    def get_user_channel(self, user_id: int) -> str | None:
        with self.connect() as connection:
            row = connection.execute(
                "SELECT channel FROM users WHERE id = ?",
                (user_id,),
            ).fetchone()
        return row["channel"] if row and row["channel"] else None

    def get_last_request_at(self, user_id: int) -> datetime | None:
        with self.connect() as connection:
            row = connection.execute(
                "SELECT last_request_at FROM users WHERE id = ?", (user_id,)
            ).fetchone()
        if not row or not row["last_request_at"]:
            return None
        return datetime.fromisoformat(row["last_request_at"])

    def touch_user_request(self, user_id: int) -> None:
        now = utc_now_iso()
        with self.connect() as connection:
            connection.execute(
                "UPDATE users SET last_request_at = ?, updated_at = ? WHERE id = ?",
                (now, now, user_id),
            )

    def get_active_job(self, user_id: int) -> SummaryJob | None:
        with self.connect() as connection:
            row = connection.execute(
                """
                SELECT * FROM jobs
                WHERE user_id = ? AND status IN (?, ?)
                ORDER BY id DESC
                LIMIT 1
                """,
                (user_id, JobStatus.QUEUED.value, JobStatus.PROCESSING.value),
            ).fetchone()
        return self._row_to_job(row) if row else None

    def create_job(self, user_id: int, channel: str) -> SummaryJob:
        now = utc_now_iso()
        with self.connect() as connection:
            cursor = connection.execute(
                """
                INSERT INTO jobs (user_id, channel, status, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (user_id, channel, JobStatus.QUEUED.value, now, now),
            )
            job_id = int(cursor.lastrowid)
        return SummaryJob(id=job_id, user_id=user_id, channel=channel, status=JobStatus.QUEUED)

    def set_job_processing(self, job_id: int) -> None:
        now = utc_now_iso()
        with self.connect() as connection:
            connection.execute(
                "UPDATE jobs SET status = ?, started_at = ?, updated_at = ? WHERE id = ?",
                (JobStatus.PROCESSING.value, now, now, job_id),
            )

    def set_job_done(self, job_id: int, script_text: str, audio_path: Path) -> None:
        now = utc_now_iso()
        with self.connect() as connection:
            connection.execute(
                """
                UPDATE jobs
                SET status = ?, script_text = ?, audio_path = ?, finished_at = ?, updated_at = ?
                WHERE id = ?
                """,
                (JobStatus.DONE.value, script_text, str(audio_path), now, now, job_id),
            )

    def set_job_failed(self, job_id: int, error: str) -> None:
        now = utc_now_iso()
        with self.connect() as connection:
            connection.execute(
                """
                UPDATE jobs
                SET status = ?, error = ?, finished_at = ?, updated_at = ?
                WHERE id = ?
                """,
                (JobStatus.FAILED.value, error[:2000], now, now, job_id),
            )

    def get_job(self, job_id: int) -> SummaryJob | None:
        with self.connect() as connection:
            row = connection.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        return self._row_to_job(row) if row else None

    @staticmethod
    def _row_to_job(row: sqlite3.Row) -> SummaryJob:
        audio_path = Path(row["audio_path"]) if row["audio_path"] else None
        return SummaryJob(
            id=row["id"],
            user_id=row["user_id"],
            channel=row["channel"],
            status=JobStatus(row["status"]),
            script_text=row["script_text"],
            audio_path=audio_path,
            error=row["error"],
        )
