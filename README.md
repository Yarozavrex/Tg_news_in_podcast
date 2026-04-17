# AI Podcast Bot

Telegram bot that turns fresh Telegram channel posts into a short podcast episode.

Current MVP flow:

1. User opens the bot and saves one Telegram channel.
2. The backend reads today's channel posts through a maintainer-owned Telethon session.
3. The collected posts are cleaned and written to job artifacts.
4. OpenRouter generates a podcast script from the posts.
5. Local VoxCPM2 generates a WAV file on CPU.
6. The bot sends the audio file back to the user.

## Current Status

This repository is an MVP scaffold, not a production deployment.

Implemented:

- Telegram bot UI with `aiogram`.
- Telegram channel parsing with `Telethon`.
- OpenRouter LLM client.
- Local VoxCPM2 TTS service.
- One fixed maintainer-provided reference voice for TTS.
- SQLite storage for users and jobs.
- FIFO background job worker.
- Per-job debug artifacts for raw posts, LLM input, script, TTS input, and audio path.
- Admin CLI for inspecting users, jobs, and exported tables.
- Tests for config, database behavior, and text processing.

Important limitations:

- VoxCPM2 is configured for CPU by default, so generation is slow.
- Users do not authenticate their own Telegram accounts; parsing uses the maintainer's Telethon session.
- The bot currently supports one saved channel per user.
- The bot uses one fixed system voice selected by the maintainer.
- Dify is not used in the current code path; OpenRouter is called directly.

## Requirements

- Python 3.11.
- Telegram bot token from BotFather.
- Telegram API ID and API hash from `my.telegram.org`.
- OpenRouter API key.
- Enough disk space for the VoxCPM2 model download.

The project was developed on Windows PowerShell. Linux/macOS should work with equivalent shell commands, but the examples below use Windows paths.

## Installation

Clone the repository and enter it:

```powershell
git clone <repo-url>
cd ai_podcast_bot
```

Create and prepare a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install -e . --no-build-isolation
```

Create local config:

```powershell
Copy-Item .env.example .env
```

Fill `.env`:

```dotenv
TELEGRAM_BOT_TOKEN=your_botfather_token
TELEGRAM_API_ID=your_telegram_api_id
TELEGRAM_API_HASH=your_telegram_api_hash
OPENROUTER_API_KEY=your_openrouter_key
OPENROUTER_MODEL=openrouter/free

VOXCPM_DEVICE=cpu
VOXCPM_OPTIMIZE=false
VOXCPM_LOAD_DENOISER=false
VOXCPM_DTYPE=float32
VOXCPM_REFERENCE_AUDIO_PATH=data/voices/main_voice.wav
```

Local `.env`, voice files, Telegram sessions, SQLite databases, generated audio, and model/runtime artifacts are ignored by git.

## Fixed Voice

The bot uses one maintainer-selected voice. Put a clean reference audio file here:

```text
data/voices/main_voice.wav
```

Then keep this setting in `.env`:

```dotenv
VOXCPM_REFERENCE_AUDIO_PATH=data/voices/main_voice.wav
```

VoxCPM2 uses this file as a reference during synthesis. This is not training or permanent voice registration; the path is passed to the model for each generation.

## First Telegram Login

Telethon needs a user session once, because the parser reads channels through a Telegram user account:

```powershell
.\.venv\Scripts\python.exe scripts\init_telethon.py
```

The script asks for the phone number and Telegram login code. If the account has a cloud password, Telegram may ask for it. After successful login, the session is saved under `data/telethon/` and reused by the bot.

## Run The Bot

```powershell
.\.venv\Scripts\python.exe scripts\run_bot.py
```

In Telegram:

1. Send `/start`.
2. Choose channel setup.
3. Enter a public channel username or link.
4. Start podcast generation.

## Manual TTS Test

Create any UTF-8 `.txt` file and run:

```powershell
.\.venv\Scripts\python.exe scripts\synthesize_txt.py path\to\sample.txt --output outputs\sample.wav --limit-chars 300 --steps 10 --local-files-only
```

Useful flags:

- `--output` sets the WAV output path.
- `--limit-chars` limits input text length for faster tests.
- `--steps` controls generation steps. Lower is faster, higher is usually better.
- `--cfg` changes guidance strength.
- `--max-len` sets VoxCPM2 max generation length.
- `--normalize` enables text normalization.
- `--local-files-only` prevents Hugging Face downloads and uses cached files only.
- `--no-reference-audio` ignores the configured reference voice for one run.

On this CPU setup, `float32` is the recommended dtype. It was clearer and less electronic than `bfloat16` in local tests.

## Admin CLI

Show users:

```powershell
.\.venv\Scripts\python.exe scripts\admin.py users
```

Show jobs:

```powershell
.\.venv\Scripts\python.exe scripts\admin.py jobs
```

Export CSV tables:

```powershell
.\.venv\Scripts\python.exe scripts\admin.py export --output data\exports
```

More detailed operator notes are in `ADMIN_RUNBOOK.md`.

## Runtime Files

Default local paths:

- `data/bot.sqlite3` - SQLite database.
- `data/telethon/session.session` - Telethon user session.
- `data/voices/main_voice.wav` - local reference voice.
- `data/audio/` - generated bot audio.
- `data/jobs/<job_id>/` - debug artifacts.
- `outputs/` - manual TTS outputs.

Each job artifact directory can contain:

- `raw_posts.json` - raw and cleaned Telegram posts.
- `llm_input.txt` - exact text sent to OpenRouter.
- `script.txt` - generated podcast script.
- `tts_input.txt` - text sent to VoxCPM2.
- `audio_path.txt` - generated WAV path.

## Checks

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m ruff check .
```
