"""
AI Voice Clone Studio — Comprehensive Dependency & Engine Audit Script

This script validates ALL import dependencies for every registered TTS engine.
Run this after adding new engines or updating packages to catch missing modules
before runtime.

Usage:
    python tests/audit_dependencies.py
"""

import sys
import importlib
import traceback
from pathlib import Path

# Add backend directory to sys.path
backend_dir = Path(__file__).resolve().parent.parent
if str(backend_dir) not in sys.path:
    sys.path.insert(0, str(backend_dir))

# =============================================================================
# ENGINE DEPENDENCY MAP
#
# Each engine lists the top-level Python modules it requires at runtime.
# When adding a new engine, add its entry here with ALL required modules.
# =============================================================================
ENGINE_MODULE_CHECKS = {
    "f5_tts": [
        "f5_tts",       # Core F5-TTS package
        "vocos",        # Vocoder
        "transformers", # HuggingFace transformers
        "accelerate",   # HuggingFace accelerate
        "datasets",     # HuggingFace datasets
        "hf_transfer",  # Fast HF downloads
    ],
    "fish_speech": [
        "fish_speech",      # Core Fish Speech package
        "audiotools",       # descript-audiotools (DAC codec)
        "julius",           # Audio DSP (sub-dep of audiotools)
        "hydra",            # Config management
        "omegaconf",        # Config management
        "einops",           # Tensor operations
        "loralib",          # LoRA adapters
        "flatten_dict",     # Dict utilities (sub-dep of audiotools)
    ],
    "chat_tts": [
        "ChatTTS",                   # Core ChatTTS package
        "vector_quantize_pytorch",   # VQ-VAE
        "pybase16384",               # Encoding utility
        "numba",                     # JIT compilation
    ],
    "xtts_v2": [
        "TTS",       # Coqui TTS
        "trainer",   # Coqui Trainer
        "coqpit",    # Config dataclass
    ],
    "mock": [
        "pydub",      # Audio processing
        "soundfile",  # Audio I/O
        "numpy",      # Numerical operations
    ],
}


def audit_engine_imports():
    """Audit imports for all engine packages and report exact missing modules."""
    print("=" * 60)
    print("🔍 AUDITING ALL TTS ENGINE DEPENDENCIES")
    print("=" * 60)

    missing_by_engine = {}
    errors_by_engine = {}

    for engine_name, modules in ENGINE_MODULE_CHECKS.items():
        print(f"\n--- Checking Engine: {engine_name} ---")
        missing_by_engine[engine_name] = []
        errors_by_engine[engine_name] = []

        for mod_name in modules:
            try:
                importlib.import_module(mod_name)
                print(f"  ✅ {mod_name:30s} : INSTALLED")
            except ModuleNotFoundError as e:
                print(f"  ❌ {mod_name:30s} : MISSING ({e})")
                missing_by_engine[engine_name].append(mod_name)
            except Exception as e:
                print(f"  ⚠️  {mod_name:30s} : LOAD ERROR ({type(e).__name__}: {e})")
                errors_by_engine[engine_name].append((mod_name, str(e)))

    print("\n" + "=" * 60)
    print("📋 SUMMARY")
    print("=" * 60)

    all_missing = set()
    has_errors = False
    for engine, missing in missing_by_engine.items():
        errors = errors_by_engine.get(engine, [])
        if missing:
            print(f"❌ Engine '{engine}': MISSING {missing}")
            all_missing.update(missing)
            has_errors = True
        elif errors:
            print(f"⚠️  Engine '{engine}': LOAD ERRORS {[e[0] for e in errors]}")
            has_errors = True
        else:
            print(f"✅ Engine '{engine}': ALL DEPENDENCIES OK")

    return list(all_missing), has_errors


if __name__ == "__main__":
    missing, has_errors = audit_engine_imports()
    if missing:
        print(f"\n🔴 Total Missing Modules: {missing}")
        print("\nInstall with:")
        print(f"  uv pip install {' '.join(missing)}")
        sys.exit(1)
    elif has_errors:
        print("\n🟡 Some modules have load errors (but are installed)")
        sys.exit(0)
    else:
        print("\n🎉 ALL ENGINE DEPENDENCIES VERIFIED CLEANLY!")
        sys.exit(0)
