"""
AI Voice Clone Studio — MeloTTS Engine Implementation

MeloTTS is a fast, lightweight real-time TTS engine (MyShell AI).
Ultra-fast CPU fallback and high-efficiency voice synthesis.
"""

import time
from pathlib import Path
from datetime import datetime

from .base import TTSEngine, EngineInfo, GenerationResult
from ..config import settings
from ..utils.logger import setup_logger
from ..utils.exceptions import EngineLoadError, GenerationError

logger = setup_logger("voiceclone.engine.melotts")


class MeloTTSEngine(TTSEngine):
    """MeloTTS ultra-fast speech synthesis engine."""

    def __init__(self):
        self._model = None
        self._loaded = False
        self._device = "cpu"
        self._speaker_ids = None

    def get_info(self) -> EngineInfo:
        return EngineInfo(
            name="melotts",
            display_name="MeloTTS (Fast CPU/GPU)",
            version="1.0",
            description="Lightweight real-time TTS engine. Ultra-fast CPU generation for EN, ES, FR, ZH, JA, KO.",
            supported_languages=["en", "es", "fr", "zh", "ja", "ko"],
            requires_gpu=False,
            model_size_mb=1200,
            is_loaded=self._loaded,
        )

    async def load_model(self, device: str = "cpu") -> None:
        """Load MeloTTS model."""
        self._device = device
        try:
            from melo.api import TTS

            logger.info(f"Loading MeloTTS model on {device}...")
            # Default to English model instance
            self._model = TTS(language="EN", device=device)
            self._speaker_ids = self._model.hps.data.spk2id
            self._loaded = True
            logger.info("✅ MeloTTS model loaded successfully")

        except ImportError:
            # Graceful fallback indicator if melo package is not installed yet
            logger.warning("melo-tts package not installed. Engine available upon dependency installation.")
            self._loaded = False
            raise EngineLoadError(
                "melotts",
                "melo-tts package not installed. Run: uv add melotts"
            )
        except Exception as e:
            raise EngineLoadError("melotts", str(e))

    async def unload_model(self) -> None:
        """Unload model and free memory."""
        if self._model is not None:
            del self._model
            self._model = None
            self._loaded = False
            logger.info("MeloTTS model unloaded")

    async def generate(
        self,
        text: str,
        reference_audio: Path,
        language: str = "en",
        output_path: Path | None = None,
        reference_text: str | None = None,
    ) -> GenerationResult:
        """Generate speech using MeloTTS."""
        if not self._loaded or self._model is None:
            raise GenerationError("MeloTTS model not loaded. Call load_model() first.")

        start_time = time.time()
        logger.info(f"Generating with MeloTTS: '{text[:50]}...' [{language}]")

        if output_path is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = settings.generated_dir / f"melo_{timestamp}.wav"

        output_path.parent.mkdir(parents=True, exist_ok=True)

        try:
            # Map language code
            lang_map = {"en": "EN", "es": "ES", "fr": "FR", "zh": "ZH", "ja": "JP", "ko": "KR"}
            melo_lang = lang_map.get(language.lower(), "EN")

            speaker_id = list(self._speaker_ids.values())[0] if self._speaker_ids else 0
            self._model.tts_to_file(text, speaker_id, str(output_path), speed=1.0)

            gen_time = time.time() - start_time

            import wave
            with wave.open(str(output_path), "r") as wf:
                duration_sec = wf.getnframes() / wf.getframerate()
                sr = wf.getframerate()

            logger.info(f"✅ MeloTTS generated: {duration_sec:.1f}s audio in {gen_time:.2f}s")

            return GenerationResult(
                output_path=output_path,
                duration_sec=duration_sec,
                gen_time_sec=gen_time,
                sample_rate=sr,
                engine="melotts",
            )

        except Exception as e:
            raise GenerationError(f"MeloTTS generation failed: {e}")

    def get_supported_languages(self) -> list[str]:
        return ["en", "es", "fr", "zh", "ja", "ko"]
