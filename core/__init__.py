"""
Omnidesk AI Core Module
"""
__version__ = "0.1.0"
__author__ = "Omnidesk Team"
__description__ = "Your Ambient Intelligence Layer"

from .omnidesk import OmnideskCore
from .voice_engine import AudioCapture
from .llm_engine import LocalLLM, PromptManager
from .context_manager import SystemState, MemoryStore
from .security import PermissionManager, AuditLogger
from .command_processor import IntentParser, ActionExecutor, WorkflowOrchestrator

__all__ = [
    "OmnideskCore",
    "AudioCapture",
    "LocalLLM", "PromptManager",
    "SystemState", "MemoryStore",
    "PermissionManager", "AuditLogger",
    "IntentParser", "ActionExecutor", "WorkflowOrchestrator"
]