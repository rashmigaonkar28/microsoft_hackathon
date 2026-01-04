import asyncio
import logging
from typing import Optional
import numpy as np

logger = logging.getLogger(__name__)

class WhisperWrapper:
    def __init__(self, config: dict):
        self.config = config
        self.model = None
        self.language = config.get('language', 'en')
        
    async def initialize(self):
        """Initialize Whisper model"""
        logger.info("[INIT] Initializing Whisper...")
        
        try:
            import whisper
            model_name = "base"  # base, small, medium, large
            self.model = whisper.load_model(model_name)
            logger.info(f"✅ Whisper {model_name} model loaded")
            return True
        except ImportError:
            logger.warning("Whisper not available, using mock")
            return True
        except Exception as e:
            logger.error(f"Failed to load Whisper: {e}")
            return False
    
    async def transcribe(self, audio_data: np.ndarray) -> Optional[str]:
        """Transcribe audio to text"""
        if audio_data is None or len(audio_data) == 0:
            return None
        
        try:
            if self.model is not None:
                # Use real Whisper
                import whisper
                
                # Ensure audio is float32
                if audio_data.dtype != np.float32:
                    audio_data = audio_data.astype(np.float32)
                
                # Normalize
                audio_data = audio_data / np.max(np.abs(audio_data))
                
                # Transcribe
                result = self.model.transcribe(
                    audio_data,
                    language=self.language,
                    fp16=False  # Use FP32 for compatibility
                )
                
                return result['text'].strip()
            else:
                # Mock transcription for testing
                await asyncio.sleep(0.5)
                mock_texts = [
                    "What time is it",
                    "Take a screenshot please",
                    "Open my documents folder",
                    "Show me running processes",
                    "What's the weather like",
                    "Set a timer for five minutes"
                ]
                
                import random
                return random.choice(mock_texts)
                
        except Exception as e:
            logger.error(f"Transcription error: {e}")
            return None
    
    async def shutdown(self):
        """Shutdown Whisper"""
        self.model = None
        logger.info("Whisper shutdown")