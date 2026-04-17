from pathlib import Path

from ai_podcast_bot.db import Database
from ai_podcast_bot.models import JobStatus


def test_user_channel_and_job_flow(tmp_path: Path) -> None:
    database = Database(tmp_path / "bot.sqlite3")
    database.init()

    database.set_user_channel(123, "@news")
    assert database.get_user_channel(123) == "@news"

    job = database.create_job(123, "@news")
    assert job.status == JobStatus.QUEUED
    assert database.get_active_job(123) is not None

    database.set_job_processing(job.id)
    database.set_job_done(job.id, "script", Path("out.wav"))

    completed = database.get_job(job.id)
    assert completed is not None
    assert completed.status == JobStatus.DONE
    assert completed.audio_path == Path("out.wav")
