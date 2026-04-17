from datetime import datetime
from zoneinfo import ZoneInfo

from telethon import TelegramClient

from ai_podcast_bot.config import Settings
from ai_podcast_bot.models import ChannelPost
from ai_podcast_bot.text import normalize_channel


class TelegramChannelParser:
    def __init__(self, settings: Settings) -> None:
        if settings.telegram_api_id is None or not settings.telegram_api_hash:
            raise ValueError("TELEGRAM_API_ID and TELEGRAM_API_HASH are required for Telethon.")

        self.settings = settings
        settings.telethon_session_path.parent.mkdir(parents=True, exist_ok=True)
        self.client = TelegramClient(
            str(settings.telethon_session_path),
            settings.telegram_api_id,
            settings.telegram_api_hash,
        )

    async def start(self, *, interactive: bool = False) -> None:
        if interactive:
            await self.client.start()
            return

        await self.client.connect()
        if not await self.client.is_user_authorized():
            raise ValueError(
                "Telethon session is not authorized. Run scripts/init_telethon.py first."
            )

    async def stop(self) -> None:
        await self.client.disconnect()

    async def get_today_posts(self, channel: str) -> list[ChannelPost]:
        timezone = ZoneInfo(self.settings.timezone)
        today = datetime.now(timezone).date()
        normalized_channel = normalize_channel(channel)
        entity = await self.client.get_entity(normalized_channel)

        posts: list[ChannelPost] = []
        async for message in self.client.iter_messages(
            entity,
            limit=self.settings.parser_scan_limit,
        ):
            if not message.message:
                continue

            message_date = message.date.astimezone(timezone)
            if message_date.date() != today:
                if message_date.date() < today:
                    break
                continue

            url = None
            username = getattr(entity, "username", None)
            if username:
                url = f"https://t.me/{username}/{message.id}"

            posts.append(ChannelPost(text=message.message, date=message_date, url=url))
            if len(posts) >= self.settings.max_posts_per_summary:
                break

        return posts
