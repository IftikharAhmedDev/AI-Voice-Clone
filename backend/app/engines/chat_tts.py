"""
AI Voice Clone Studio — ChatTTS Engine Implementation

ChatTTS is a conversational zero-shot speech synthesis engine (2noise).
Offers ultra-natural prosody, natural laughter, pauses, and expressive dialogue.
"""

import time
from pathlib import Path
from datetime import datetime

from .base import TTSEngine, EngineInfo, GenerationResult
from ..config import settings
from ..utils.logger import setup_logger
from ..utils.exceptions import EngineLoadError, GenerationError

logger = setup_logger("voiceclone.engine.chat_tts")


class ChatTTSEngine(TTSEngine):
    """ChatTTS conversational voice cloning engine."""

    def __init__(self):
        self._chat = None
        self._loaded = False
        self._device = "cpu"

    def get_info(self) -> EngineInfo:
        return EngineInfo(
            name="chat_tts",
            display_name="ChatTTS (Conversational & Expressive)",
            version="1.0",
            description="Expressive conversational TTS with natural laughter, pauses, and prosody control.",
            supported_languages=["en", "zh"],
            requires_gpu=True,
            model_size_mb=4000,
            is_loaded=self._loaded,
        )

    async def load_model(self, device: str = "cpu") -> None:
        """Load ChatTTS model."""
        self._device = device
        try:
            import ChatTTS

            logger.info(f"Loading ChatTTS model on {device}...")
            self._chat = ChatTTS.Chat()
            self._chat.load(compile=False)  # compile=False for broader compatibility
            self._loaded = True
            logger.info("✅ ChatTTS model loaded successfully")

        except ImportError:
            logger.warning("ChatTTS package not installed.")
            self._loaded = False
            raise EngineLoadError(
                "chat_tts",
                "ChatTTS package not installed. Run: uv add ChatTTS"
            )
        except Exception as e:
            raise EngineLoadError("chat_tts", str(e))

    async def unload_model(self) -> None:
        """Unload model and free memory."""
        if self._chat is not None:
            del self._chat
            self._chat = None
            self._loaded = False
            logger.info("ChatTTS model unloaded")

    async def generate(
        self,
        text: str,
        reference_audio: Path,
        language: str = "en",
        output_path: Path | None = None,
        reference_text: str | None = None,
    ) -> GenerationResult:
        """Generate speech using ChatTTS."""
        if not self._loaded or self._chat is None:
            raise GenerationError("ChatTTS model not loaded. Call load_model() first.")

        start_time = time.time()
        logger.info(f"Generating with ChatTTS: '{text[:50]}...' [{language}]")

        if output_path is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = settings.generated_dir / f"chat_{timestamp}.wav"

        output_path.parent.mkdir(parents=True, exist_ok=True)

        try:
            import soundfile as sf

            # Generate speaker embedding or sample speaker prompt
            spk_emb = self._chat.sample_random_speaker()
            wavs = self._chat.infer([text], params_infer_code=ChatTTS.Chat.InferCodeParams(spk_emb=spk_emb))

            if not wavs or len(wavs) == 0:
                raise GenerationError("ChatTTS produced empty audio output.")

            audio_data = wavs[0]
            sr = 24000
            sf.write(str(output_path), audio_data.T if audio_data.ndim > 1 else audio_data, sr)

            gen_time = time.time() - start_time
            duration_sec = len(audio_data.squeeze()) / sr

            logger.info(f"✅ ChatTTS generated: {duration_sec:.1f}s audio in {gen_time:.2f}s")

            return GenerationResult(
                output_path=output_path,
                duration_sec=duration_sec,
                gen_time_sec=gen_time,
                sample_rate=sr,
                engine="chat_tts",
            )

        except Exception as e:
            raise GenerationError(f"ChatTTS generation failed: {e}")

    def get_supported_languages(self) -> list[str]:
        return ["en", "zh"]
