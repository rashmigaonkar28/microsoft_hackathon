"""
Plugin Loader for Omnidesk AI
Dynamically discovers and loads plugins from the plugins directory
"""
import asyncio
import importlib
import inspect
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional

from .base_plugin import Plugin

logger = logging.getLogger(__name__)


class PluginLoader:
    """Dynamically load and manage plugins"""
    
    def __init__(self, plugins_dir: str = "plugins", config: Dict[str, Any] = None):
        self.plugins_dir = Path(plugins_dir)
        self.config = config or {}
        self.plugins: Dict[str, Plugin] = {}
        self.enabled_plugins: List[str] = config.get('enabled', []) if config else []
        self.auto_load = config.get('auto_load', True) if config else True
        
    async def discover_plugins(self) -> List[str]:
        """Discover available plugins in the plugins directory"""
        discovered = []
        
        if not self.plugins_dir.exists():
            logger.warning(f"Plugins directory not found: {self.plugins_dir}")
            return discovered
        
        for item in self.plugins_dir.iterdir():
            if item.is_dir() and not item.name.startswith('_'):
                init_file = item / "__init__.py"
                if init_file.exists():
                    discovered.append(item.name)
                    logger.debug(f"Discovered plugin: {item.name}")
        
        logger.info(f"Discovered {len(discovered)} plugins: {discovered}")
        return discovered
    
    async def load_plugin(self, plugin_name: str) -> Optional[Plugin]:
        """Load a single plugin by name"""
        try:
            # Import the plugin module
            module_path = f"plugins.{plugin_name}"
            module = importlib.import_module(module_path)
            
            # Find the plugin class (inherits from Plugin)
            plugin_class = None
            for name, obj in inspect.getmembers(module, inspect.isclass):
                if issubclass(obj, Plugin) and obj is not Plugin:
                    plugin_class = obj
                    break
            
            if plugin_class is None:
                logger.warning(f"No Plugin subclass found in {plugin_name}")
                return None
            
            # Instantiate the plugin
            plugin_instance = plugin_class()
            
            # Initialize the plugin with config
            plugin_config = self.config.get(plugin_name, {})
            success = await plugin_instance.initialize(plugin_config)
            
            if success:
                self.plugins[plugin_name] = plugin_instance
                logger.info(f"[OK] Loaded plugin: {plugin_name} v{plugin_instance.version}")
                return plugin_instance
            else:
                logger.error(f"Failed to initialize plugin: {plugin_name}")
                return None
                
        except ImportError as e:
            logger.error(f"Failed to import plugin {plugin_name}: {e}")
            return None
        except Exception as e:
            logger.error(f"Error loading plugin {plugin_name}: {e}")
            return None
    
    async def load_all_plugins(self) -> Dict[str, Plugin]:
        """Load all enabled plugins"""
        discovered = await self.discover_plugins()
        
        for plugin_name in discovered:
            # Check if plugin is enabled (or auto_load is on)
            if self.auto_load or plugin_name in self.enabled_plugins:
                await self.load_plugin(plugin_name)
        
        logger.info(f"Loaded {len(self.plugins)} plugins")
        return self.plugins
    
    def get_plugin(self, name: str) -> Optional[Plugin]:
        """Get a loaded plugin by name"""
        return self.plugins.get(name)
    
    def get_all_plugins(self) -> Dict[str, Plugin]:
        """Get all loaded plugins"""
        return self.plugins
    
    def get_all_actions(self) -> Dict[str, callable]:
        """Get all actions from all loaded plugins"""
        all_actions = {}
        
        for plugin_name, plugin in self.plugins.items():
            for action_name, action_handler in plugin.action_handlers.items():
                # Prefix with plugin name for namespacing
                full_action_name = f"{plugin_name}.{action_name}"
                all_actions[full_action_name] = action_handler
                
                # Also register without prefix for common actions
                if action_name not in all_actions:
                    all_actions[action_name] = action_handler
        
        return all_actions
    
    async def execute_action(self, action_name: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """Execute an action from any loaded plugin"""
        # Check if it's a namespaced action (plugin.action)
        if '.' in action_name:
            plugin_name, action = action_name.split('.', 1)
            plugin = self.get_plugin(plugin_name)
            if plugin and action in plugin.action_handlers:
                return await plugin.action_handlers[action](params)
        
        # Search all plugins for the action
        for plugin_name, plugin in self.plugins.items():
            if action_name in plugin.action_handlers:
                return await plugin.action_handlers[action_name](params)
        
        return {"success": False, "error": f"Action not found: {action_name}"}
    
    async def shutdown_all(self):
        """Shutdown all loaded plugins"""
        for plugin_name, plugin in self.plugins.items():
            try:
                await plugin.shutdown()
                logger.debug(f"Shutdown plugin: {plugin_name}")
            except Exception as e:
                logger.error(f"Error shutting down plugin {plugin_name}: {e}")
        
        self.plugins.clear()
        logger.info("All plugins shutdown")
    
    def list_available_actions(self) -> List[Dict[str, Any]]:
        """List all available actions with their metadata"""
        actions_list = []
        
        for plugin_name, plugin in self.plugins.items():
            for action_name, action_handler in plugin.action_handlers.items():
                actions_list.append({
                    "plugin": plugin_name,
                    "action": action_name,
                    "full_name": f"{plugin_name}.{action_name}",
                    "doc": action_handler.__doc__ or "No documentation"
                })
        
        return actions_list
