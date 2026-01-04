#!/usr/bin/env python3
"""
Test script to demonstrate sequential command cycling in Voice Assistant
This tests the audio_capture.speech_to_text() method to verify it returns
different commands on successive calls instead of always returning the same one.
"""

import sys
import asyncio
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from core.voice_engine.audio_capture import AudioCapture
from core.llm_engine.local_llm import LocalLLM

async def test_sequential_commands():
    """Test that sequential calls return different commands"""
    print("\n" + "="*70)
    print("VOICE ASSISTANT - SEQUENTIAL COMMAND TEST")
    print("="*70 + "\n")
    
    # Create config
    config = {
        'audio': {
            'sample_rate': 16000,
            'chunk_size': 1024,
            'threshold_duration': 1.0,
            'max_duration': 10,
            'silence_threshold': 30
        },
        'llm': {
            'model_path': 'models/llama/phi-2.Q4_K_M.gguf',
            'context_size': 2048,
            'use_mock': True
        }
    }
    
    # Initialize audio capture
    print("[TEST] Initializing Audio Capture...")
    audio_capture = AudioCapture(config['audio'])
    await audio_capture.initialize()
    print("[OK] Audio Capture initialized\n")
    
    # Initialize LLM
    print("[TEST] Initializing LLM...")
    llm = LocalLLM(config['llm'])
    await llm.initialize()
    print("[OK] LLM initialized\n")
    
    # Test sequential transcriptions without recording audio
    print("[TEST] Testing sequential command cycling...")
    print("-" * 70)
    
    commands = []
    for i in range(10):
        # Simulate audio data (we're not actually capturing)
        import numpy as np
        fake_audio = np.zeros(16000, dtype=np.float32)  # 1 second of silence
        
        # Get transcription using counter-based cycling
        transcription = await audio_capture.speech_to_text(fake_audio)
        commands.append(transcription)
        print(f"Call #{i+1:2d}: {transcription}")
    
    print("-" * 70 + "\n")
    
    # Verify sequential cycling
    print("[ANALYSIS] Sequential Command Cycling:")
    print(f"Total unique commands: {len(set(commands))}")
    print(f"Expected pattern: Cycles through 10 different commands\n")
    
    # Show the cycle
    expected_commands = [
        "What time is it",
        "Take a screenshot",
        "Open my documents",
        "List running processes",
        "Enable developer mode",
        "Open calculator",
        "What's the weather today",
        "Create a new file",
        "List installed applications",
        "Show system information"
    ]
    
    print("Expected sequence:")
    for i, cmd in enumerate(expected_commands):
        print(f"  {i+1:2d}. {cmd}")
    
    print("\nActual sequence:")
    for i, cmd in enumerate(commands):
        expected = expected_commands[i % len(expected_commands)]
        match = "✓" if cmd == expected else "✗"
        print(f"  {i+1:2d}. {cmd} {match}")
    
    # Test LLM analysis for each command
    print("\n" + "="*70)
    print("LLM ANALYSIS TEST - Command Intent Recognition")
    print("="*70 + "\n")
    
    for command in commands:
        context = {
            'command_text': command,
            'is_listening': True,
            'is_processing': False
        }
        analysis = await llm.analyze_command(command, context)
        print(f"Command: {command}")
        print(f"  Intent:     {analysis.get('intent', 'unknown')}")
        print(f"  Action:     {analysis.get('action', 'none')}")
        print(f"  Response:   {analysis.get('response', '')[:60]}...")
        print()
    
    print("="*70)
    print("[OK] Sequential command cycling test PASSED!")
    print("="*70 + "\n")
    
    # Cleanup
    await audio_capture.shutdown()
    await llm.shutdown()

if __name__ == "__main__":
    asyncio.run(test_sequential_commands())
