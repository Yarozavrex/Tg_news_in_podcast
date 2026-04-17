import re
from collections.abc import Iterable

from ai_podcast_bot.models import ChannelPost

URL_RE = re.compile(r"https?://\S+|t\.me/\S+", re.IGNORECASE)
MENTION_RE = re.compile(r"(?<!\w)@\w+")
WHITESPACE_RE = re.compile(r"\s+")


def normalize_channel(value: str) -> str:
    channel = value.strip()
    channel = channel.removeprefix("https://t.me/")
    channel = channel.removeprefix("http://t.me/")
    channel = channel.removeprefix("t.me/")
    channel = channel.strip("/")
    if channel and not channel.startswith("@"):
        channel = f"@{channel}"
    return channel


def clean_post_text(text: str) -> str:
    text = URL_RE.sub("", text)
    text = MENTION_RE.sub("", text)
    text = text.replace("🔥", "").replace("👍", "").replace("👎", "")
    text = WHITESPACE_RE.sub(" ", text)
    return text.strip()


def format_posts_for_llm(posts: Iterable[ChannelPost]) -> str:
    chunks = []
    for index, post in enumerate(posts, start=1):
        text = clean_post_text(post.text)
        if text:
            chunks.append(f"Пост {index}. {text}")
    return "\n\n".join(chunks)
