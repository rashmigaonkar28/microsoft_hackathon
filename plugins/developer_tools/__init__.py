import asyncio
import logging
import subprocess
import json
from typing import Dict, Any, List
from pathlib import Path

from ..base_plugin import Plugin

logger = logging.getLogger(__name__)

class DeveloperToolsPlugin(Plugin):
    """Developer tools plugin"""
    
    def __init__(self):
        super().__init__("developer_tools", "1.0.0")
        self.register_action("execute_shell", self.execute_shell)
        self.register_action("run_python", self.run_python)
        self.register_action("debug_process", self.debug_process)
        self.register_action("get_logs", self.get_logs)
        self.register_action("inspect_system", self.inspect_system)
        self.register_action("test_api", self.test_api)
        self.register_action("format_code", self.format_code)
        self.register_action("lint_code", self.lint_code)
    
    async def initialize(self, config: Dict[str, Any]) -> bool:
        """Initialize developer tools plugin"""
        self.config = config
        logger.info("Developer tools plugin initialized")
        return True
    
    async def shutdown(self):
        """Shutdown developer tools"""
        logger.info("Developer tools plugin shutdown")
    
    async def execute_shell(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Execute shell command
        
        Args:
            command: Shell command to execute
            cwd: Working directory
            timeout: Command timeout in seconds (default: 30)
            capture_output: Capture stdout/stderr (default: True)
        """
        command = params.get("command", "")
        cwd = params.get("cwd")
        timeout = params.get("timeout", 30)
        capture_output = params.get("capture_output", True)
        
        if not command:
            return {"success": False, "error": "No command specified"}
        
        # Security check - dangerous commands
        dangerous_commands = ['rm -rf /', 'format', 'mkfs', 'dd', 'chmod 777', ':(){ :|:& };:']
        for dangerous in dangerous_commands:
            if dangerous in command.lower():
                return {"success": False, "error": f"Dangerous command blocked: {dangerous}"}
        
        try:
            result = subprocess.run(
                command,
                shell=True,
                cwd=cwd,
                capture_output=capture_output,
                text=True,
                timeout=timeout
            )
            
            return {
                "success": result.returncode == 0,
                "returncode": result.returncode,
                "stdout": result.stdout if capture_output else "",
                "stderr": result.stderr if capture_output else "",
                "command": command
            }
            
        except subprocess.TimeoutExpired:
            return {"success": False, "error": "Command timeout"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def run_python(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Run Python code
        
        Args:
            code: Python code to execute
            args: Command line arguments
            timeout: Execution timeout in seconds (default: 10)
        """
        code = params.get("code", "")
        args = params.get("args", [])
        timeout = params.get("timeout", 10)
        
        if not code:
            return {"success": False, "error": "No code specified"}
        
        # Security check - dangerous imports/operations
        dangerous_patterns = [
            'import os.system', 'import subprocess', 'eval(', 'exec(', '__import__',
            'open(', 'write(', 'rmdir', 'remove', 'unlink'
        ]
        
        for pattern in dangerous_patterns:
            if pattern in code:
                return {"success": False, "error": f"Dangerous operation blocked: {pattern}"}
        
        try:
            # Create temporary file
            import tempfile
            with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
                f.write(code)
                temp_file = f.name
            
            # Execute Python code
            cmd = ['python', temp_file]
            if args:
                if isinstance(args, list):
                    cmd.extend(args)
                else:
                    cmd.append(str(args))
            
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=timeout
            )
            
            # Clean up
            import os
            os.unlink(temp_file)
            
            return {
                "success": result.returncode == 0,
                "returncode": result.returncode,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "file": temp_file
            }
            
        except subprocess.TimeoutExpired:
            return {"success": False, "error": "Execution timeout"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def debug_process(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Debug a running process
        
        Args:
            pid: Process ID to debug
            action: Debug action - 'trace', 'profile', 'memory'
            duration: Debug duration in seconds (default: 5)
        """
        pid = params.get("pid")
        action = params.get("action", "trace")
        duration = params.get("duration", 5)
        
        if pid is None:
            return {"success": False, "error": "No PID specified"}
        
        try:
            import psutil
            process = psutil.Process(pid)
            
            if action == "trace":
                # Simple tracing of system calls
                import sys
                if sys.platform == 'linux':
                    result = subprocess.run(
                        ['strace', '-p', str(pid), '-c', f'-T', str(duration)],
                        capture_output=True,
                        text=True,
                        timeout=duration + 2
                    )
                    
                    return {
                        "success": result.returncode == 0,
                        "stdout": result.stdout,
                        "stderr": result.stderr,
                        "action": "trace"
                    }
                else:
                    return {"success": False, "error": "strace only available on Linux"}
            
            elif action == "profile":
                # CPU profiling
                cpu_samples = []
                interval = 0.1
                samples = int(duration / interval)
                
                for i in range(samples):
                    cpu_percent = process.cpu_percent(interval=interval)
                    cpu_samples.append({
                        "time": i * interval,
                        "cpu": cpu_percent
                    })
                
                return {
                    "success": True,
                    "samples": cpu_samples,
                    "average_cpu": sum(s['cpu'] for s in cpu_samples) / len(cpu_samples),
                    "action": "profile"
                }
            
            elif action == "memory":
                # Memory profiling
                import time
                memory_samples = []
                interval = 0.5
                samples = int(duration / interval)
                
                for i in range(samples):
                    memory_info = process.memory_info()
                    memory_samples.append({
                        "time": i * interval,
                        "rss": memory_info.rss,
                        "vms": memory_info.vms
                    })
                    time.sleep(interval)
                
                return {
                    "success": True,
                    "samples": memory_samples,
                    "action": "memory"
                }
            
            else:
                return {"success": False, "error": f"Unknown debug action: {action}"}
            
        except psutil.NoSuchProcess:
            return {"success": False, "error": "Process not found"}
        except Exception as e:
            logger.error(f"Debug process failed: {e}")
            return {"success": False, "error": str(e)}
    
    async def get_logs(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Get system or application logs
        
        Args:
            type: Log type - 'system', 'application', 'security'
            lines: Number of lines to retrieve (default: 100)
            filter: Filter pattern
        """
        log_type = params.get("type", "system")
        lines = params.get("lines", 100)
        filter_pattern = params.get("filter", "")
        
        try:
            import platform
            system = platform.system()
            
            log_files = {
                "system": {
                    "Linux": ["/var/log/syslog", "/var/log/messages"],
                    "Darwin": ["/var/log/system.log"],
                    "Windows": ["C:\\Windows\\System32\\winevt\\Logs\\System.evtx"]
                },
                "application": {
                    "Linux": ["/var/log/auth.log"],
                    "Darwin": ["~/Library/Logs"],
                    "Windows": ["C:\\Windows\\System32\\winevt\\Logs\\Application.evtx"]
                }
            }
            
            # Get appropriate log file for the system
            system_logs = log_files.get(log_type, {}).get(system, [])
            if not system_logs:
                return {"success": False, "error": f"No log files defined for {log_type} on {system}"}
            
            log_content = []
            
            for log_file in system_logs:
                # Expand user directory
                log_file = str(Path(log_file).expanduser())
                
                if Path(log_file).exists():
                    try:
                        with open(log_file, 'r', encoding='utf-8', errors='ignore') as f:
                            file_lines = f.readlines()
                            
                            # Apply filter if specified
                            if filter_pattern:
                                file_lines = [line for line in file_lines 
                                            if filter_pattern.lower() in line.lower()]
                            
                            # Get last N lines
                            file_lines = file_lines[-lines:]
                            
                            log_content.extend(file_lines)
                            
                    except Exception as e:
                        logger.warning(f"Could not read log file {log_file}: {e}")
                        continue
            
            return {
                "success": True,
                "type": log_type,
                "system": system,
                "lines": len(log_content),
                "content": log_content[-lines:]  # Ensure we don't exceed requested lines
            }
            
        except Exception as e:
            logger.error(f"Get logs failed: {e}")
            return {"success": False, "error": str(e)}
    
    async def inspect_system(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Inspect system configuration and state
        
        Args:
            aspect: Aspect to inspect - 'network', 'services', 'packages', 'all'
        """
        aspect = params.get("aspect", "all")
        
        try:
            import platform
            import psutil
            
            system = platform.system()
            info = {}
            
            if aspect in ["network", "all"]:
                # Network information
                net_info = {}
                net_io = psutil.net_io_counters()
                net_if_addrs = psutil.net_if_addrs()
                net_if_stats = psutil.net_if_stats()
                
                net_info["io"] = {
                    "bytes_sent": net_io.bytes_sent,
                    "bytes_recv": net_io.bytes_recv,
                    "packets_sent": net_io.packets_sent,
                    "packets_recv": net_io.packets_recv
                }
                
                net_info["interfaces"] = {}
                for iface, addrs in net_if_addrs.items():
                    net_info["interfaces"][iface] = {
                        "addresses": [str(addr) for addr in addrs],
                        "is_up": net_if_stats[iface].isup if iface in net_if_stats else False
                    }
                
                info["network"] = net_info
            
            if aspect in ["services", "all"] and system != "Windows":
                # Service information (Linux/macOS)
                try:
                    if system == "Linux":
                        result = subprocess.run(
                            ['systemctl', 'list-units', '--type=service', '--state=running'],
                            capture_output=True,
                            text=True
                        )
                        if result.returncode == 0:
                            services = []
                            for line in result.stdout.split('\n')[1:]:  # Skip header
                                if line.strip():
                                    parts = line.split()
                                    if len(parts) >= 5:
                                        services.append({
                                            "name": parts[0],
                                            "load": parts[1],
                                            "active": parts[2],
                                            "sub": parts[3],
                                            "description": " ".join(parts[4:])
                                        })
                            info["services"] = services
                    
                    elif system == "Darwin":
                        result = subprocess.run(
                            ['launchctl', 'list'],
                            capture_output=True,
                            text=True
                        )
                        if result.returncode == 0:
                            info["services"] = result.stdout.split('\n')
                            
                except Exception as e:
                    logger.warning(f"Could not get services: {e}")
            
            if aspect in ["packages", "all"]:
                # Package information
                packages = {}
                
                # Python packages
                try:
                    import pkg_resources
                    python_packages = {pkg.key: pkg.version 
                                     for pkg in pkg_resources.working_set}
                    packages["python"] = python_packages
                except:
                    pass
                
                # System packages (Linux)
                if system == "Linux":
                    try:
                        # Try apt (Debian/Ubuntu)
                        result = subprocess.run(
                            ['apt', 'list', '--installed'],
                            capture_output=True,
                            text=True
                        )
                        if result.returncode == 0:
                            apt_packages = []
                            for line in result.stdout.split('\n')[1:]:  # Skip header
                                if line.strip():
                                    parts = line.split()
                                    if len(parts) >= 2:
                                        apt_packages.append({
                                            "name": parts[0],
                                            "version": parts[1]
                                        })
                            packages["apt"] = apt_packages
                    except:
                        pass
                
                info["packages"] = packages
            
            return {
                "success": True,
                "system": system,
                "aspect": aspect,
                "info": info
            }
            
        except Exception as e:
            logger.error(f"Inspect system failed: {e}")
            return {"success": False, "error": str(e)}
    
    async def test_api(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Test API endpoints
        
        Args:
            url: API endpoint URL
            method: HTTP method - GET, POST, PUT, DELETE (default: GET)
            headers: Request headers
            data: Request data
            timeout: Request timeout in seconds (default: 10)
        """
        url = params.get("url", "")
        method = params.get("method", "GET").upper()
        headers = params.get("headers", {})
        data = params.get("data")
        timeout = params.get("timeout", 10)
        
        if not url:
            return {"success": False, "error": "No URL specified"}
        
        if method not in ["GET", "POST", "PUT", "DELETE", "PATCH"]:
            return {"success": False, "error": f"Invalid HTTP method: {method}"}
        
        try:
            import aiohttp
            import asyncio
            
            async with aiohttp.ClientSession() as session:
                request_args = {
                    "headers": headers,
                    "timeout": aiohttp.ClientTimeout(total=timeout)
                }
                
                if data:
                    if isinstance(data, dict):
                        request_args["json"] = data
                    else:
                        request_args["data"] = str(data)
                
                async with session.request(method, url, **request_args) as response:
                    response_text = await response.text()
                    
                    return {
                        "success": 200 <= response.status < 300,
                        "status": response.status,
                        "headers": dict(response.headers),
                        "body": response_text[:5000],  # Limit response size
                        "url": url,
                        "method": method
                    }
            
        except Exception as e:
            logger.error(f"Test API failed: {e}")
            return {"success": False, "error": str(e)}
    
    async def format_code(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Format code
        
        Args:
            code: Code to format
            language: Programming language
        """
        code = params.get("code", "")
        language = params.get("language", "python")
        
        if not code:
            return {"success": False, "error": "No code specified"}
        
        try:
            if language == "python":
                # Use black formatter if available
                try:
                    import black
                    formatted_code = black.format_str(code, mode=black.FileMode())
                    return {
                        "success": True,
                        "formatted": True,
                        "code": formatted_code,
                        "language": language
                    }
                except ImportError:
                    # Fallback to simple formatting
                    import autopep8
                    formatted_code = autopep8.fix_code(code)
                    return {
                        "success": True,
                        "formatted": True,
                        "code": formatted_code,
                        "language": language
                    }
            
            elif language == "json":
                # Format JSON
                try:
                    parsed = json.loads(code)
                    formatted_code = json.dumps(parsed, indent=2)
                    return {
                        "success": True,
                        "formatted": True,
                        "code": formatted_code,
                        "language": language
                    }
                except json.JSONDecodeError as e:
                    return {"success": False, "error": f"Invalid JSON: {e}"}
            
            else:
                return {"success": False, "error": f"Unsupported language: {language}"}
            
        except Exception as e:
            logger.error(f"Format code failed: {e}")
            return {"success": False, "error": str(e)}
    
    async def lint_code(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Lint code for issues
        
        Args:
            code: Code to lint
            language: Programming language
        """
        code = params.get("code", "")
        language = params.get("language", "python")
        
        if not code:
            return {"success": False, "error": "No code specified"}
        
        try:
            if language == "python":
                # Use pylint or flake8
                import tempfile
                import subprocess
                
                with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
                    f.write(code)
                    temp_file = f.name
                
                # Try flake8 first
                try:
                    result = subprocess.run(
                        ['flake8', temp_file],
                        capture_output=True,
                        text=True
                    )
                    
                    issues = []
                    for line in result.stdout.split('\n'):
                        if line.strip():
                            # Parse flake8 output: filename:line:col: code message
                            parts = line.split(':', 3)
                            if len(parts) >= 4:
                                issues.append({
                                    "line": parts[1],
                                    "column": parts[2],
                                    "code": parts[3].split()[0],
                                    "message": " ".join(parts[3].split()[1:]),
                                    "tool": "flake8"
                                })
                    
                    import os
                    os.unlink(temp_file)
                    
                    return {
                        "success": True,
                        "issues": issues,
                        "issue_count": len(issues),
                        "language": language
                    }
                    
                except FileNotFoundError:
                    # flake8 not available
                    pass
                
                # Fallback to simple syntax check
                try:
                    import ast
                    ast.parse(code)
                    issues = []
                except SyntaxError as e:
                    issues = [{
                        "line": e.lineno,
                        "column": e.offset,
                        "message": e.msg,
                        "tool": "python_ast"
                    }]
                
                import os
                os.unlink(temp_file)
                
                return {
                    "success": True,
                    "issues": issues,
                    "issue_count": len(issues),
                    "language": language
                }
            
            else:
                return {"success": False, "error": f"Unsupported language: {language}"}
            
        except Exception as e:
            logger.error(f"Lint code failed: {e}")
            return {"success": False, "error": str(e)}