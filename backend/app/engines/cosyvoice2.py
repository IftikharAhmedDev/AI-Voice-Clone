"""
AI Voice Clone Studio — CosyVoice 2 Engine Implementation

CosyVoice 2 (FunAudioLLM / Alibaba) is a SOTA 0.5B zero-shot voice cloning engine.
Supports high-precision multilingual cloning (EN, ZH, JP, KO, Cantonese) with fine-grained style control.
"""

import time
from pathlib import Path
from datetime import datetime

from .base import TTSEngine, EngineInfo, GenerationResult
from ..config import settings
from ..utils.logger import setup_logger
from ..utils.exceptions import EngineLoadError, GenerationError

logger = setup_logger("voiceclone.engine.cosyvoice2")


class CosyVoice2Engine(TTSEngine):
    """CosyVoice 2 zero-shot voice cloning engine."""

    def __init__(self):
        self._model = None
        self._loaded = False
        self._device = "cpu"

    def get_info(self) -> EngineInfo:
        return EngineInfo(
            name="cosyvoice2",
            display_name="CosyVoice 2 (SOTA Zero-Shot 0.5B)",
            version="2.0",
            description="Alibaba SOTA 0.5B voice cloning. Zero-shot cloning with 3s reference audio & emotion control.",
            supported_languages=["en", "zh", "ja", "ko", "yue"],
            requires_gpu=True,
            model_size_mb=5000,
            is_loaded=self._loaded,
        )

    async def load_model(self, device: str = "cpu") -> None:
        """Load CosyVoice 2 model."""
        self._device = device
        try:
            from cosyvoice.cli.cosyvoice import CosyVoice2

            logger.info(f"Loading CosyVoice 2 model on {device}...")
            checkpoint_dir = settings.models_dir / "CosyVoice2-0.5B"
            model_path = str(checkpoint_dir) if checkpoint_dir.exists() else "iCCP/CosyVoice2-0.5B"
            self._model = CosyVoice2(model_path)
            self._loaded = True
            logger.info("✅ CosyVoice 2 model loaded successfully")

        except ImportError:
            logger.warning("cosyvoice package not installed.")
            self._loaded = False
            raise EngineLoadError(
                "cosyvoice2",
                "cosyvoice package not installed. Run: uv add cosyvoice"
            )
        except Exception as e:
            raise EngineLoadError("cosyvoice2", str(e))

    async def unload_model(self) -> None:
        """Unload model and free GPU memory."""
        if self._model is not None:
            del self._model
            self._model = None
            self._loaded = False
            try:
                import torch
                if torch.cuda.is_available():
                    torch.cuda.empty_cache()
            except ImportError:
                pass
            logger.info("CosyVoice 2 model unloaded")

    async def generate(
        self,
        text: str,
        reference_audio: Path,
        language: str = "en",
        output_path: Path | None = None,
        reference_text: str | None = None,
    ) -> GenerationResult:
        """Generate speech using CosyVoice 2."""
        if not self._loaded or self._model is None:
            raise GenerationError("CosyVoice 2 model not loaded. Call load_model() first.")

        if not reference_audio.exists():
            raise GenerationError(f"Reference audio not found: {reference_audio}")

        start_time = time.time()
        logger.info(f"Generating with CosyVoice 2: '{text[:50]}...' [{language}]")

        if output_path is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = settings.generated_dir / f"cosy_{timestamp}.wav"

        output_path.parent.mkdir(parents=True, exist_ok=True)

        try:
            import torchaudio

            prompt_text = reference_text or ""
            output_gen = self._model.inference_zero_shot(text, prompt_text, str(reference_audio), stream=False)

            audio_tensor = None
            for model_output in output_gen:
                audio_tensor = model_output['tts_speech']
                break

            if audio_tensor is None:
                raise GenerationError("CosyVoice 2 generated no audio tensor.")

            sr = 24000
            torchaudio.save(str(output_path), audio_tensor, sr)

            gen_time = time.time() - start_time
            duration_sec = audio_tensor.shape[-1] / sr

            logger.info(f"✅ CosyVoice 2 generated: {duration_sec:.1f}s audio in {gen_time:.2f}s")

            return GenerationResult(
                output_path=output_path,
                duration_sec=duration_sec,
                gen_time_sec=gen_time,
                sample_rate=sr,
                engine="cosyvoice2",
            )

        except Exception as e:
            raise GenerationError(f"CosyVoice 2 generation failed: {e}")

    def get_supported_languages(self) -> list[str]:
        return ["en", "zh", "ja", "ko", "yue"]
