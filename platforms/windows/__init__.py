import platform
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

class WindowsSystem:
    """Windows-specific system operations"""
    
    def __init__(self):
        if platform.system() != 'Windows':
            raise RuntimeError("WindowsSystem can only be used on Windows")
        
        logger.info("Initializing Windows system interface")
    
    async def get_active_window(self) -> Dict[str, Any]:
        """Get active window on Windows"""
        try:
            import win32gui
            import win32process
            import psutil
            
            hwnd = win32gui.GetForegroundWindow()
            title = win32gui.GetWindowText(hwnd)
            
            # Get process ID
            _, pid = win32process.GetWindowThreadProcessId(hwnd)
            
            # Get process name
            process_name = "Unknown"
            try:
                process = psutil.Process(pid)
                process_name = process.name()
            except:
                pass
            
            return {
                "title": title,
                "hwnd": hwnd,
                "pid": pid,
                "process": process_name,
                "platform": "windows"
            }
        except ImportError:
            logger.warning("win32gui not available, using fallback")
            return {"title": "Unknown", "platform": "windows"}
        except Exception as e:
            logger.error(f"Failed to get active window: {e}")
            return {"title": "Unknown", "platform": "windows"}
    
    async def take_screenshot(self, region: tuple = None) -> bytes:
        """Take screenshot on Windows"""
        try:
            from PIL import ImageGrab
            screenshot = ImageGrab.grab(bbox=region) if region else ImageGrab.grab()
            
            import io
            img_byte_arr = io.BytesIO()
            screenshot.save(img_byte_arr, format='PNG')
            return img_byte_arr.getvalue()
        except ImportError:
            logger.error("PIL not installed")
            return b""
    
    async def get_clipboard(self) -> str:
        """Get clipboard on Windows"""
        try:
            import win32clipboard
            win32clipboard.OpenClipboard()
            try:
                data = win32clipboard.GetClipboardData(win32clipboard.CF_UNICODETEXT)
            except:
                data = ""
            win32clipboard.CloseClipboard()
            return data
        except ImportError:
            logger.warning("win32clipboard not available")
            return ""
    
    async def set_clipboard(self, text: str) -> bool:
        """Set clipboard on Windows"""
        try:
            import win32clipboard
            win32clipboard.OpenClipboard()
            win32clipboard.EmptyClipboard()
            win32clipboard.SetClipboardText(text, win32clipboard.CF_UNICODETEXT)
            win32clipboard.CloseClipboard()
            return True
        except ImportError:
            logger.warning("win32clipboard not available")
            return False
    
    async def execute_powershell(self, command: str) -> Dict[str, Any]:
        """Execute PowerShell command"""
        import subprocess
        
        try:
            result = subprocess.run(
                ["powershell", "-Command", command],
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
        except Exception as e:
            return {"success": False, "error": str(e)}