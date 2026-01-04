import asyncio
import logging
from core.tts_engine import TTSEngine

# Configure logging to console
logging.basicConfig(level=logging.INFO)

async def test():
    config = {'tts_engine': 'pyttsx3'} # This triggers the Windows/PowerShell path in our engine
    tts = TTSEngine(config)
    
    print("Initializing TTS...")
    await tts.initialize()
    
    print("Attempting to speak: 'Hello, this is a test of the updated TTS engine.'")
    await tts.speak("Hello, this is a test of the updated TTS engine.")
    
    print("Test complete. Check logs/omnidesk.log for any PowerShell errors.")

if __name__ == "__main__":
    asyncio.run(test())
