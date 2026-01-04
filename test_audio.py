#!/usr/bin/env python3
"""
Test script for Voice Assistant - Audio Capture Testing
"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from core.voice_engine.audio_capture import AudioCapture

async def test_audio_capture():
    """Test audio capture functionality"""
    print("=" * 60)
    print("VOICE ASSISTANT - AUDIO CAPTURE TEST")
    print("=" * 60)
    print()
    
    # Initialize audio capture with config
    config = {"sample_rate": 16000, "channels": 1, "energy_threshold": 300}
    audio_capture = AudioCapture(config)
    
    print("[OK] Audio capture initialized")
    print()
    
    # Initialize the audio system
    print("INITIALIZING AUDIO SYSTEM:")
    print("-" * 60)
    try:
        await audio_capture.initialize()
        print("[OK] Audio system initialized successfully")
        print()
    except Exception as e:
        print(f"[ERROR] Error initializing audio system: {e}")
        return
    
    # Test recording
    print("AUDIO RECORDING TEST:")
    print("-" * 60)
    print("Recording audio until silence is detected (max 10 seconds)...")
    print("Please speak into your microphone...")
    print()
    
    try:
        audio_data = await audio_capture.capture_until_silence(max_duration=10)
        if audio_data is not None:
            print("[OK] Successfully captured audio")
            print(f"[OK] Samples recorded: {len(audio_data)}")
            print(f"[OK] Duration: {len(audio_data)/audio_capture.sample_rate:.2f} seconds")
            print(f"[OK] Sample rate: {audio_capture.sample_rate} Hz")
            print(f"[OK] Channels: {audio_capture.channels}")
            print()
            
            # Test speech-to-text
            print("SPEECH-TO-TEXT TEST:")
            print("-" * 60)
            text = await audio_capture.speech_to_text(audio_data)
            if text:
                print(f"[OK] Transcription: {text}")
            else:
                print("[ERROR] Failed to transcribe audio")
        else:
            print("[ERROR] No audio captured (no voice activity detected)")
            
    except Exception as e:
        print(f"[ERROR] Error recording audio: {e}")
    finally:
        await audio_capture.shutdown()

if __name__ == "__main__":
    asyncio.run(test_audio_capture())
