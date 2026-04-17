import argparse
import time
from pathlib import Path

from ai_podcast_bot.config import get_settings
from ai_podcast_bot.tts import VoxCPM2Service


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate a WAV file from a TXT file via VoxCPM2.")
    parser.add_argument("input", type=Path, help="Path to a UTF-8 .txt file.")
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Output .wav path. Defaults to outputs/<input-stem>.wav.",
    )
    parser.add_argument("--cfg", type=float, default=2.0, help="Guidance scale. Default: 2.0.")
    parser.add_argument("--steps", type=int, default=10, help="Inference timesteps. Default: 10.")
    parser.add_argument(
        "--max-len",
        type=int,
        default=4096,
        help="Maximum generation length. Default: 4096.",
    )
    parser.add_argument(
        "--normalize",
        action="store_true",
        help="Enable VoxCPM text normalization.",
    )
    parser.add_argument(
        "--local-files-only",
        action="store_true",
        help="Use only already downloaded Hugging Face model files.",
    )
    parser.add_argument(
        "--dtype",
        choices=("bfloat16", "float32"),
        default=None,
        help="Model dtype. Try float32 if CPU bfloat16 sounds noisy.",
    )
    parser.add_argument(
        "--reference-audio",
        type=Path,
        default=None,
        help="Reference voice audio path. Overrides VOXCPM_REFERENCE_AUDIO_PATH for this run.",
    )
    parser.add_argument(
        "--limit-chars",
        type=int,
        default=0,
        help="Limit input text length for quick CPU tests. 0 means no limit.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    text = args.input.read_text(encoding="utf-8").strip()
    if args.limit_chars > 0:
        text = text[: args.limit_chars].strip()
    if not text:
        raise ValueError("Input text is empty.")

    output_path = args.output or Path("outputs") / f"{args.input.stem}.wav"

    settings = get_settings()
    settings.voxcpm_local_files_only = args.local_files_only
    if args.dtype is not None:
        settings.voxcpm_dtype = args.dtype
    if args.reference_audio is not None:
        settings.voxcpm_reference_audio_path = str(args.reference_audio)
    service = VoxCPM2Service(settings)

    print("VoxCPM2 CPU test")
    print(f"input={args.input}")
    print(f"output={output_path}")
    print(f"chars={len(text)}")
    print(f"cfg={args.cfg}")
    print(f"steps={args.steps}")
    print(f"max_len={args.max_len}")
    print(f"normalize={args.normalize}")
    print(f"local_files_only={args.local_files_only}")
    print(f"dtype={settings.voxcpm_dtype}")
    print(f"reference_audio={settings.voxcpm_reference_audio_path or '<none>'}")

    started = time.perf_counter()
    print("Loading model...")
    service._load_model()
    loaded_at = time.perf_counter()
    print(f"Model load seconds: {loaded_at - started:.2f}")

    print("Generating audio...")
    service.synthesize_to_file(
        text,
        output_path,
        cfg_value=args.cfg,
        inference_timesteps=args.steps,
        max_len=args.max_len,
        normalize=args.normalize,
        reference_audio_path=args.reference_audio,
    )
    finished_at = time.perf_counter()
    print(f"Generation seconds: {finished_at - loaded_at:.2f}")
    print(f"Total seconds: {finished_at - started:.2f}")
    print(f"Saved: {output_path}")


if __name__ == "__main__":
    main()
