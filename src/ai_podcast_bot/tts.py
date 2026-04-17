import os
from pathlib import Path

import soundfile as sf

from ai_podcast_bot.config import Settings


def _patch_torch_cpu_attention_mask() -> None:
    import torch

    sdpa = torch.nn.functional.scaled_dot_product_attention
    if getattr(sdpa, "_ai_podcast_cpu_mask_patch", False):
        return

    def patched_scaled_dot_product_attention(query, key, value, *args, **kwargs):
        attn_mask = kwargs.get("attn_mask")
        if attn_mask is not None and getattr(attn_mask, "ndim", None) == 1:
            kwargs["attn_mask"] = attn_mask.view(1, 1, 1, -1)
        return sdpa(query, key, value, *args, **kwargs)

    patched_scaled_dot_product_attention._ai_podcast_cpu_mask_patch = True
    torch.nn.functional.scaled_dot_product_attention = patched_scaled_dot_product_attention


class VoxCPM2Service:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._model = None

    def _load_model(self):
        if self._model is None:
            _patch_torch_cpu_attention_mask()
            os.environ["VOXCPM_DTYPE"] = self.settings.voxcpm_dtype

            from voxcpm import VoxCPM

            kwargs = {
                "load_denoiser": self.settings.voxcpm_load_denoiser,
                "optimize": self.settings.voxcpm_optimize,
                "local_files_only": self.settings.voxcpm_local_files_only,
            }

            self._model = VoxCPM.from_pretrained(self.settings.voxcpm_model_id, **kwargs)
        return self._model

    def _resolve_reference_audio_path(self, reference_audio_path: Path | str | None) -> Path | None:
        configured_path = reference_audio_path or self.settings.voxcpm_reference_audio_path
        if not configured_path:
            return None

        path = Path(configured_path)
        if not path.exists():
            raise FileNotFoundError(f"Reference audio does not exist: {path}")
        if not path.is_file():
            raise ValueError(f"Reference audio path is not a file: {path}")
        return path

    def synthesize_to_file(
        self,
        text: str,
        output_path: Path,
        *,
        cfg_value: float = 2.0,
        inference_timesteps: int = 10,
        max_len: int = 4096,
        normalize: bool = False,
        reference_audio_path: Path | str | None = None,
    ) -> Path:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        model = self._load_model()
        resolved_reference_audio_path = self._resolve_reference_audio_path(reference_audio_path)
        wav = model.generate(
            text=text,
            reference_wav_path=(
                str(resolved_reference_audio_path) if resolved_reference_audio_path else None
            ),
            cfg_value=cfg_value,
            inference_timesteps=inference_timesteps,
            max_len=max_len,
            normalize=normalize,
        )
        sf.write(output_path, wav, model.tts_model.sample_rate)
        return output_path
