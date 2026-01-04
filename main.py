#!/usr/bin/env python3
"""
Omnidesk AI - Main Entry Point
Your Ambient Intelligence Layer
"""
import asyncio
import argparse
import logging
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from core.omnidesk import OmnideskCore
from ui.overlay import OmnideskOverlay
from ui.settings_panel import SettingsPanel

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/omnidesk.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

def print_banner():
    """Print application banner"""
    banner = """
    ===============================================================
                         OMNIDESK AI                        
               Your Ambient Intelligence Layer               
                 v0.1.0 - Local-First                       
                                                             
      Features:                                              
      * Local voice recognition                              
      * LLM-powered reasoning                                
      * Full system access                                   
      * Cross-application workflows                          
      * Privacy-first design                                 
    ===============================================================
    """
    print(banner)

async def run_omnidesk(config_path: str = "config.yaml", headless: bool = False):
    """Run Omnidesk AI"""
    print_banner()
    logger.info("[STARTUP] Starting Omnidesk AI...")
    
    # Create necessary directories
    Path("logs").mkdir(exist_ok=True)
    Path("data").mkdir(exist_ok=True)
    
    overlay = None
    try:
        # Initialize Omnidesk core
        omnidesk = OmnideskCore(config_path)
        
        # Initialize UI overlay if not headless
        if not headless:
            try:
                overlay = OmnideskOverlay(omnidesk.config.get('ui', {}))
                overlay.start()
                
                # Connect overlay to Omnidesk events
                async def on_command_received(command: str, context: dict):
                    overlay.update_status("processing", command=command)
                
                overlay.on_command_submit = omnidesk.process_text_command
                
                async def on_action_executed(actions: list, results: list):
                    if results and len(results) > 0:
                        last_result = results[-1]
                        if last_result.get('success'):
                            overlay.update_status("ready", response=last_result.get('description', 'Done'))
                        else:
                            overlay.update_status("error", response=f"Error: {last_result.get('error', 'Unknown')}")
                
                async def on_error(error: Exception, command: str):
                    overlay.update_status("error", response=f"Error: {str(error)[:50]}...")
                
                omnidesk.on_command_received = on_command_received
                omnidesk.on_action_executed = on_action_executed
                omnidesk.on_error = on_error
                
            except Exception as e:
                logger.warning(f"Failed to initialize overlay: {e}")
        
        # Start Omnidesk
        await omnidesk.start()
        
        return True
        
    except KeyboardInterrupt:
        logger.info("[INFO] Shutdown requested by user")
        return True
    except Exception as e:
        logger.error(f"[ERROR] Fatal error: {e}")
        return False
    finally:
        if overlay:
            overlay.shutdown()
        logger.info("[OK] Omnidesk AI shutdown complete")

def run_settings():
    """Run settings panel"""
    try:
        import tkinter as tk
        root = tk.Tk()
        root.withdraw()  # Hide main window
        
        settings = SettingsPanel()
        settings.show()
        
        root.mainloop()
    except ImportError:
        print("Tkinter not available. Please install python3-tk or equivalent.")
    except Exception as e:
        logger.error(f"Settings panel error: {e}")

def run_tests():
    """Run test suite"""
    import subprocess
    import sys
    
    print("🧪 Running tests...")
    
    # Run pytest if available
    try:
        result = subprocess.run([sys.executable, "-m", "pytest", "tests/", "-v"], 
                              capture_output=True, text=True)
        print(result.stdout)
        if result.stderr:
            print(result.stderr)
        return result.returncode == 0
    except FileNotFoundError:
        print("pytest not found. Running basic tests...")
        
        # Run basic test module
        try:
            from tests.test_basic import run_tests
            run_tests()
            return True
        except ImportError as e:
            print(f"Cannot run tests: {e}")
            return False

def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(
        description="Omnidesk AI - Your Ambient Intelligence Layer",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s                    # Start Omnidesk AI
  %(prog)s --debug            # Start with debug logging
  %(prog)s --settings         # Open settings panel
  %(prog)s --test             # Run tests
  %(prog)s --headless         # Run without UI overlay
        """
    )
    
    parser.add_argument("--config", "-c", default="config.yaml", 
                       help="Path to config file (default: config.yaml)")
    parser.add_argument("--debug", "-d", action="store_true", 
                       help="Enable debug logging")
    parser.add_argument("--test", "-t", action="store_true", 
                       help="Run tests")
    parser.add_argument("--settings", "-s", action="store_true", 
                       help="Open settings panel")
    parser.add_argument("--headless", action="store_true", 
                       help="Run without UI overlay")
    parser.add_argument("--version", "-v", action="version", 
                       version="Omnidesk AI v0.1.0")
    
    args = parser.parse_args()
    
    # Set log level
    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)
        logger.debug("Debug logging enabled")
    
    # Determine action
    if args.test:
        success = run_tests()
        sys.exit(0 if success else 1)
    elif args.settings:
        run_settings()
        sys.exit(0)
    else:
        # Run main application
        try:
            success = asyncio.run(run_omnidesk(args.config, args.headless))
            sys.exit(0 if success else 1)
        except KeyboardInterrupt:
            print("\n👋 Goodbye!")
            sys.exit(0)

if __name__ == "__main__":
    main()