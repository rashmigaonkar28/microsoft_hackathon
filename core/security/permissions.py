import logging
from enum import IntEnum
from typing import Dict, Any, List, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

class PermissionLevel(IntEnum):
    """Permission levels for system access"""
    PUBLIC = 0      # No access, info only
    BASIC = 1       # Read-only operations
    USER = 2        # User file operations
    SYSTEM = 3      # System configuration
    DANGEROUS = 4   # Developer/Admin operations
    ROOT = 5        # Full system control

class PermissionManager:
    """Manage system permissions and access control"""
    
    def __init__(self, config: dict):
        self.config = config
        self.current_level = PermissionLevel(config.get('default_permission_level', 2))
        self.require_confirmation = config.get('require_confirmation', True)
        self.confirmation_cache = {}  # Cache confirmed actions
        
        # Define permission requirements for actions
        self.action_permissions = {
            # Information queries
            "get_time": PermissionLevel.PUBLIC,
            "get_weather": PermissionLevel.PUBLIC,
            "get_system_info": PermissionLevel.BASIC,
            "list_processes": PermissionLevel.BASIC,
            
            # File operations
            "read_file": PermissionLevel.BASIC,
            "write_file": PermissionLevel.USER,
            "delete_file": PermissionLevel.SYSTEM,
            "search_files": PermissionLevel.BASIC,
            "open_file": PermissionLevel.USER,
            
            # Application control
            "open_application": PermissionLevel.USER,
            "close_application": PermissionLevel.USER,
            "focus_window": PermissionLevel.USER,
            
            # System operations
            "take_screenshot": PermissionLevel.USER,
            "capture_region": PermissionLevel.USER,
            "clipboard_read": PermissionLevel.USER,
            "clipboard_write": PermissionLevel.USER,
            
            # Process control
            "kill_process": PermissionLevel.SYSTEM,
            "start_process": PermissionLevel.USER,
            
            # Network operations
            "network_info": PermissionLevel.BASIC,
            "download_file": PermissionLevel.USER,
            
            # Dangerous operations
            "execute_command": PermissionLevel.DANGEROUS,
            "run_script": PermissionLevel.DANGEROUS,
            "install_package": PermissionLevel.DANGEROUS,
            
            # Developer operations
            "enable_developer": PermissionLevel.ROOT,
            "access_registry": PermissionLevel.ROOT,
            "modify_system": PermissionLevel.ROOT,
            "debug_process": PermissionLevel.ROOT,
        }
        
        # High-risk actions that always require confirmation
        self.high_risk_actions = [
            "delete_file", "kill_process", "execute_command", 
            "run_script", "install_package", "enable_developer",
            "access_registry", "modify_system", "format_disk"
        ]
        
        logger.info(f"Permission manager initialized at level {self.current_level.name}")
    
    async def initialize(self):
        """Initialize permission manager"""
        return True
    
    def check(self, required_level: int, actions: List[Dict[str, Any]] = None) -> bool:
        """Check if current permission level allows an action"""
        if actions:
            # Check each action
            for action in actions:
                action_type = action.get('type', '')
                required = self.action_permissions.get(action_type, PermissionLevel.USER)
                
                if self.current_level < required:
                    logger.warning(f"Permission denied for {action_type}: need {required.name}, have {self.current_level.name}")
                    return False
                
                # Check if high-risk action needs confirmation
                if action_type in self.high_risk_actions and self.require_confirmation:
                    if not self._is_confirmed(action_type, action.get('params', {})):
                        logger.warning(f"Confirmation required for {action_type}")
                        return False
            
            return True
        
        # Simple level check
        return self.current_level >= required_level
    
    def _is_confirmed(self, action_type: str, params: Dict[str, Any]) -> bool:
        """Check if action is confirmed (or cached)"""
        # Create cache key
        import hashlib
        params_hash = hashlib.md5(str(params).encode()).hexdigest()[:8]
        cache_key = f"{action_type}_{params_hash}"
        
        # Check cache
        if cache_key in self.confirmation_cache:
            if self.confirmation_cache[cache_key] > datetime.now().timestamp() - 300:  # 5 minutes
                return True
        
        # In production, this would show a UI confirmation dialog
        # For now, auto-confirm for testing
        logger.info(f"Auto-confirming {action_type} (would show dialog in production)")
        
        # Cache confirmation
        self.confirmation_cache[cache_key] = datetime.now().timestamp()
        return True
    
    def elevate(self, new_level: PermissionLevel, reason: str = "") -> bool:
        """Elevate permission level"""
        if new_level <= self.current_level:
            return True
        
        logger.info(f"Permission elevation requested to {new_level.name}: {reason}")
        
        # In production, this would require authentication
        # For testing, auto-grant with logging
        if new_level <= PermissionLevel.DANGEROUS:
            logger.warning(f"Auto-granting elevation to {new_level.name} (would authenticate in production)")
            self.current_level = new_level
            return True
        else:
            logger.error(f"Cannot auto-grant ROOT level permissions")
            return False
    
    def reduce(self, new_level: PermissionLevel) -> bool:
        """Reduce permission level"""
        if new_level < self.current_level:
            self.current_level = new_level
            logger.info(f"Permissions reduced to {self.current_level.name}")
            return True
        return False
    
    def get_current_level(self) -> PermissionLevel:
        """Get current permission level"""
        return self.current_level
    
    def get_level_name(self, level: int) -> str:
        """Get name of permission level"""
        try:
            return PermissionLevel(level).name
        except:
            return "UNKNOWN"
    
    def get_action_permission(self, action_type: str) -> PermissionLevel:
        """Get required permission level for an action"""
        return self.action_permissions.get(action_type, PermissionLevel.USER)
    
    def is_high_risk(self, action_type: str) -> bool:
        """Check if action is high-risk"""
        return action_type in self.high_risk_actions
    
    def clear_cache(self):
        """Clear confirmation cache"""
        self.confirmation_cache.clear()
        logger.debug("Confirmation cache cleared")
    
    async def shutdown(self):
        """Shutdown permission manager"""
        logger.info("Permission manager shutdown")