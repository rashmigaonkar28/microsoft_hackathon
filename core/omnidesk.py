"""
Main Omnidesk Core System
"""
import asyncio
import logging
import signal
import sys
from typing import Dict, Any, Optional, Callable
from dataclasses import dataclass, field
from datetime import datetime
import yaml

from .voice_engine.audio_capture import AudioCapture
from .whisper_wrapper import WhisperWrapper
from .wake_word import WakeWordDetector
from .tts_engine import TTSEngine
from .llm_engine.local_llm import LocalLLM
from .llm_engine.prompt_manager import PromptManager
from .context_manager.system_state import SystemState
from .context_manager.memory_store import MemoryStore
from .security.permissions import PermissionManager
from .security.audit_logger import AuditLogger
from .command_processor.intent_parser import IntentParser
from .command_processor.action_executor import ActionExecutor
from .command_processor.workflow_orchestrator import WorkflowOrchestrator

# Plugin system
from plugins.plugin_loader import PluginLoader

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/omnidesk.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

@dataclass
class SystemStatus:
    """System status tracking"""
    is_running: bool = False
    is_listening: bool = False
    is_processing: bool = False
    is_speaking: bool = False
    last_command: Optional[str] = None
    last_command_time: Optional[datetime] = None
    command_count: int = 0
    error_count: int = 0
    startup_time: datetime = field(default_factory=datetime.now)

