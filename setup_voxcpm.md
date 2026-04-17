# Setup VoxCPM2 in Current Project Directory

## Цель

Развернуть локальное окружение для Telegram-бота и подготовить VoxCPM2 для генерации аудио.

Официально VoxCPM2 рассчитан на Python 3.10+, PyTorch 2.5+, CUDA 12+ и примерно 8 GB VRAM.

В этом проекте целевой режим - CPU-only. Это будет заметно медленнее CUDA, поэтому дальше TTS лучше запускать как фоновую задачу, а на первом этапе генерировать короткие аудио.

## 1. Создать виртуальное окружение

```powershell
python -m venv .venv
```

## 2. Активировать окружение

```powershell
.\.venv\Scripts\Activate.ps1
```

Если PowerShell блокирует активацию:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## 3. Обновить pip и установить зависимости

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## 4. Создать `.env`

```powershell
Copy-Item .env.example .env
```

Заполнить токены Telegram, Dify и OpenRouter.

Для CPU-режима оставить:

```dotenv
VOXCPM_DEVICE=cpu
VOXCPM_OPTIMIZE=false
VOXCPM_LOAD_DENOISER=false
```

`VOXCPM_OPTIMIZE=false` обязателен для CPU: встроенная оптимизация VoxCPM2 рассчитана на CUDA.

## 5. Запустить тест VoxCPM2

```powershell
python scripts\voxcpm_smoke_test.py
```

Результат: `outputs\voxcpm_smoke_test.wav`.

## 6. Запуск Telegram-бота

Заполнить `.env`:

```dotenv
TELEGRAM_BOT_TOKEN=
TELEGRAM_API_ID=
TELEGRAM_API_HASH=
OPENROUTER_API_KEY=
OPENROUTER_MODEL=openrouter/free
```

Один раз авторизовать Telethon user-session:

```powershell
.\.venv\Scripts\python.exe scripts\init_telethon.py
```

Запустить бота:

```powershell
.\.venv\Scripts\python.exe scripts\run_bot.py
```

Для проверки своего текста создать UTF-8 `.txt` и запустить:

```powershell
python scripts\synthesize_txt.py path\to\sample.txt --limit-chars 300
```

Полезные параметры для CPU:

- `--limit-chars 300` ограничивает первый тест коротким фрагментом.
- `--steps 6` быстрее, но качество может быть ниже.
- `--steps 10` базовый режим по умолчанию.
- `--cfg 1.5` или `--cfg 2.0` меняет силу guidance.
- `--normalize` включает нормализацию текста VoxCPM.
- `--local-files-only` запрещает скачивание и использует только локальный кеш модели.
