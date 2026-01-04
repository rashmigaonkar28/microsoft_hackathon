import speech_recognition as sr
import logging

logging.basicConfig(level=logging.INFO)

def test_mic():
    print("Testing Microphone...")
    try:
        with sr.Microphone() as source:
            print(f"Microphone detected: {source}")
            return True
    except Exception as e:
        print(f"Mic test failed: {e}")
        return False

if __name__ == "__main__":
    test_mic()
