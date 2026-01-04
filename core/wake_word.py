import asyncio
import logging
import re
from typing import Optional
import speech_recognition as sr

logger = logging.getLogger(__name__)

class WakeWordDetector:
    def __init__(self, config: dict):
        self.config = config
        self.wake_word = config.get('wake_word', 'omnidesk').lower()
        self.is_detecting = False
        self.recognizer = sr.Recognizer()
        # Tune for wake word which is usually short
        self.recognizer.energy_threshold = 300
        self.recognizer.pause_threshold = 0.5
        self.recognizer.phrase_threshold = 0.3
        self.recognizer.non_speaking_duration = 0.4
        
    async def initialize(self):
        """Initialize wake word detection"""
        logger.info(f"[INIT] Initializing wake word detector for '{self.wake_word}'")
        
        try:
            # Check if we have microphone access
            with sr.Microphone() as source:
                logger.info("Microphone available for wake word")
                self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
        except Exception as e:
            logger.warning(f"Wake word microphone check failed: {e}")
            
        return True
    
    async def detect(self) -> bool:
        """Detect wake word in audio stream"""
        # Run the blocking listen in a thread
        try:
            detected = await asyncio.to_thread(self._listen_and_check)
            return detected
        except Exception as e:
            logger.error(f"Error in wake word detection: {e}")
            return False
            
    def _listen_and_check(self) -> bool:
        """Listen briefly and check for wake word"""
        try:
            with sr.Microphone() as source:
                # Short timeout to not block main loop too long
                # We listen for a phrase.
                # Note: This checks for the wake word by hitting the STT API.
                # For local performance, Porcupine is better, but this is the fallback.
                try:
                    audio = self.recognizer.listen(source, timeout=1.0, phrase_time_limit=3.0)
                except sr.WaitTimeoutError:
                    return False
                
                if not audio:
                    return False
                    
                # Use Google Speech Recognition for now (online, but free/easy)
                # Ideally use PocketSphinx for local wake word if installed
                try:
                    text = self.recognizer.recognize_google(audio)
                    text = text.lower()
                    logger.debug(f"[WAKE check] Heard: {text}")
                    
                    if self.wake_word in text:
                        logger.info(f"[WAKE] Wake word '{self.wake_word}' detected!")
                        return True
                        
                except sr.UnknownValueError:
                    pass # just noise
                except sr.RequestError as e:
                    logger.warning(f"STT API invalid: {e}")
                    
        except Exception as e:
            # logger.verbose(f"Wake word listen cycle failed: {e}")
            pass
            
        return False
    
    async def shutdown(self):
        """Shutdown wake word detector"""
        logger.info("Wake word detector shutdown")
