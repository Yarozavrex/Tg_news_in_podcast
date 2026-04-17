import asyncio

from ai_podcast_bot.config import get_settings
from ai_podcast_bot.parser import TelegramChannelParser


async def main() -> None:
    parser = TelegramChannelParser(get_settings())
    await parser.start(interactive=True)
    try:
        me = await parser.client.get_me()
        print(f"Telethon session is ready: {me.id} @{me.username or ''}")
    finally:
        await parser.stop()


if __name__ == "__main__":
    asyncio.run(main())
