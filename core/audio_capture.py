import asyncio
import logging
import numpy as np
import sounddevice as sd
import soundfile as sf
from typing import Optional, Tuple
from scipy import signal

logger = logging.getLogger(__name__)

class AudioCapture:
    def __init__(self, config: dict):
        self.config = config
        self.sample_rate = 16000
        self.channels = 1
        self.is_recording = False
        self.stream = None
        self.audio_buffer = []
        
    async def initialize(self):
        """Initialize audio capture"""
        logger.info("🎤 Initializing audio capture...")
        
        # Find input device
        devices = sd.query_devices()
        input_device = None
        
        for i, device in enumerate(devices):
            if device['max_input_channels'] > 0:
                input_device = i
                logger.info(f"Using audio device: {device['name']}")
                break
        
        if input_device is None:
            logger.warning("No audio input device found, using default")
            input_device = sd.default.device[0]
        
        # Create stream
        self.stream = sd.InputStream(
            device=input_device,
            channels=self.channels,
            samplerate=self.sample_rate,
            callback=self._audio_callback,
            blocksize=1024
        )
        
        logger.info("✅ Audio capture initialized")
        return True
    
    def _audio_callback(self, indata, frames, time, status):
        """Audio stream callback"""
        if status:
            logger.debug(f"Audio status: {status}")
        
        audio_chunk = indata[:, 0] if indata.ndim > 1 else indata
        
        # Simple VAD
        if self._has_voice(audio_chunk):
            self.audio_buffer.append(audio_chunk.copy())
            
            # Keep last 5 seconds of audio
            max_samples = 5 * self.sample_rate
            current_samples = sum(len(chunk) for chunk in self.audio_buffer)
            
            while current_samples > max_samples and len(self.audio_buffer) > 1:
                removed = self.audio_buffer.pop(0)
                current_samples -= len(removed)
    
    def _has_voice(self, audio_chunk: np.ndarray) -> bool:
        """Simple voice activity detection"""
        energy = np.sum(audio_chunk ** 2) / len(audio_chunk)
        threshold = self.config.get('energy_threshold', 300) / 1000000
        return energy > threshold
    
    async def capture(self, timeout: float = 5.0) -> Optional[np.ndarray]:
        """Capture audio until silence or timeout"""
        if not self.stream:
            logger.error("Audio stream not initialized")
            return None
        
        logger.info("🎤 Recording audio...")
        self.audio_buffer = []
        self.is_recording = True
        
        try:
            self.stream.start()
            
            start_time = asyncio.get_event_loop().time()
            silence_start = None
            
            while self.is_recording:
                current_time = asyncio.get_event_loop().time()
                
                # Check timeout
                if current_time - start_time > timeout:
                    logger.info("Recording timeout")
                    break
                
                # Check for silence
                if len(self.audio_buffer) > 0:
                    last_chunk = self.audio_buffer[-1]
                    if not self._has_voice(last_chunk):
                        if silence_start is None:
                            silence_start = current_time
                        elif current_time - silence_start > 1.0:  # 1 second of silence
                            logger.info("Silence detected, stopping")
                            break
                    else:
                        silence_start = None
                
                await asyncio.sleep(0.05)
                
        except Exception as e:
            logger.error(f"Audio capture error: {e}")
            return None
        finally:
            self.stream.stop()
            self.is_recording = False
        
        # Combine audio chunks
        if self.audio_buffer:
            audio_data = np.concatenate(self.audio_buffer)
            duration = len(audio_data) / self.sample_rate
            logger.info(f"🎵 Captured {duration:.2f}s of audio")
            return audio_data
        
        return None
    
    async def shutdown(self):
        """Shutdown audio capture"""
        if self.stream:
            self.stream.stop()
            self.stream.close()
        logger.info("Audio capture shutdown")