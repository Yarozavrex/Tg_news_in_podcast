from pathlib import Path

from ai_podcast_bot.config import get_settings
from ai_podcast_bot.tts import VoxCPM2Service


def main() -> None:
    service = VoxCPM2Service(get_settings())
    output_path = Path("outputs") / "voxcpm_smoke_test.wav"
    service.synthesize_to_file(
        "Привет. Это тестовая генерация аудио через VoxCPM2.",
        output_path,
    )
    print(f"Saved {output_path}")


if __name__ == "__main__":
    main()
