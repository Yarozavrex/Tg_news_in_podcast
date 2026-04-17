from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    telegram_bot_token: str = ""
    telegram_api_id: int | None = None
    telegram_api_hash: str = ""

    openrouter_api_key: str = ""
    openrouter_model: str = "openrouter/free"
    openrouter_base_url: str = "https://openrouter.ai/api/v1"

    tts_provider: str = "voxcpm2"
    voxcpm_model_id: str = "openbmb/VoxCPM2"
    voxcpm_device: str = "cpu"
    voxcpm_load_denoiser: bool = False
    voxcpm_optimize: bool = False
    voxcpm_local_files_only: bool = False
    voxcpm_dtype: str = "float32"
    voxcpm_reference_audio_path: str = ""

    app_env: str = "dev"
    log_level: str = "INFO"
    timezone: str = "Europe/Moscow"

    database_path: Path = Path("data") / "bot.sqlite3"
    audio_output_dir: Path = Path("data") / "audio"
    job_artifacts_dir: Path = Path("data") / "jobs"
    telethon_session_path: Path = Path("data") / "telethon" / "session"

    max_posts_per_summary: int = 10
    parser_scan_limit: int = 50
    max_script_chars: int = 6000
    max_tts_chars: int = 3500
    summary_cooldown_seconds: int = 60
    job_timeout_seconds: int = 60 * 60
    tts_cfg_value: float = 2.0
    tts_inference_steps: int = 10
    tts_max_len: int = 1200
    tts_normalize: bool = False

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()
