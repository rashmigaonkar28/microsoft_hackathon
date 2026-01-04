import asyncio
import logging
from typing import Dict, Any, List
from pathlib import Path
import tempfile

logger = logging.getLogger(__name__)

class ScreenshotWorkflow:
    """Screenshot-related workflows"""
    
    def __init__(self):
        self.workflows = {
            "basic_screenshot": self.basic_screenshot,
            "region_screenshot": self.region_screenshot,
            "screenshot_and_save": self.screenshot_and_save,
            "screenshot_and_share": self.screenshot_and_share
        }
    
    async def execute(self, workflow_name: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a screenshot workflow"""
        if workflow_name not in self.workflows:
            return {"success": False, "error": f"Unknown workflow: {workflow_name}"}
        
        try:
            return await self.workflows[workflow_name](params)
        except Exception as e:
            logger.error(f"Screenshot workflow failed: {e}")
            return {"success": False, "error": str(e)}
    
    async def basic_screenshot(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Take a basic screenshot"""
        try:
            from PIL import ImageGrab
            
            # Take screenshot
            screenshot = ImageGrab.grab()
            
            # Save to temporary file
            with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
                temp_file = f.name
                screenshot.save(temp_file)
            
            return {
                "success": True,
                "file": temp_file,
                "size": screenshot.size,
                "format": "PNG",
                "message": "Screenshot captured successfully"
            }
            
        except ImportError:
            return {"success": False, "error": "Pillow not installed"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def region_screenshot(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Take screenshot of a specific region"""
        try:
            from PIL import ImageGrab
            
            # Get region parameters
            x = params.get('x', 0)
            y = params.get('y', 0)
            width = params.get('width', 800)
            height = params.get('height', 600)
            
            region = (x, y, x + width, y + height)
            
            # Take region screenshot
            screenshot = ImageGrab.grab(bbox=region)
            
            # Save to temporary file
            with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
                temp_file = f.name
                screenshot.save(temp_file)
            
            return {
                "success": True,
                "file": temp_file,
                "region": region,
                "size": screenshot.size,
                "message": f"Screenshot captured of region {region}"
            }
            
        except ImportError:
            return {"success": False, "error": "Pillow not installed"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def screenshot_and_save(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Take screenshot and save to specified location"""
        try:
            from PIL import ImageGrab
            import os
            
            # Get save path
            save_path = params.get('save_path', '')
            if not save_path:
                # Default to screenshots directory
                screenshots_dir = Path.home() / "Pictures" / "Screenshots"
                screenshots_dir.mkdir(parents=True, exist_ok=True)
                
                import datetime
                timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                save_path = screenshots_dir / f"screenshot_{timestamp}.png"
            
            # Take screenshot
            screenshot = ImageGrab.grab()
            
            # Save to specified path
            screenshot.save(save_path)
            
            return {
                "success": True,
                "file": str(save_path),
                "size": screenshot.size,
                "message": f"Screenshot saved to {save_path}"
            }
            
        except ImportError:
            return {"success": False, "error": "Pillow not installed"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def screenshot_and_share(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Take screenshot and share via email or other method"""
        try:
            from PIL import ImageGrab
            import tempfile
            import base64
            
            # Take screenshot
            screenshot = ImageGrab.grab()
            
            # Save to temporary file
            with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as f:
                temp_file = f.name
                screenshot.save(temp_file)
            
            # Read file as base64 for sharing
            with open(temp_file, 'rb') as f:
                image_data = f.read()
                image_base64 = base64.b64encode(image_data).decode('utf-8')
            
            result = {
                "success": True,
                "file": temp_file,
                "size": screenshot.size,
                "base64": image_base64[:100] + "..." if len(image_base64) > 100 else image_base64,
                "message": "Screenshot ready for sharing"
            }
            
            # Check if email parameters are provided
            email_to = params.get('email_to')
            email_subject = params.get('email_subject', 'Screenshot')
            
            if email_to:
                # In a real implementation, this would send an email
                # For now, just add to result
                result['email'] = {
                    'to': email_to,
                    'subject': email_subject,
                    'attachment': temp_file,
                    'status': 'prepared'
                }
            
            return result
            
        except ImportError:
            return {"success": False, "error": "Pillow not installed"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def bulk_screenshots(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Take multiple screenshots with delay"""
        try:
            from PIL import ImageGrab
            import time
            
            count = params.get('count', 3)
            delay = params.get('delay', 1.0)  # seconds
            save_dir = params.get('save_dir', '')
            
            if not save_dir:
                save_dir = tempfile.mkdtemp(prefix='screenshots_')
            
            save_dir = Path(save_dir)
            save_dir.mkdir(parents=True, exist_ok=True)
            
            screenshots = []
            
            for i in range(count):
                logger.info(f"Taking screenshot {i+1}/{count}")
                
                # Take screenshot
                screenshot = ImageGrab.grab()
                
                # Save with timestamp
                import datetime
                timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
                filename = save_dir / f"screenshot_{timestamp}.png"
                screenshot.save(filename)
                
                screenshots.append({
                    'index': i + 1,
                    'file': str(filename),
                    'size': screenshot.size,
                    'timestamp': timestamp
                })
                
                # Wait before next screenshot
                if i < count - 1:
                    time.sleep(delay)
            
            return {
                "success": True,
                "count": len(screenshots),
                "directory": str(save_dir),
                "screenshots": screenshots,
                "message": f"Captured {len(screenshots)} screenshots"
            }
            
        except ImportError:
            return {"success": False, "error": "Pillow not installed"}
        except Exception as e:
            return {"success": False, "error": str(e)}