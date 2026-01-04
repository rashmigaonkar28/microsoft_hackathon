import platform
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

class SystemInterface:
    """Base system interface for cross-platform operations"""
    
    def __init__(self):
        self.system_type = platform.system()
        self.platform_module = self._get_platform_module()
        
    def _get_platform_module(self):
        """Get platform-specific implementation"""
        if self.system_type == 'Windows':
            from .windows import WindowsSystem
            return WindowsSystem()
        elif self.system_type == 'Darwin':
            from .macos import MacOSSystem
            return MacOSSystem()
        elif self.system_type == 'Linux':
            from .linux import LinuxSystem
            return LinuxSystem()
        else:
            logger.warning(f"Unsupported platform: {self.system_type}")
            return None
    
    async def get_active_window(self) -> Dict[str, Any]:
        """Get active window information"""
        if self.platform_module:
            return await self.platform_module.get_active_window()
        return {"title": "Unknown", "process": "Unknown"}
    
    async def take_screenshot(self, region: tuple = None) -> bytes:
        """Take screenshot"""
        if self.platform_module:
            return await self.platform_module.take_screenshot(region)
        
        # Fallback using PIL
        try:
            from PIL import ImageGrab
            screenshot = ImageGrab.grab(bbox=region) if region else ImageGrab.grab()
            import io
            img_byte_arr = io.BytesIO()
            screenshot.save(img_byte_arr, format='PNG')
            return img_byte_arr.getvalue()
        except ImportError:
            logger.error("PIL not installed for screenshot")
            return b""
    
    async def get_clipboard(self) -> str:
        """Get clipboard content"""
        if self.platform_module:
            return await self.platform_module.get_clipboard()
        
        # Fallback using pyperclip
        try:
            import pyperclip
            return pyperclip.paste()
        except ImportError:
            logger.error("Pyperclip not installed")
            return ""
    
    async def set_clipboard(self, text: str) -> bool:
        """Set clipboard content"""
        if self.platform_module:
            return await self.platform_module.set_clipboard(text)
        
        try:
            import pyperclip
            pyperclip.copy(text)
            return True
        except ImportError:
            logger.error("Pyperclip not installed")
            return False
    
    async def list_processes(self) -> list:
        """List running processes"""
        import psutil
        
        processes = []
        for proc in psutil.process_iter(['pid', 'name', 'username', 'status']):
            try:
                processes.append(proc.info)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        
        return processes
    
    async def kill_process(self, pid: int) -> bool:
        """Kill a process"""
        import psutil
        
        try:
            process = psutil.Process(pid)
            process.terminate()  # Try graceful termination first
            try:
                process.wait(timeout=3)
            except psutil.TimeoutExpired:
                process.kill()  # Force kill if doesn't terminate
            return True
        except (psutil.NoSuchProcess, psutil.AccessDenied) as e:
            logger.error(f"Failed to kill process {pid}: {e}")
            return False
    
    async def execute_command(self, command: str, cwd: str = None) -> Dict[str, Any]:
        """Execute a shell command"""
        import subprocess
        
        try:
            result = subprocess.run(
                command,
                shell=True,
                cwd=cwd,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            return {
                "success": result.returncode == 0,
                "returncode": result.returncode,
                "stdout": result.stdout,
                "stderr": result.stderr
            }
        except subprocess.TimeoutExpired:
            return {"success": False, "error": "Command timeout"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def get_system_info(self) -> Dict[str, Any]:
        """Get detailed system information"""
        import psutil
        
        return {
            "platform": self.system_type,
            "platform_version": platform.version(),
            "architecture": platform.architecture()[0],
            "processor": platform.processor(),
            "memory": {
                "total": psutil.virtual_memory().total,
                "available": psutil.virtual_memory().available,
                "percent": psutil.virtual_memory().percent
            },
            "cpu": {
                "count": psutil.cpu_count(),
                "percent": psutil.cpu_percent(interval=0.1)
            },
            "disk": {
                "total": psutil.disk_usage('/').total,
                "used": psutil.disk_usage('/').used,
                "free": psutil.disk_usage('/').free
            },
            "boot_time": psutil.boot_time()
        }
    
    async def open_file(self, filepath: str) -> bool:
        """Open a file with default application"""
        import os
        import subprocess
        
        if not os.path.exists(filepath):
            logger.error(f"File not found: {filepath}")
            return False
        
        try:
            if self.system_type == 'Windows':
                os.startfile(filepath)
            elif self.system_type == 'Darwin':
                subprocess.run(['open', filepath])
            elif self.system_type == 'Linux':
                subprocess.run(['xdg-open', filepath])
            else:
                return False
            return True
        except Exception as e:
            logger.error(f"Failed to open file: {e}")
            return False
    
    async def open_application(self, app_name: str) -> bool:
        """Open an application"""
        import subprocess
        
        try:
            if self.system_type == 'Windows':
                subprocess.Popen(f'start {app_name}', shell=True)
            elif self.system_type == 'Darwin':
                subprocess.Popen(['open', '-a', app_name])
            elif self.system_type == 'Linux':
                subprocess.Popen([app_name])
            else:
                return False
            return True
        except Exception as e:
            logger.error(f"Failed to open application: {e}")
            return False