class OmnideskCore:
    """Main Omnidesk AI Core"""
    
    def __init__(self, config_path: str = "config.yaml"):
        self.status = SystemStatus()
        self.config = self._load_config(config_path)
        
        # Initialize core components
        self.audio_capture = AudioCapture(self.config['voice'])
        self.whisper = WhisperWrapper(self.config['voice'])
        self.wake_word = WakeWordDetector(self.config['voice'])
        self.tts = TTSEngine(self.config['voice'])
        
        self.llm = LocalLLM(self.config['llm'])
        self.prompt_manager = PromptManager()
        
        self.system_state = SystemState()
        self.memory_store = MemoryStore(self.config['memory'])
        
        self.permissions = PermissionManager(self.config['security'])
        self.audit_logger = AuditLogger()
        
        self.intent_parser = IntentParser()
        self.action_executor = ActionExecutor(self.permissions)
        self.workflow_orchestrator = WorkflowOrchestrator()
        
        # Plugin loader
        self.plugin_loader = PluginLoader(
            plugins_dir="plugins",
            config=self.config.get('plugins', {})
        )
        
        # State
        self.context: Dict[str, Any] = {}
        self.command_history: list = []
        self.learned_behaviors: Dict[str, Any] = {}
        
        # Event callbacks
        self.on_command_received: Optional[Callable] = None
        self.on_action_executed: Optional[Callable] = None
        self.on_error: Optional[Callable] = None
        
    def _load_config(self, config_path: str) -> Dict[str, Any]:
        """Load configuration from YAML file"""
        try:
            with open(config_path, 'r') as f:
                config = yaml.safe_load(f)
                return config.get('omnidesk', {})
        except FileNotFoundError:
            logger.warning(f"Config file {config_path} not found, using defaults")
            return self._get_default_config()
        except yaml.YAMLError as e:
            logger.error(f"Error parsing config: {e}")
            return self._get_default_config()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration"""
        return {
            'voice': {
                'enabled': True,
                'wake_word': 'omnidesk',
                'language': 'en',
                'energy_threshold': 300,
            },
            'llm': {
                'enabled': True,
                'model_path': 'models/llama/phi-2.Q4_K_M.gguf',
                'context_size': 2048,
            },
            'system': {
                'log_level': 'INFO',
            },
            'security': {
                'require_confirmation': True,
                'default_permission_level': 2,
            },
            'memory': {
                'vector_store': True,
                'max_history': 1000,
            }
        }
    
    async def start(self):
        """Start the Omnidesk system"""
        logger.info("[STARTUP] Starting Omnidesk AI...")
        self.status.is_running = True
        
        try:
            # Initialize all components
            await self._initialize_components()
            
            # Set up signal handlers
            self._setup_signal_handlers()
            
            # Start main loop
            logger.info("[OK] Omnidesk AI is ready")
            print("\n" + "="*60)
            print("[*] OMNIDESK AI READY")
            print("Try saying: 'omnidesk what time is it?'")
            print("OR type your command below and press Enter:")
            print("="*60 + "\n")
            
            # Start console input in a separate task
            console_task = asyncio.create_task(self._console_input_loop())
            
            await self._main_loop()
            
            # Cancel console task on shutdown
            console_task.cancel()
            
        except Exception as e:
            logger.error(f"Failed to start: {e}")
            await self.shutdown()
    
    async def _console_input_loop(self):
        """Loop to handle manual text commands from console"""
        import aioconsole
        while self.status.is_running:
            try:
                command = await aioconsole.ainput("User > ")
                command = command.strip()
                if not command:
                    continue
                    
                if command.lower() in ['talk', 'listen', 'voice']:
                    await self._handle_voice_input()
                elif command.lower() in ['exit', 'quit']:
                    self.status.is_running = False
                else:
                    await self.process_text_command(command)
            except Exception as e:
                logger.debug(f"Console input error: {e}")
                await asyncio.sleep(1)

    async def _initialize_components(self):
        """Initialize all components"""
        components = [
            self.audio_capture.initialize(),
            self.whisper.initialize(),
            self.wake_word.initialize(),
            self.tts.initialize(),
            self.llm.initialize(),
            self.system_state.initialize(),
            self.memory_store.initialize(),
            self.permissions.initialize(),
        ]
        
        await asyncio.gather(*components, return_exceptions=True)
        
        # Load plugins after core components
        try:
            await self.plugin_loader.load_all_plugins()
            
            # Register plugin actions with action executor
            plugin_actions = self.plugin_loader.get_all_actions()
            self.action_executor.register_plugin_actions(plugin_actions)
            logger.info(f"Registered {len(plugin_actions)} plugin actions")
        except Exception as e:
            logger.warning(f"Plugin loading had issues: {e}")
        
        
        # Check for failures
        for i, result in enumerate(components):
            if isinstance(result, Exception):
                logger.warning(f"Component {i} had issues: {result}")
    
    async def _main_loop(self):
        """Main system loop"""
        try:
            while self.status.is_running:
                try:
                    # Update system context
                    await self._update_context()
                    
                    # Check for wake word
                    if await self._check_wake_word():
                        await self._handle_voice_input()
                    
                    # Check for emergency signals
                    await self._check_emergency()
                    
                    # Small sleep to prevent CPU spinning
                    await asyncio.sleep(0.05)
                    
                except Exception as e:
                    logger.error(f"Error in main loop: {e}")
                    self.status.error_count += 1
                    await asyncio.sleep(1)
                    
        except KeyboardInterrupt:
            logger.info("[INFO] Shutdown requested by user")
        except asyncio.CancelledError:
            pass
        except Exception as e:
            logger.error(f"💥 Fatal error in main loop: {e}")
        finally:
            await self.shutdown()
    
    async def _update_context(self):
        """Update system context"""
        if self.status.is_processing or self.status.is_speaking:
            return
            
        # Update system state periodically
        current_time = datetime.now()
        if not hasattr(self, '_last_context_update') or \
           (current_time - getattr(self, '_last_context_update', datetime.min)).seconds > 2:
            
            await self.system_state.update()
            self.context = self.system_state.get_context()
            self._last_context_update = current_time
    
    async def _check_wake_word(self) -> bool:
        """Check for wake word in audio stream"""
        if not self.config['voice'].get('enabled', True):
            return False
            
        if self.status.is_processing or self.status.is_speaking:
            return False
            
        # Check wake word detector
        return await self.wake_word.detect()
    
    async def _handle_voice_input(self):
        """Handle voice input after wake word"""
        logger.info("[LISTEN] Wake word detected, listening...")
        self.status.is_listening = True
        
        try:
            # Verbal confirmation
            await self._speak_response("I'm listening.")
            
            # Capture audio
            audio_data = await self.audio_capture.capture_until_silence()
            
            if audio_data is None or len(audio_data) == 0:
                logger.warning("No audio captured")
                return
            
            # Convert speech to text
            text = await self.audio_capture.speech_to_text(audio_data)
            
            if text and text.strip():
                logger.info(f"[RECOGNIZED] Recognized: {text}")
                await self.process_text_command(text)
            else:
                logger.info("No speech detected")
                
        except Exception as e:
            logger.error(f"Voice input error: {e}")
        finally:
            self.status.is_listening = False
    
    async def process_text_command(self, command_text: str):
        """Process a text command"""
        self.status.is_processing = True
        self.status.last_command = command_text
        self.status.last_command_time = datetime.now()
        self.status.command_count += 1
        
        # Log command
        self.audit_logger.log_command(command_text)
        
        try:
            # Store in history
            self.command_history.append({
                'text': command_text,
                'time': datetime.now().isoformat(),
                'context': self.context.copy()
            })
            
            # Call event callback
            if self.on_command_received:
                await self.on_command_received(command_text, self.context)
            
            # Parse intent
            intent = await self.intent_parser.parse(command_text, self.context)
            
            # Get LLM analysis
            analysis = await self.llm.analyze_command(command_text, {
                **self.context,
                'intent': intent
            })
            
            # Check permissions
            if not self.permissions.check(analysis.get('permission_level', 0), analysis.get('actions', [])):
                await self._speak_response("I need your permission to do that.")
                return
            
            # Execute actions
            if 'actions' in analysis and analysis['actions']:
                results = await self.action_executor.execute(analysis['actions'], self.context)
                analysis['execution_results'] = results
                
                # Call event callback
                if self.on_action_executed:
                    await self.on_action_executed(analysis['actions'], results)
            
            # Store in memory
            await self.memory_store.store_interaction(command_text, analysis, self.context)
            
            # Speak response
            if 'response' in analysis and analysis['response']:
                await self._speak_response(analysis['response'])
            
            # Log completion
            self.audit_logger.log_completion(analysis)
            
        except Exception as e:
            logger.error(f"Command processing failed: {e}")
            self.audit_logger.log_error(e)
            
            if self.on_error:
                await self.on_error(e, command_text)
            
            await self._speak_response("Sorry, I encountered an error processing your request.")
        finally:
            self.status.is_processing = False
    
    async def _speak_response(self, text: str):
        """Speak a response using TTS"""
        if not self.config['voice'].get('enabled', True):
            print(f"[AI]: {text}")
            return
            
        self.status.is_speaking = True
        try:
            await self.tts.speak(text)
        except Exception as e:
            logger.error(f"TTS error: {e}")
            print(f"[AI]: {text}")
        finally:
            self.status.is_speaking = False
    
    async def _check_emergency(self):
        """Check for emergency conditions"""
        # Check for system resource exhaustion
        import psutil
        if psutil.virtual_memory().percent > 95:
            logger.warning("⚠️ High memory usage detected")
        
        # Check for too many errors
        if self.status.error_count > 10:
            logger.error("🚨 Too many errors, considering emergency shutdown")
    
    def _setup_signal_handlers(self):
        """Setup signal handlers for graceful shutdown"""
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
        
        if sys.platform != 'win32':
            signal.signal(signal.SIGHUP, self._signal_handler)
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        signal_name = signal.Signals(signum).name if hasattr(signal, 'Signals') else str(signum)
        logger.info(f"[SIGNAL] Received signal {signal_name}, shutting down...")
        self.status.is_running = False
    
    async def shutdown(self):
        """Graceful shutdown"""
        logger.info("[SHUTDOWN] Shutting down Omnidesk AI...")
        self.status.is_running = False
        
        # Shutdown components
        components = [
            self.audio_capture.shutdown(),
            self.whisper.shutdown(),
            self.wake_word.shutdown(),
            self.tts.shutdown(),
            self.llm.shutdown(),
            self.system_state.shutdown(),
            self.memory_store.shutdown(),
            self.plugin_loader.shutdown_all(),
        ]
        
        await asyncio.gather(*components, return_exceptions=True)
        
        logger.info("[OK] Omnidesk AI shutdown complete")
        print("\n👋 Omnidesk AI stopped")
    
    async def emergency_lockdown(self):
        """Activate emergency lockdown mode"""
        logger.warning("🚨 EMERGENCY LOCKDOWN ACTIVATED")
        
        # Stop all activity
        self.status.is_running = False
        
        # Clear sensitive data from memory
        self.context.clear()
        self.command_history.clear()
        
        # Shutdown immediately
        await self.shutdown()