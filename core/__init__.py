"""
Omnidesk AI Core Module
"""
__version__ = "0.1.0"
__author__ = "Omnidesk Team"
__description__ = "Your Ambient Intelligence Layer"

from .omnidesk import OmnideskCore
from .voice_engine import AudioCapture
from .whisper_wrapper import WhisperWrapper
from .wake_word import WakeWordDetector
from .tts_engine import TTSEngine
from .llm_engine.local_llm import LocalLLM