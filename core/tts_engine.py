import asyncio
import logging
import platform
import subprocess
from typing import Optional

logger = logging.getLogger(__name__)

class TTSEngine:
    def __init__(self, config: dict):
        self.config = config
        self.engine_type = config.get('tts_engine', 'pyttsx3')
        self.is_windows = platform.system() == 'Windows'
        
    async def initialize(self):
        """Initialize TTS engine"""
        logger.info(f"[INIT] Initializing TTS engine: {self.engine_type}")
        
        if self.is_windows:
            logger.info("Using Windows SAPI.SpVoice (PowerShell) for robustness")
            # Verify SAPI access
            try:
                subprocess.run(["powershell", "-NoProfile", "-Command", "New-Object -ComObject SAPI.SpVoice"], 
                             capture_output=True, check=True)
                return True
            except Exception as e:
                logger.warning(f"SAPI TTS check failed: {e}")
                return False
        else:
            logger.warning("Non-Windows platform detected, TTS might be limited")
            return True
            
    async def speak(self, text: str):
        """Speak text using TTS"""
        if not text or not text.strip():
            return
        
        logger.info(f"[SPEAK] Speaking: {text[:50]}...")
        
        try:
            if self.is_windows:
                # Use robust PowerShell method to avoid COM threading issues
                # Clean text for PowerShell (escape single quotes)
                clean_text = text.replace("'", "''")
                
                # SAPI.SpVoice is the most robust built-in legacy method for Windows
                ps_script = f"$v = New-Object -ComObject SAPI.SpVoice; $v.Volume = 100; $v.Speak('{clean_text}')"
                
                # Execute in executor to avoid blocking asyncio loop
                await asyncio.to_thread(self._run_powershell_tts, ps_script)
            else:
                # Mock for other platforms
                print(f"🤖 [AI SAYS]: {text}")
                await asyncio.sleep(len(text) * 0.05)
                
        except Exception as e:
            logger.error(f"TTS error: {e}")
            print(f"🤖 [AI SAYS]: {text}")
            
    def _run_powershell_tts(self, script: str):
        try:
            # Capture output to help debug why it's silent
            result = subprocess.run(
                ["powershell", "-NoProfile", "-Command", script], 
                capture_output=True, 
                text=True,
                timeout=20
            )
            if result.returncode != 0:
                logger.error(f"PowerShell TTS failed (code {result.returncode}): {result.stderr}")
            elif result.stderr:
                logger.warning(f"PowerShell TTS warning: {result.stderr}")
        except Exception as e:
            logger.error(f"PowerShell TTS execution fatal error: {e}")

    async def shutdown(self):
        """Shutdown TTS engine"""
        logger.info("TTS engine shutdown")
