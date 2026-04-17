import asyncio
import logging
from datetime import UTC, datetime
from pathlib import Path

from aiogram import Bot
from aiogram.types import FSInputFile

from ai_podcast_bot.artifacts import JobArtifacts
from ai_podcast_bot.config import Settings
from ai_podcast_bot.db import Database
from ai_podcast_bot.llm import OpenRouterClient
from ai_podcast_bot.models import SummaryJob
from ai_podcast_bot.parser import TelegramChannelParser
from ai_podcast_bot.text import format_posts_for_llm
from ai_podcast_bot.tts import VoxCPM2Service

logger = logging.getLogger(__name__)


class JobQueue:
    def __init__(
        self,
        settings: Settings,
        database: Database,
        parser: TelegramChannelParser,
        llm_client: OpenRouterClient,
        tts_service: VoxCPM2Service,
        bot: Bot,
    ) -> None:
        self.settings = settings
        self.database = database
        self.parser = parser
        self.llm_client = llm_client
        self.tts_service = tts_service
        self.bot = bot
        self.queue: asyncio.Queue[int] = asyncio.Queue()
        self.worker_task: asyncio.Task | None = None

    def start(self) -> None:
        if self.worker_task is None:
            self.worker_task = asyncio.create_task(self._worker())

    async def stop(self) -> None:
        if self.worker_task is None:
            return
        self.worker_task.cancel()
        try:
            await self.worker_task
        except asyncio.CancelledError:
            pass

    async def enqueue(self, job: SummaryJob) -> None:
        await self.queue.put(job.id)

    async def _worker(self) -> None:
        while True:
            job_id = await self.queue.get()
            try:
                await asyncio.wait_for(
                    self._process_job(job_id),
                    timeout=self.settings.job_timeout_seconds,
                )
            except Exception:
                logger.exception("Job %s failed", job_id)
                self.database.set_job_failed(job_id, "Ошибка выполнения задачи")
                job = self.database.get_job(job_id)
                if job:
                    await self.bot.send_message(job.user_id, "Ошибка при создании сводки.")
            finally:
                self.queue.task_done()

    async def _process_job(self, job_id: int) -> None:
        job = self.database.get_job(job_id)
        if job is None:
            return

        self.database.set_job_processing(job_id)
        artifacts = JobArtifacts(self.settings.job_artifacts_dir, job_id)
        await self.bot.send_message(job.user_id, "Готовлю сводку. Это может занять время.")

        posts = await self.parser.get_today_posts(job.channel)
        if not posts:
            self.database.set_job_failed(job_id, "Сегодня нет постов в этом канале")
            await self.bot.send_message(job.user_id, "Сегодня нет постов в этом канале")
            return

        artifacts.write_posts(posts)
        posts_text = format_posts_for_llm(posts)
        artifacts.write_text("llm_input.txt", posts_text)
        script_text = await self.llm_client.generate_podcast_script(posts_text)
        artifacts.write_text("script.txt", script_text)
        tts_text = script_text[: self.settings.max_tts_chars].strip()
        artifacts.write_text("tts_input.txt", tts_text)
        audio_path = self._audio_path(job)

        await asyncio.to_thread(
            self.tts_service.synthesize_to_file,
            tts_text,
            audio_path,
            cfg_value=self.settings.tts_cfg_value,
            inference_timesteps=self.settings.tts_inference_steps,
            max_len=self.settings.tts_max_len,
            normalize=self.settings.tts_normalize,
        )

        self.database.set_job_done(job_id, script_text, audio_path)
        artifacts.write_audio_path(audio_path)
        await self.bot.send_audio(
            job.user_id,
            FSInputFile(audio_path),
            caption="Готово. Отправляю аудио-сводку.",
        )

    def _audio_path(self, job: SummaryJob) -> Path:
        self.settings.audio_output_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
        return self.settings.audio_output_dir / f"user_{job.user_id}_job_{job.id}_{timestamp}.wav"
