import logging
from typing import Dict, Any, List, Optional
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)

class Plugin(ABC):
    """Base class for all Omnidesk plugins"""
    
    def __init__(self, name: str, version: str = "1.0.0"):
        self.name = name
        self.version = version
        self.enabled = True
        self.config = {}
        self.action_handlers = {}
        
        logger.info(f"Initializing plugin: {name} v{version}")
    
    @abstractmethod
    async def initialize(self, config: Dict[str, Any]) -> bool:
        """Initialize the plugin"""
        self.config = config
        return True
    
    @abstractmethod
    async def shutdown(self):
        """Shutdown the plugin"""
        pass
    
    def get_actions(self) -> List[Dict[str, Any]]:
        """Get list of actions provided by this plugin"""
        actions = []
        for action_name, handler in self.action_handlers.items():
            actions.append({
                "name": action_name,
                "description": getattr(handler, "__doc__", ""),
                "plugin": self.name
            })
        return actions
    
    async def handle_action(self, action: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle an action"""
        if action in self.action_handlers:
            try:
                return await self.action_handlers[action](params)
            except Exception as e:
                logger.error(f"Plugin {self.name} action {action} failed: {e}")
                return {"success": False, "error": str(e)}
        else:
            return {"success": False, "error": f"Action {action} not found in plugin {self.name}"}
    
    def register_action(self, name: str, handler):
        """Register an action handler"""
        self.action_handlers[name] = handler
        logger.debug(f"Registered action {name} for plugin {self.name}")
    
    def get_status(self) -> Dict[str, Any]:
        """Get plugin status"""
        return {
            "name": self.name,
            "version": self.version,
            "enabled": self.enabled,
            "actions": list(self.action_handlers.keys()),
            "config": self.config
        }