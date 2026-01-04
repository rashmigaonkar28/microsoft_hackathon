import asyncio
import logging
import platform
import psutil
from datetime import datetime
from typing import Dict, Any, List, Optional
import json

logger = logging.getLogger(__name__)

class SystemState:
    """Monitor and track system state"""
    
    def __init__(self):
        self.current_state = {}
        self.state_history = []
        self.update_interval = 2.0
        self.last_update = None
        
    async def initialize(self):
        """Initialize system state monitoring"""
        logger.info("[INIT] Initializing system state monitor")
        
        # Get initial state
        await self.update()
        logger.info("[OK] System state monitor initialized")
        return True
    
    async def update(self):
        """Update system state"""
        try:
            state = {
                'timestamp': datetime.now().isoformat(),
                'platform': await self._get_platform_info(),
                'system': await self._get_system_info(),
                'resources': await self._get_resource_info(),
                'processes': await self._get_process_info(),
                'network': await self._get_network_info(),
                'storage': await self._get_storage_info(),
                'active': await self._get_active_info(),
                'user': await self._get_user_info()
            }
            
            self.current_state = state
            self.state_history.append(state)
            self.last_update = datetime.now()
            
            # Keep history manageable
            if len(self.state_history) > 100:
                self.state_history = self.state_history[-100:]
            
            logger.debug("System state updated")
            return state
            
        except Exception as e:
            logger.error(f"Failed to update system state: {e}")
            return self.current_state
    
    async def _get_platform_info(self) -> Dict[str, Any]:
        """Get platform information"""
        return {
            'system': platform.system(),
            'release': platform.release(),
            'version': platform.version(),
            'machine': platform.machine(),
            'processor': platform.processor(),
            'python_version': platform.python_version(),
            'architecture': platform.architecture()[0]
        }
    
    async def _get_system_info(self) -> Dict[str, Any]:
        """Get system information"""
        try:
            boot_time = datetime.fromtimestamp(psutil.boot_time())
            return {
                'boot_time': boot_time.isoformat(),
                'uptime': str(datetime.now() - boot_time),
                'hostname': platform.node(),
                'timezone': str(datetime.now().astimezone().tzinfo)
            }
        except:
            return {}
    
    async def _get_resource_info(self) -> Dict[str, Any]:
        """Get resource usage information"""
        try:
            memory = psutil.virtual_memory()
            swap = psutil.swap_memory()
            cpu = psutil.cpu_percent(interval=0.1, percpu=True)
            
            return {
                'memory': {
                    'total': memory.total,
                    'available': memory.available,
                    'percent': memory.percent,
                    'used': memory.used,
                    'free': memory.free
                },
                'swap': {
                    'total': swap.total,
                    'used': swap.used,
                    'percent': swap.percent,
                    'free': swap.free
                },
                'cpu': {
                    'percent': sum(cpu) / len(cpu) if cpu else 0,
                    'percent_per_core': cpu,
                    'count': psutil.cpu_count(),
                    'frequency': psutil.cpu_freq().current if psutil.cpu_freq() else 0
                }
            }
        except:
            return {}
    
    async def _get_process_info(self) -> List[Dict[str, Any]]:
        """Get process information"""
        processes = []
        try:
            for proc in psutil.process_iter(['pid', 'name', 'username', 'cpu_percent', 'memory_percent', 'status']):
                try:
                    info = proc.info
                    processes.append({
                        'pid': info['pid'],
                        'name': info['name'],
                        'user': info['username'],
                        'cpu': info.get('cpu_percent', 0),
                        'memory': info.get('memory_percent', 0),
                        'status': info.get('status', 'unknown')
                    })
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            
            # Sort by CPU usage
            processes.sort(key=lambda x: x.get('cpu', 0), reverse=True)
            return processes[:15]  # Return top 15
            
        except:
            return []
    
    async def _get_network_info(self) -> Dict[str, Any]:
        """Get network information"""
        try:
            net_io = psutil.net_io_counters()
            connections = psutil.net_connections()
            
            return {
                'bytes_sent': net_io.bytes_sent,
                'bytes_recv': net_io.bytes_recv,
                'packets_sent': net_io.packets_sent,
                'packets_recv': net_io.packets_recv,
                'connections': len([c for c in connections if c.status == 'ESTABLISHED'])
            }
        except:
            return {}
    
    async def _get_storage_info(self) -> Dict[str, Any]:
        """Get storage information"""
        try:
            partitions = psutil.disk_partitions()
            storage_info = []
            
            for partition in partitions:
                try:
                    usage = psutil.disk_usage(partition.mountpoint)
                    storage_info.append({
                        'device': partition.device,
                        'mountpoint': partition.mountpoint,
                        'fstype': partition.fstype,
                        'total': usage.total,
                        'used': usage.used,
                        'free': usage.free,
                        'percent': usage.percent
                    })
                except:
                    continue
            
            return {'partitions': storage_info}
        except:
            return {'partitions': []}
    
    async def _get_active_info(self) -> Dict[str, Any]:
        """Get active window/application information"""
        try:
            platform_system = platform.system()
            
            if platform_system == 'Windows':
                return await self._get_windows_active_info()
            elif platform_system == 'Darwin':
                return await self._get_macos_active_info()
            elif platform_system == 'Linux':
                return await self._get_linux_active_info()
            else:
                return {}
                
        except Exception as e:
            logger.debug(f"Could not get active info: {e}")
            return {}
    
    async def _get_windows_active_info(self) -> Dict[str, Any]:
        """Get active info for Windows"""
        try:
            import pygetwindow as gw
            active = gw.getActiveWindow()
            
            if active:
                return {
                    'window': {
                        'title': active.title,
                        'left': active.left,
                        'top': active.top,
                        'width': active.width,
                        'height': active.height
                    }
                }
        except:
            pass
        return {}
    
    async def _get_macos_active_info(self) -> Dict[str, Any]:
        """Get active info for macOS"""
        try:
            from AppKit import NSWorkspace
            active_app = NSWorkspace.sharedWorkspace().activeApplication()
            
            return {
                'application': {
                    'name': active_app.get('NSApplicationName', 'Unknown'),
                    'bundle': active_app.get('NSApplicationBundleIdentifier', ''),
                    'path': active_app.get('NSApplicationPath', '')
                }
            }
        except:
            return {}
    
    async def _get_linux_active_info(self) -> Dict[str, Any]:
        """Get active info for Linux"""
        try:
            import subprocess
            # Try to get active window using xdotool
            result = subprocess.run(
                ['xdotool', 'getactivewindow', 'getwindowname'],
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                return {'window': {'title': result.stdout.strip()}}
        except:
            pass
        return {}
    
    async def _get_user_info(self) -> Dict[str, Any]:
        """Get user information"""
        try:
            import getpass
            return {
                'username': getpass.getuser(),
                'home': psutil.Process().username()
            }
        except:
            return {}
    
    def get_context(self) -> Dict[str, Any]:
        """Get current context for LLM"""
        if not self.current_state:
            return {
                'time': datetime.now().isoformat(),
                'platform': platform.system(),
                'active': 'unknown'
            }
        
        # Extract relevant context for LLM
        return {
            'time': self.current_state.get('timestamp', ''),
            'platform': self.current_state.get('platform', {}).get('system', 'unknown'),
            'active_window': self.current_state.get('active', {}).get('window', {}).get('title', '') or 
                            self.current_state.get('active', {}).get('application', {}).get('name', ''),
            'memory_usage': self.current_state.get('resources', {}).get('memory', {}).get('percent', 0),
            'cpu_usage': self.current_state.get('resources', {}).get('cpu', {}).get('percent', 0),
            'process_count': len(self.current_state.get('processes', [])),
            'user': self.current_state.get('user', {}).get('username', '')
        }
    
    def get_state_summary(self) -> str:
        """Get a human-readable state summary"""
        if not self.current_state:
            return "System state not available"
        
        resources = self.current_state.get('resources', {})
        memory = resources.get('memory', {})
        cpu = resources.get('cpu', {})
        
        return f"""System Status:
• CPU: {cpu.get('percent', 0):.1f}%
• Memory: {memory.get('percent', 0):.1f}%
• Processes: {len(self.current_state.get('processes', []))}
• Uptime: {self.current_state.get('system', {}).get('uptime', 'unknown')}"""
    
    async def shutdown(self):
        """Shutdown system state monitor"""
        logger.info("System state monitor shutdown")