import platform
import logging
from typing import Dict, Any
import subprocess

logger = logging.getLogger(__name__)

class LinuxSystem:
    """Linux-specific system operations"""
    
    def __init__(self):
        if platform.system() != 'Linux':
            raise RuntimeError("LinuxSystem can only be used on Linux")
        
        logger.info("Initializing Linux system interface")
    
    async def get_active_window(self) -> Dict[str, Any]:
        """Get active window on Linux"""
        try:
            # Try xdotool first
            result = subprocess.run(
                ['xdotool', 'getactivewindow', 'getwindowname'],
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                title = result.stdout.strip()
                
                # Try to get PID
                pid_result = subprocess.run(
                    ['xdotool', 'getactivewindow', 'getwindowpid'],
                    capture_output=True,
                    text=True
                )
                
                pid = int(pid_result.stdout.strip()) if pid_result.returncode == 0 else 0
                
                return {
                    "title": title,
                    "pid": pid,
                    "platform": "linux"
                }
        except FileNotFoundError:
            logger.warning("xdotool not installed")
        
        # Try wmctrl as fallback
        try:
            result = subprocess.run(
                ['wmctrl', '-l'],
                capture_output=True,
                text=True
            )
            
            if result.returncode == 0:
                lines = result.stdout.strip().split('\n')
                if lines:
                    # Get first window (simplistic approach)
                    parts = lines[0].split(None, 3)
                    if len(parts) >= 4:
                        return {
                            "title": parts[3],
                            "platform": "linux"
                        }
        except FileNotFoundError:
            logger.warning("wmctrl not installed")
        
        return {"title": "Unknown", "platform": "linux"}
    
    async def take_screenshot(self, region: tuple = None) -> bytes:
        """Take screenshot on Linux"""
        # Try scrot first
        import tempfile
        import os
        
        try:
            with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
                tmp_path = tmp.name
            
            cmd = ['scrot', tmp_path, '-q', '100']
            if region:
                # scrot uses geometry format: WxH+X+Y
                cmd.extend(['-a', f'{region[0]},{region[1]},{region[2]},{region[3]}'])
            
            result = subprocess.run(cmd, capture_output=True)
            
            if result.returncode == 0 and os.path.exists(tmp_path):
                with open(tmp_path, 'rb') as f:
                    data = f.read()
                os.unlink(tmp_path)
                return data
                
        except FileNotFoundError:
            logger.warning("scrot not installed")
        
        # Try gnome-screenshot
        try:
            with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
                tmp_path = tmp.name
            
            cmd = ['gnome-screenshot', '-f', tmp_path]
            if region:
                cmd.extend(['-a'])  # area selection
            
            result = subprocess.run(cmd, capture_output=True)
            
            if result.returncode == 0 and os.path.exists(tmp_path):
                with open(tmp_path, 'rb') as f:
                    data = f.read()
                os.unlink(tmp_path)
                return data
                
        except FileNotFoundError:
            logger.warning("gnome-screenshot not installed")
        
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
        """Get clipboard on Linux"""
        # Try xclip first
        try:
            result = subprocess.run(
                ['xclip', '-selection', 'clipboard', '-o'],
                capture_output=True,
                text=True
            )
            if result.returncode == 0:
                return result.stdout
        except FileNotFoundError:
            pass
        
        # Try xsel as fallback
        try:
            result = subprocess.run(
                ['xsel', '--clipboard', '--output'],
                capture_output=True,
                text=True
            )
            if result.returncode == 0:
                return result.stdout
        except FileNotFoundError:
            logger.warning("Neither xclip nor xsel installed")
        
        return ""
    
    async def set_clipboard(self, text: str) -> bool:
        """Set clipboard on Linux"""
        # Try xclip first
        try:
            result = subprocess.run(
                ['xclip', '-selection', 'clipboard'],
                input=text,
                text=True
            )
            if result.returncode == 0:
                return True
        except FileNotFoundError:
            pass
        
        # Try xsel as fallback
        try:
            result = subprocess.run(
                ['xsel', '--clipboard', '--input'],
                input=text,
                text=True
            )
            if result.returncode == 0:
                return True
        except FileNotFoundError:
            logger.warning("Neither xclip nor xsel installed")
        
        return False
    
    async def execute_bash(self, command: str) -> Dict[str, Any]:
        """Execute bash command"""
        try:
            result = subprocess.run(
                ['bash', '-c', command],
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