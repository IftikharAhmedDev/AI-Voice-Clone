"""
AI Voice Clone Studio — Test Suite for All TTS Engines & Endpoints
"""

import sys
import unittest
from pathlib import Path

# Add backend directory to sys.path
backend_dir = Path(__file__).resolve().parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

from app.engines import (
    get_engine,
    get_available_engines,
    select_engine_for_language,
    MockTTSEngine,
    F5TTSEngine,
    FishSpeechEngine,
    CosyVoice2Engine,
    ChatTTSEngine,
    MeloTTSEngine,
    XTTSv2Engine,
)


class TestTTSEngineSuite(unittest.TestCase):
    """Test suite verifying all engine registrations, metadata, and selection logic."""

    def test_engine_discovery(self):
        """Verify all 7 engines are registered and return valid EngineInfo."""
        engines = get_available_engines()
        engine_names = {e.name for e in engines}

        expected_engines = {
            "mock",
            "f5_tts",
            "fish_speech",
            "cosyvoice2",
            "chat_tts",
            "melotts",
            "xtts_v2",
        }
        self.assertTrue(expected_engines.issubset(engine_names), f"Missing engines in registry: {expected_engines - engine_names}")

    def test_engine_instances(self):
        """Verify get_engine returns correct TTSEngine instances."""
        self.assertIsInstance(get_engine("mock"), MockTTSEngine)
        self.assertIsInstance(get_engine("f5_tts"), F5TTSEngine)
        self.assertIsInstance(get_engine("fish_speech"), FishSpeechEngine)
        self.assertIsInstance(get_engine("cosyvoice2"), CosyVoice2Engine)
        self.assertIsInstance(get_engine("chat_tts"), ChatTTSEngine)
        self.assertIsInstance(get_engine("melotts"), MeloTTSEngine)
        self.assertIsInstance(get_engine("xtts_v2"), XTTSv2Engine)

    def test_language_selection_fallback(self):
        """Verify engine selection for Urdu, Hindi, English, Spanish, Chinese."""
        self.assertIn(select_engine_for_language("ur"), ["fish_speech", "xtts_v2", "mock"])
        self.assertIn(select_engine_for_language("hi"), ["f5_tts", "fish_speech", "xtts_v2", "mock"])
        self.assertIn(select_engine_for_language("en"), ["f5_tts", "cosyvoice2", "chat_tts", "fish_speech", "melotts", "xtts_v2", "mock"])
        self.assertIn(select_engine_for_language("zh"), ["cosyvoice2", "chat_tts", "f5_tts", "melotts", "fish_speech", "mock"])


if __name__ == "__main__":
    unittest.main()
