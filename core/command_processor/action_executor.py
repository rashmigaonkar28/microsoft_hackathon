import asyncio
import logging
import json
from typing import Dict, Any, List, Optional
from datetime import datetime

from ..security.permissions import PermissionManager

logger = logging.getLogger(__name__)

class ActionExecutor:
    """Execute system actions"""
    
    def __init__(self, permission_manager: PermissionManager):
        self.permission_manager = permission_manager
        self.action_handlers = self._register_action_handlers()
        
    def _register_action_handlers(self) -> Dict[str, callable]:
        """Register action handlers"""
        return {
            "get_time": self._handle_get_time,
            "get_system_info": self._handle_get_system_info,
            "list_processes": self._handle_list_processes,
            "take_screenshot": self._handle_take_screenshot,
            "open_application": self._handle_open_application,
            "execute_command": self._handle_execute_command,
            "read_file": self._handle_read_file,
            "write_file": self._handle_write_file,
            "search_files": self._handle_search_files,
            "enable_developer": self._handle_enable_developer
        }
    
    def register_plugin_actions(self, plugin_actions: Dict[str, callable]):
        """Register actions from plugins
        
        Args:
            plugin_actions: Dictionary of action_name -> handler function
        """
        for action_name, handler in plugin_actions.items():
            if action_name in self.action_handlers:
                logger.debug(f"Overwriting action handler: {action_name}")
            self.action_handlers[action_name] = handler
            
        logger.info(f"Registered {len(plugin_actions)} plugin action handlers")
    
    async def execute(self, actions: List[Dict[str, Any]], context: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Execute a list of actions"""
        results = []
        
        for action in actions:
            action_type = action.get('type', '')
            params = action.get('params', {})
            description = action.get('description', '')
            
            logger.info(f"Executing action: {action_type}")
            
            try:
                # Check permission
                if not self.permission_manager.check(0, [action]):  # 0 means check action-specific permissions
                    results.append({
                        'action': action_type,
                        'success': False,
                        'error': 'Permission denied',
                        'result': None
                    })
                    continue
                
                # Execute action
                if action_type in self.action_handlers:
                    result = await self.action_handlers[action_type](params, context)
                    results.append({
                        'action': action_type,
                        'success': True,
                        'result': result,
                        'description': description
                    })
                else:
                    results.append({
                        'action': action_type,
                        'success': False,
                        'error': f'Unknown action type: {action_type}',
                        'result': None
                    })
                    
            except Exception as e:
                logger.error(f"Action execution failed: {action_type} - {e}")
                results.append({
                    'action': action_type,
                    'success': False,
                    'error': str(e),
                    'result': None
                })
        
        return results
    
    async def _handle_get_time(self, params: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Get current time"""
        now = datetime.now()
        return {
            'time': now.strftime("%I:%M %p"),
            'date': now.strftime("%B %d, %Y"),
            'timestamp': now.isoformat(),
            'timezone': str(now.astimezone().tzinfo)
        }
    
    async def _handle_get_system_info(self, params: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Get system information"""
        import platform
        import psutil
        
        memory = psutil.virtual_memory()
        cpu = psutil.cpu_percent(interval=0.1)
        
        return {
            'platform': platform.system(),
            'platform_version': platform.version(),
            'processor': platform.processor(),
            'memory_total': memory.total,
            'memory_available': memory.available,
            'memory_percent': memory.percent,
            'cpu_percent': cpu,
            'cpu_count': psutil.cpu_count(),
            'boot_time': datetime.fromtimestamp(psutil.boot_time()).isoformat()
        }
    
    async def _handle_list_processes(self, params: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """List running processes"""
        import psutil
        
        count = params.get('count', 10)
        processes = []
        
        for proc in psutil.process_iter(['pid', 'name', 'username', 'cpu_percent', 'memory_percent']):
            try:
                info = proc.info
                processes.append({
                    'pid': info['pid'],
                    'name': info['name'],
                    'user': info['username'],
                    'cpu': info.get('cpu_percent', 0),
                    'memory': info.get('memory_percent', 0)
                })
                
                if len(processes) >= count:
                    break
                    
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        
        # Sort by CPU usage
        processes.sort(key=lambda x: x.get('cpu', 0), reverse=True)
        
        return {
            'count': len(processes),
            'processes': processes
        }
    
    async def _handle_take_screenshot(self, params: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Take a screenshot"""
        try:
            from PIL import ImageGrab
            import os
            from datetime import datetime
            
            # Create screenshots directory
            screenshots_dir = "screenshots"
            os.makedirs(screenshots_dir, exist_ok=True)
            
            # Take screenshot
            screenshot = ImageGrab.grab()
            
            # Save with timestamp
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"{screenshots_dir}/screenshot_{timestamp}.png"
            screenshot.save(filename)
            
            return {
                'success': True,
                'filename': filename,
                'size': screenshot.size,
                'message': f"Screenshot saved to {filename}"
            }
            
        except ImportError:
            return {
                'success': False,
                'error': 'PIL not installed',
                'message': 'Install Pillow for screenshot functionality'
            }
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'message': 'Failed to take screenshot'
            }
    
    async def _handle_open_application(self, params: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Open an application"""
        import subprocess
        import platform
        
        app_name = params.get('name', '')
        app_path = params.get('path', '')
        
        if not app_name and not app_path:
            return {'success': False, 'error': 'No application specified'}
        
        try:
            system = platform.system()
            
            if app_path:
                # Use specific path
                subprocess.Popen(app_path, shell=True)
                return {'success': True, 'message': f'Opened {app_path}'}
            
            # Common application aliases for Windows
            aliases = {
                "google chrome": "chrome",
                "chrome": "chrome",
                "firefox": "firefox",
                "notepad": "notepad",
                "calculator": "calc",
                "edge": "msedge",
                "microsoft edge": "msedge",
                "explorer": "explorer",
                "file explorer": "explorer",
                "file explore": "explorer",
                "files": "explorer",
                "my files": "explorer",
                "file manager": "explorer",
                "cmd": "cmd",
                "command prompt": "cmd",
                "terminal": "powershell",
                "powershell": "powershell",
                "task manager": "taskmgr",
                "spotify": "spotify",
                "discord": "discord",
                "vlc": "vlc",
                "word": "winword",
                "excel": "excel",
                "powerpoint": "powerpnt",
                "visual studio code": "code",
                "vs code": "code",
                "visual": "code",
                "code": "code",
                "browser": "chrome",
                "internet": "chrome"
            }
            
            # Check aliases first
            target_app = aliases.get(app_name.lower(), app_name)
            
            if system == 'Windows':
                try:
                    # Method 1: Try direct start for known aliases (most reliable)
                    if app_name.lower() in aliases:
                        subprocess.Popen(f'start {target_app}', shell=True)
                        return {'success': True, 'message': f'Opened {app_name}'}
                        
                    # Method 2: Use AppOpener for other apps
                    from AppOpener import open as open_app
                    open_app(target_app, match_closest=True, output=False)
                    return {'success': True, 'message': f'Opened {app_name}'}
                except (ImportError, Exception):
                    # Method 3: Fallback to start command
                    subprocess.Popen(f'start "" "{target_app}"', shell=True)
            elif system == 'Darwin':
                subprocess.Popen(['open', '-a', target_app])
            elif system == 'Linux':
                subprocess.Popen([target_app])
            else:
                return {'success': False, 'error': f'Unsupported platform: {system}'}
            
            return {'success': True, 'message': f'Opened {app_name}'}
            
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    async def _handle_execute_command(self, params: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a shell command"""
        # This is a dangerous action - requires high permissions
        import subprocess
        
        command = params.get('command', '')
        if not command:
            return {'success': False, 'error': 'No command specified'}
        
        try:
            result = subprocess.run(
                command,
                shell=True,
                capture_output=True,
                text=True,
                timeout=30  # 30 second timeout
            )
            
            return {
                'success': result.returncode == 0,
                'returncode': result.returncode,
                'stdout': result.stdout,
                'stderr': result.stderr,
                'command': command
            }
            
        except subprocess.TimeoutExpired:
            return {'success': False, 'error': 'Command timeout'}
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    async def _handle_read_file(self, params: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Read a file"""
        import os
        
        filepath = params.get('path', '')
        if not filepath or not os.path.exists(filepath):
            return {'success': False, 'error': 'File not found'}
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
            
            return {
                'success': True,
                'path': filepath,
                'size': os.path.getsize(filepath),
                'content': content[:1000],  # Limit content size
                'full_content_available': len(content) > 1000
            }
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    async def _handle_write_file(self, params: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Write to a file"""
        import os
        
        filepath = params.get('path', '')
        content = params.get('content', '')
        mode = params.get('mode', 'w')  # 'w' for write, 'a' for append
        
        if not filepath:
            return {'success': False, 'error': 'No file path specified'}
        
        try:
            # Create directory if it doesn't exist
            os.makedirs(os.path.dirname(filepath), exist_ok=True)
            
            with open(filepath, mode, encoding='utf-8') as f:
                f.write(content)
            
            return {
                'success': True,
                'path': filepath,
                'size': len(content),
                'mode': mode
            }
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    async def _handle_search_files(self, params: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Search for files"""
        import os
        import fnmatch
        
        directory = params.get('directory', '.')
        pattern = params.get('pattern', '*')
        recursive = params.get('recursive', True)
        
        if not os.path.exists(directory):
            return {'success': False, 'error': 'Directory not found'}
        
        try:
            matches = []
            
            if recursive:
                for root, dirs, files in os.walk(directory):
                    for filename in fnmatch.filter(files, pattern):
                        full_path = os.path.join(root, filename)
                        matches.append({
                            'path': full_path,
                            'size': os.path.getsize(full_path),
                            'modified': os.path.getmtime(full_path)
                        })
            else:
                for filename in os.listdir(directory):
                    if fnmatch.fnmatch(filename, pattern):
                        full_path = os.path.join(directory, filename)
                        if os.path.isfile(full_path):
                            matches.append({
                                'path': full_path,
                                'size': os.path.getsize(full_path),
                                'modified': os.path.getmtime(full_path)
                            })
            
            return {
                'success': True,
                'directory': directory,
                'pattern': pattern,
                'count': len(matches),
                'matches': matches[:50]  # Limit results
            }
        except Exception as e:
            return {'success': False, 'error': str(e)}
    
    async def _handle_enable_developer(self, params: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """Enable developer mode"""
        # This is a very dangerous action
        logger.warning("⚠️ Developer mode enabled - full system access granted")
        
        # In production, this would require additional authentication
        # For now, just log and return success
        
        return {
            'success': True,
            'message': 'Developer mode enabled',
            'warning': 'Full system access granted. Use with caution.',
            'permissions': 'ROOT'
        }