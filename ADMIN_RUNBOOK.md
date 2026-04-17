# AI Podcast Bot Admin Runbook

## 1. Что Нужно Подготовить

### Telegram Bot Token

1. Открыть Telegram.
2. Найти `@BotFather`.
3. Выполнить `/newbot`.
4. Скопировать token.
5. Вписать в `.env`:

```dotenv
TELEGRAM_BOT_TOKEN=сюда_токен_бота
```

### Telegram API ID / Hash

Нужны для Telethon, потому что посты парсятся через твой Telegram user-account, а не через Bot API.

1. Открыть https://my.telegram.org/apps
2. Войти в свой Telegram.
3. Создать приложение.
4. Скопировать `api_id` и `api_hash`.
5. Вписать в `.env`:

```dotenv
TELEGRAM_API_ID=123456
TELEGRAM_API_HASH=сюда_api_hash
```

### OpenRouter API Key

Нужен для генерации сценария подкаста.

1. Открыть https://openrouter.ai/
2. Создать API key.
3. Вписать в `.env`:

```dotenv
OPENROUTER_API_KEY=сюда_openrouter_key
OPENROUTER_MODEL=openrouter/free
```

### Голос Для Озвучки

Пока в боте один системный голос, выбранный тобой.

1. Положить файл с голосом сюда:

```text
D:\ai_podcast_bot\data\voices\main_voice.wav
```

2. Вписать в `.env`:

```dotenv
VOXCPM_REFERENCE_AUDIO_PATH=data\voices\main_voice.wav
```

Лучше использовать чистый WAV: один голос, без музыки, без шума, без нескольких людей.

## 2. Первый Запуск

Открыть PowerShell:

```powershell
cd D:\ai_podcast_bot
```

Проверить зависимости:

```powershell
.\.venv\Scripts\python.exe -m pytest
```

Один раз авторизовать Telethon:

```powershell
.\.venv\Scripts\python.exe scripts\init_telethon.py
```

Он попросит телефон и код из Telegram. После этого появится session-файл:

```text
data\telethon\session.session
```

Запустить бота:

```powershell
.\.venv\Scripts\python.exe scripts\run_bot.py
```

## 3. Как Работает Pipeline

1. Пользователь в боте нажимает `Установить канал`.
2. Пользователь отправляет `@channel_name` или ссылку `t.me/channel_name`.
3. Бот сохраняет канал в SQLite.
4. Пользователь нажимает `Получить сводку`.
5. Создаётся job.
6. Один worker берёт job из очереди.
7. Telethon парсит до 10 сегодняшних постов.
8. Посты чистятся и форматируются.
9. OpenRouter делает сценарий.
10. VoxCPM2 делает WAV на CPU.
11. Бот отправляет WAV пользователю.

## 4. Где Что Лежит

SQLite база:

```text
data\bot.sqlite3
```

В этой Windows-среде SQLite работает с `journal_mode=MEMORY`, потому что обычный
journal-файл иногда блокируется правами файловой системы. База всё равно
сохраняется в `data\bot.sqlite3`.

Аудио:

```text
data\audio
```

Debug artifacts по задачам:

```text
data\jobs\<job_id>
```

Telethon session:

```text
data\telethon\session.session
```

Reference voice:

```text
data\voices\main_voice.wav
```

Экспорт таблиц:

```text
data\exports
```

## 5. Как Смотреть Что Происходит

### Последние Пользователи

```powershell
.\.venv\Scripts\python.exe scripts\admin.py users
```

Показать больше:

```powershell
.\.venv\Scripts\python.exe scripts\admin.py users --limit 100
```

### Последние Задачи

```powershell
.\.venv\Scripts\python.exe scripts\admin.py jobs
```

### Одна Конкретная Задача

```powershell
.\.venv\Scripts\python.exe scripts\admin.py job 12
```

Покажет поля job и список файлов в:

```text
data\jobs\12
```

### Список Artifact-Папок

```powershell
.\.venv\Scripts\python.exe scripts\admin.py artifacts
```

### Экспорт Таблиц В CSV/Markdown

```powershell
.\.venv\Scripts\python.exe scripts\admin.py export
```

После этого можно открыть в VS Code:

```text
data\exports\users.csv
data\exports\users.md
data\exports\jobs.csv
data\exports\jobs.md
```

## 6. Что Смотреть В `data\jobs\<job_id>`

```text
raw_posts.json
```

Сырые посты из Telegram и очищенная версия каждого поста.

```text
llm_input.txt
```

Текст, который ушёл в OpenRouter.

```text
script.txt
```

Сценарий, который вернула LLM.

```text
tts_input.txt
```

Текст, который ушёл в VoxCPM2 после ограничения длины.

```text
audio_path.txt
```

Путь к итоговому WAV.

## 7. Настройки В `.env`

Основные:

```dotenv
TELEGRAM_BOT_TOKEN=
TELEGRAM_API_ID=
TELEGRAM_API_HASH=
OPENROUTER_API_KEY=
OPENROUTER_MODEL=openrouter/free
```

CPU TTS:

```dotenv
VOXCPM_DEVICE=cpu
VOXCPM_OPTIMIZE=false
VOXCPM_DTYPE=float32
VOXCPM_REFERENCE_AUDIO_PATH=data\voices\main_voice.wav
```

Ограничения:

```dotenv
MAX_POSTS_PER_SUMMARY=10
PARSER_SCAN_LIMIT=50
MAX_SCRIPT_CHARS=6000
MAX_TTS_CHARS=3500
SUMMARY_COOLDOWN_SECONDS=60
JOB_TIMEOUT_SECONDS=3600
```

TTS качество/скорость:

```dotenv
TTS_CFG_VALUE=2.0
TTS_INFERENCE_STEPS=10
TTS_MAX_LEN=1200
TTS_NORMALIZE=false
```

Если CPU слишком долго считает, уменьшать:

```dotenv
MAX_TTS_CHARS
TTS_MAX_LEN
TTS_INFERENCE_STEPS
```

## 8. Статусы Job

```text
queued
processing
done
failed
```

Если job зависла и процесс был перезапущен, старые `queued` / `processing` задачи при старте помечаются как `failed`.

## 9. Типовые Команды

Запуск бота:

```powershell
.\.venv\Scripts\python.exe scripts\run_bot.py
```

Посмотреть последние задачи:

```powershell
.\.venv\Scripts\python.exe scripts\admin.py jobs
```

Посмотреть конкретную задачу:

```powershell
.\.venv\Scripts\python.exe scripts\admin.py job 1
```

Экспортировать таблицы:

```powershell
.\.venv\Scripts\python.exe scripts\admin.py export
```

Тест TTS вручную:

```powershell
.\.venv\Scripts\python.exe scripts\synthesize_txt.py test.txt --output outputs\test.wav --limit-chars 120 --steps 10 --max-len 240 --local-files-only
```
