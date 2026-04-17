import json
from pathlib import Path

from ai_podcast_bot.models import ChannelPost
from ai_podcast_bot.text import clean_post_text


class JobArtifacts:
    def __init__(self, root_dir: Path, job_id: int) -> None:
        self.path = root_dir / str(job_id)
        self.path.mkdir(parents=True, exist_ok=True)

    def write_posts(self, posts: list[ChannelPost]) -> None:
        payload = [
            {
                "date": post.date.isoformat(),
                "url": post.url,
                "text": post.text,
                "clean_text": clean_post_text(post.text),
            }
            for post in posts
        ]
        self._write_text("raw_posts.json", json.dumps(payload, ensure_ascii=False, indent=2))

    def write_text(self, filename: str, content: str) -> None:
        self._write_text(filename, content)

    def write_audio_path(self, audio_path: Path) -> None:
        self._write_text("audio_path.txt", str(audio_path))

    def _write_text(self, filename: str, content: str) -> None:
        (self.path / filename).write_text(content, encoding="utf-8")
