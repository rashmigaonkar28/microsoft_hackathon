import asyncio
import logging
from typing import Optional

logger = logging.getLogger(__name__)

class TTSEngine:
    def __init__(self, config: dict):
        self.config = config
        self.engine = None
        self.engine_type = config.get('tts_engine', 'pyttsx3')
        
    async def initialize(self):
        """Initialize TTS engine"""
        logger.info(f"[INIT] Initializing TTS engine: {self.engine_type}")
        
        try:
            if self.engine_type == 'pyttsx3':
                import pyttsx3
                self.engine = pyttsx3.init()
                
                # Configure voice
                voices = self.engine.getProperty('voices')
                if voices:
                    self.engine.setProperty('voice', voices[0].id)
                
                self.engine.setProperty('rate', 150)  # Speed
                self.engine.setProperty('volume', 0.9)  # Volume
                
                logger.info("✅ PyTTSx3 TTS initialized")
                return True
            else:
                logger.warning(f"TTS engine {self.engine_type} not implemented, using mock")
                return True
                
        except Exception as e:
            logger.error(f"Failed to initialize TTS: {e}")
            return False
    
    async def speak(self, text: str):
        """Speak text using TTS"""
        if not text or not text.strip():
            return
        
        logger.info(f"[SPEAK] Speaking: {text[:50]}...")
        
        try:
            if self.engine:
                # Run TTS in thread to avoid blocking
                def _speak():
                    self.engine.say(text)
                    self.engine.runAndWait()
                
                await asyncio.get_event_loop().run_in_executor(None, _speak)
            else:
                # Mock TTS
                print(f"🤖: {text}")
                await asyncio.sleep(len(text) * 0.05)  # Simulate speaking time
                
        except Exception as e:
            logger.error(f"TTS error: {e}")
            print(f"🤖: {text}")
    
    async def shutdown(self):
        """Shutdown TTS engine"""
        if self.engine:
            self.engine.stop()
        logger.info("TTS engine shutdown")