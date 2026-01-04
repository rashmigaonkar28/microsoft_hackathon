import platform
import logging
from typing import Dict, Any
import subprocess

logger = logging.getLogger(__name__)

class MacOSSystem:
    """macOS-specific system operations"""
    
    def __init__(self):
        if platform.system() != 'Darwin':
            raise RuntimeError("MacOSSystem can only be used on macOS")
        
        logger.info("Initializing macOS system interface")
    
    async def get_active_window(self) -> Dict[str, Any]:
        """Get active window on macOS"""
        try:
            from AppKit import NSWorkspace
            active_app = NSWorkspace.sharedWorkspace().activeApplication()
            
            return {
                "title": active_app.get('NSApplicationName', 'Unknown'),
                "bundle": active_app.get('NSApplicationBundleIdentifier', ''),
                "path": active_app.get('NSApplicationPath', ''),
                "process": active_app.get('NSApplicationProcessIdentifier', 0),
                "platform": "macos"
            }
        except ImportError:
            logger.warning("PyObjC not available, using fallback")
            
            # Try using AppleScript
            try:
                script = '''
                tell application "System Events"
                    set frontApp to name of first application process whose frontmost is true
                end tell
                return frontApp
                '''
                result = subprocess.run(['osascript', '-e', script], 
                                       capture_output=True, text=True)
                if result.returncode == 0:
                    return {"title": result.stdout.strip(), "platform": "macos"}
            except:
                pass
            
            return {"title": "Unknown", "platform": "macos"}
    
    async def take_screenshot(self, region: tuple = None) -> bytes:
        """Take screenshot on macOS"""
        import tempfile
        import os
        
        try:
            # Use macOS screencapture command
            with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
                tmp_path = tmp.name
            
            cmd = ['screencapture', '-x']  # -x: no sound
            if region:
                # region = (x, y, width, height)
                cmd.extend(['-R', f'{region[0]},{region[1]},{region[2]},{region[3]}'])
            
            cmd.append(tmp_path)
            
            result = subprocess.run(cmd, capture_output=True)
            
            if result.returncode == 0 and os.path.exists(tmp_path):
                with open(tmp_path, 'rb') as f:
                    data = f.read()
                os.unlink(tmp_path)
                return data
            
        except Exception as e:
            logger.error(f"Screenshot failed: {e}")
        
        # Fallback to PIL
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
        """Get clipboard on macOS"""
        try:
            result = subprocess.run(['pbpaste'], capture_output=True, text=True)
            return result.stdout if result.returncode == 0 else ""
        except:
            return ""
    
    async def set_clipboard(self, text: str) -> bool:
        """Set clipboard on macOS"""
        try:
            result = subprocess.run(['pbcopy'], input=text, text=True)
            return result.returncode == 0
        except:
            return False
    
    async def execute_applescript(self, script: str) -> Dict[str, Any]:
        """Execute AppleScript"""
        try:
            result = subprocess.run(
                ['osascript', '-e', script],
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