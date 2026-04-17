import logging
from datetime import UTC, datetime

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command
from aiogram.types import KeyboardButton, Message, ReplyKeyboardMarkup

from ai_podcast_bot.config import Settings
from ai_podcast_bot.db import Database
from ai_podcast_bot.jobs import JobQueue
from ai_podcast_bot.text import normalize_channel

logger = logging.getLogger(__name__)

MENU = ReplyKeyboardMarkup(
    keyboard=[
        [KeyboardButton(text="Установить канал"), KeyboardButton(text="Текущий канал")],
        [KeyboardButton(text="Получить сводку"), KeyboardButton(text="Помощь")],
    ],
    resize_keyboard=True,
)


class PodcastBotApp:
    def __init__(self, settings: Settings, database: Database, job_queue: JobQueue) -> None:
        self.settings = settings
        self.database = database
        self.job_queue = job_queue
        self.router = Router()
        self.waiting_for_channel: set[int] = set()
        self._register_handlers()

    def create_dispatcher(self) -> Dispatcher:
        dispatcher = Dispatcher()
        dispatcher.include_router(self.router)
        return dispatcher

    def _register_handlers(self) -> None:
        self.router.message(Command("start"))(self.start)
        self.router.message(Command("help"))(self.help)
        self.router.message(F.text == "Помощь")(self.help)
        self.router.message(F.text == "Установить канал")(self.ask_channel)
        self.router.message(F.text == "Текущий канал")(self.current_channel)
        self.router.message(F.text == "Получить сводку")(self.create_summary)
        self.router.message(F.text)(self.text_message)

    async def start(self, message: Message) -> None:
        self.database.upsert_user(message.from_user.id)
        await message.answer("Выбери действие.", reply_markup=MENU)

    async def help(self, message: Message) -> None:
        await message.answer(
            "Сначала установи канал, затем нажми «Получить сводку». "
            "Бот возьмёт до 10 сегодняшних постов и пришлёт аудио.",
            reply_markup=MENU,
        )

    async def ask_channel(self, message: Message) -> None:
        self.database.upsert_user(message.from_user.id)
        self.waiting_for_channel.add(message.from_user.id)
        await message.answer("Отправь @channel_name, ссылку t.me или имя канала.")

    async def current_channel(self, message: Message) -> None:
        channel = self.database.get_user_channel(message.from_user.id)
        if not channel:
            await message.answer("Канал пока не установлен.", reply_markup=MENU)
            return
        await message.answer(f"Текущий канал: {channel}", reply_markup=MENU)

    async def create_summary(self, message: Message) -> None:
        user_id = message.from_user.id
        self.database.upsert_user(user_id)
        channel = self.database.get_user_channel(user_id)
        if not channel:
            await message.answer("Сначала установи канал.", reply_markup=MENU)
            return

        active_job = self.database.get_active_job(user_id)
        if active_job:
            await message.answer("Задача уже в очереди или выполняется.", reply_markup=MENU)
            return

        last_request_at = self.database.get_last_request_at(user_id)
        if last_request_at:
            elapsed = (datetime.now(UTC) - last_request_at).total_seconds()
            if elapsed < self.settings.summary_cooldown_seconds:
                remaining = int(self.settings.summary_cooldown_seconds - elapsed)
                await message.answer(f"Подожди ещё {remaining} сек.", reply_markup=MENU)
                return

        job = self.database.create_job(user_id, channel)
        self.database.touch_user_request(user_id)
        await self.job_queue.enqueue(job)
        await message.answer("В очереди.", reply_markup=MENU)

    async def text_message(self, message: Message) -> None:
        user_id = message.from_user.id
        if user_id not in self.waiting_for_channel:
            await message.answer("Выбери действие в меню.", reply_markup=MENU)
            return

        channel = normalize_channel(message.text or "")
        if not channel or channel == "@":
            await message.answer("Не похоже на канал. Отправь @channel_name или ссылку t.me.")
            return

        self.database.set_user_channel(user_id, channel)
        self.waiting_for_channel.discard(user_id)
        await message.answer(f"Канал сохранён: {channel}", reply_markup=MENU)


async def run_bot(
    settings: Settings,
    database: Database,
    job_queue: JobQueue,
    bot: Bot,
) -> None:
    app = PodcastBotApp(settings, database, job_queue)
    dispatcher = app.create_dispatcher()
    await dispatcher.start_polling(bot)
