import asyncio
import logging
from core.wake_word import WakeWordDetector

# Basic logging
logging.basicConfig(level=logging.INFO)

async def test_wake_word():
    print("=" * 60)
    print("WAKE WORD DETECTION TEST")
    print("=" * 60)
    print("Please ensure your microphone is working.")
    print("Say 'Omnidesk' clearly when you see 'Listening' logs.")
    print("-" * 60)
    
    config = {'wake_word': 'omnidesk'}
    detector = WakeWordDetector(config)
    
    await detector.initialize()
    
    print("\n[INFO] Starting detection loop (Press Ctrl+C to stop)...")
    
    try:
        count = 0
        while count < 3:
            print("\nListening for 'Omnidesk'...")
            detected = await detector.detect()
            if detected:
                print("✅ Wake word detected!")
                count += 1
            else:
                print(".", end="", flush=True)
                
            await asyncio.sleep(0.1)
            
    except KeyboardInterrupt:
        print("\nTest stopped by user.")
    except Exception as e:
        print(f"\n❌ Error: {e}")
    finally:
        await detector.shutdown()

if __name__ == "__main__":
    asyncio.run(test_wake_word())
