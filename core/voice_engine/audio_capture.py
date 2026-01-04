"""
Audio capture and processing
"""
import asyncio
import logging
import numpy as np
from typing import Optional, Tuple
import sounddevice as sd
import soundfile as sf
from scipy import signal
import speech_recognition as sr # Added for speech_recognition

logger = logging.getLogger(__name__)

class AudioCapture:
    """Capture and process audio from microphone"""
    
    def __init__(self, config: dict):
        self.config = config
        self.sample_rate = 16000
        self.channels = 1
        self.is_recording = False
        self.audio_buffer = []
        self.stream = None
        self.transcription_counter = 0  # Track number of transcriptions

        # Initialize speech_recognition components
        self.recognizer = sr.Recognizer()
        self.microphone = sr.Microphone(sample_rate=self.sample_rate)
        
        # Configure recognizer
        self.recognizer.dynamic_energy_threshold = True  # Enable dynamic thresholding
        self.recognizer.energy_threshold = self.config.get('energy_threshold', 300)
        self.recognizer.pause_threshold = self.config.get('pause_threshold', 0.8)
        self.recognizer.phrase_threshold = 0.3
        self.recognizer.non_speaking_duration = 0.5
        
        # Adjust for ambient noise on startup
        try:
            with self.microphone as source:
                logger.info("Calibrating microphone for ambient noise... (1s)")
                self.recognizer.adjust_for_ambient_noise(source, duration=1.0)
                logger.info(f"Calibration complete. Energy threshold: {self.recognizer.energy_threshold}")
        except Exception as e:
            logger.warning(f"Failed to calibrate microphone: {e}")
        
    async def initialize(self):
        """Initialize audio system"""
        logger.info("Initializing audio capture...")
        
        # Check available devices
        devices = sd.query_devices()
        logger.info(f"Available audio devices: {len(devices)}")
        
        # Try to find a suitable input device
        input_device = None
        for i, device in enumerate(devices):
            if device['max_input_channels'] > 0:
                input_device = i
                logger.info(f"Using input device: {device['name']}")
                break
        
        if input_device is None:
            logger.error("No input device found!")
            raise RuntimeError("No audio input device available")
        
        # Create audio stream
        self.stream = sd.InputStream(
            device=input_device,
            channels=self.channels,
            samplerate=self.sample_rate,
            callback=self._audio_callback,
            blocksize=1024
        )
        
        logger.info("[OK] Audio capture initialized")
    
    def _audio_callback(self, indata, frames, time, status):
        """Callback for audio stream"""
        if status:
            logger.warning(f"Audio stream status: {status}")
        
        # Convert to numpy array
        audio_chunk = indata[:, 0] if indata.ndim > 1 else indata
        
        # Simple VAD (Voice Activity Detection)
        if self._has_voice_activity(audio_chunk):
            self.audio_buffer.append(audio_chunk.copy())
            
            # Limit buffer size
            if len(self.audio_buffer) > 100:  # ~6.4 seconds at 1024 samples
                self.audio_buffer.pop(0)
    
    def _has_voice_activity(self, audio_chunk: np.ndarray) -> bool:
        """Check if audio chunk contains voice activity"""
        energy = np.sum(audio_chunk ** 2) / len(audio_chunk)
        # Lower threshold value = more sensitive to voice
        threshold = self.config.get('energy_threshold', 50) / 100000000
        return energy > threshold
    
    async def capture_until_silence(self, max_duration: float = 10.0) -> Optional[np.ndarray]:
        """Capture audio until silence is detected"""
        logger.info("[LISTEN] Starting audio capture...")
        
        self.audio_buffer = []
        self.is_recording = True
        
        try:
            self.stream.start()
            
            # Wait for voice activity
            start_time = asyncio.get_event_loop().time()
            silence_start = None
            
            while self.is_recording:
                current_time = asyncio.get_event_loop().time()
                
                # Check max duration
                if current_time - start_time > max_duration:
                    logger.info("Max recording duration reached")
                    break
                
                # Check for silence
                if len(self.audio_buffer) > 0:
                    last_chunk = self.audio_buffer[-1]
                    if not self._has_voice_activity(last_chunk):
                        if silence_start is None:
                            silence_start = current_time
                        elif current_time - silence_start > 1.0:  # 1 second of silence
                            logger.info("Silence detected, stopping recording")
                            break
                    else:
                        silence_start = None
                
                await asyncio.sleep(0.1)
            
        finally:
            self.stream.stop()
            self.is_recording = False
        
        # Concatenate audio buffer
        if self.audio_buffer:
            audio_data = np.concatenate(self.audio_buffer)
            logger.info(f"Captured {len(audio_data)/self.sample_rate:.2f} seconds of audio")
            return audio_data
        
        return None
    
    async def speech_to_text(self, audio_data: np.ndarray) -> Optional[str]:
        """Convert speech to text using actual Whisper STT"""
        if audio_data is None or len(audio_data) == 0:
            return None
        
        try:
            logger.info("Transcribing audio with Whisper...")
            
            # Try to use actual Whisper transcription
            import whisper
            
            # Save audio to temporary file
            import tempfile
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                sf.write(tmp.name, audio_data, self.sample_rate)
                temp_audio_path = tmp.name
            
            try:
                # Load Whisper model and transcribe
                model = whisper.load_model("base")
                result = model.transcribe(temp_audio_path)
                transcription = result["text"].strip()
                
                if transcription:
                    logger.info(f"[STT] Transcribed: {transcription}")
                    return transcription
                else:
                    logger.warning("[STT] No speech detected in audio")
                    return None
                    
            finally:
                # Clean up temp file
                import os
                try:
                    os.unlink(temp_audio_path)
                except:
                    pass
            
        except ImportError:
            logger.warning("[STT] Whisper not available, using fallback SpeechRecognition...")
            return await self._fallback_speech_to_text(audio_data)
        except Exception as e:
            logger.error(f"Whisper transcription failed: {e}")
            return await self._fallback_speech_to_text(audio_data)
    
    async def _fallback_speech_to_text(self, audio_data: np.ndarray) -> Optional[str]:
        """Fallback to Google Speech Recognition API"""
        try:
            import speech_recognition as sr
            
            # Convert numpy array to bytes
            audio_bytes = (audio_data * 32767).astype(np.int16).tobytes()
            
            recognizer = sr.Recognizer()
            audio = sr.AudioData(audio_bytes, self.sample_rate, 2)
            
            logger.info("[STT] Using Google Speech Recognition API...")
            text = recognizer.recognize_google(audio)
            logger.info(f"[STT] Transcribed: {text}")
            return text
            
        except sr.UnknownValueError:
            logger.warning("[STT] Could not understand audio")
            return None
        except sr.RequestError as e:
            logger.error(f"[STT] Google API error: {e}")
            return None
        except Exception as e:
            logger.error(f"[STT] Fallback transcription failed: {e}")
            return None
    
    async def check_wake_word(self) -> bool:
        """Check for wake word in audio buffer"""
        # For now, mock wake word detection
        # In STEP 8, we'll implement proper wake word
        return False  # Will be controlled manually for testing
    
    async def shutdown(self):
        """Shutdown audio system"""
        if self.stream:
            self.stream.stop()
            self.stream.close()
        logger.info("Audio capture shutdown")