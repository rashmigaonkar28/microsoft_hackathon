import asyncio
import logging
from core.tts_engine import TTSEngine

# Basic logging
logging.basicConfig(level=logging.INFO)

async def test_tts():
    print("=" * 60)
    print("TTS ENGINE TEST")
    print("=" * 60)
    
    config = {'tts_engine': 'pyttsx3'}
    tts = TTSEngine(config)
    
    print("Initializing TTS...")
    success = await tts.initialize()
    
    if success:
        print("✅ TTS Initialized")
        print("Speaking test phrase...")
        await tts.speak("Hello! I am Omnidesk voice assistant.")
        print("✅ Speech completed (if you heard it)")
    else:
        print("❌ TTS Initialization failed")
        
    await tts.shutdown()

if __name__ == "__main__":
    asyncio.run(test_tts())
