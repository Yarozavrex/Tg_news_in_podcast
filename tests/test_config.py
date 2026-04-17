from ai_podcast_bot.config import Settings


def test_default_tts_settings() -> None:
    settings = Settings(_env_file=None)

    assert settings.tts_provider == "voxcpm2"
    assert settings.voxcpm_model_id == "openbmb/VoxCPM2"
    assert settings.voxcpm_device == "cpu"
    assert settings.voxcpm_optimize is False
    assert settings.voxcpm_local_files_only is False
    assert settings.voxcpm_dtype == "float32"
    assert settings.voxcpm_reference_audio_path == ""
    assert str(settings.job_artifacts_dir) == "data\\jobs"
