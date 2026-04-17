import asyncio
import logging

from aiogram import Bot

from ai_podcast_bot.bot import run_bot
from ai_podcast_bot.config import get_settings
from ai_podcast_bot.db import Database
from ai_podcast_bot.jobs import JobQueue
from ai_podcast_bot.llm import OpenRouterClient
from ai_podcast_bot.parser import TelegramChannelParser
from ai_podcast_bot.tts import VoxCPM2Service


async def main() -> None:
    settings = get_settings()
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    if not settings.telegram_bot_token:
        raise ValueError("TELEGRAM_BOT_TOKEN is required.")

    database = Database(settings.database_path)
    database.init()
    database.mark_interrupted_jobs_failed()

    bot = Bot(settings.telegram_bot_token)
    parser = TelegramChannelParser(settings)
    llm_client = OpenRouterClient(settings)
    tts_service = VoxCPM2Service(settings)
    job_queue = JobQueue(settings, database, parser, llm_client, tts_service, bot)

    await parser.start()
    job_queue.start()
    try:
        await run_bot(settings, database, job_queue, bot)
    finally:
        await job_queue.stop()
        await parser.stop()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
