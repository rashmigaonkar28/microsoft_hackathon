import asyncio
import logging
import psutil
from typing import Dict, Any, List
import subprocess
import platform

from ..base_plugin import Plugin

logger = logging.getLogger(__name__)

class ProcessManagerPlugin(Plugin):
    """Process management plugin"""
    
    def __init__(self):
        super().__init__("process_manager", "1.0.0")
        self.register_action("list_processes", self.list_processes)
        self.register_action("get_process_info", self.get_process_info)
        self.register_action("kill_process", self.kill_process)
        self.register_action("start_process", self.start_process)
        self.register_action("monitor_process", self.monitor_process)
        self.register_action("get_system_stats", self.get_system_stats)
        self.register_action("find_process", self.find_process)
    
    async def initialize(self, config: Dict[str, Any]) -> bool:
        """Initialize process manager plugin"""
        self.config = config
        logger.info("Process manager plugin initialized")
        return True
    
    async def shutdown(self):
        """Shutdown process manager"""
        logger.info("Process manager plugin shutdown")
    
    async def list_processes(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """List running processes
        
        Args:
            limit: Maximum number of processes to return (default: 50)
            sort_by: Sort by 'cpu', 'memory', or 'name' (default: 'cpu')
            user_only: Only show processes for current user (default: True)
        """
        limit = params.get("limit", 50)
        sort_by = params.get("sort_by", "cpu")
        user_only = params.get("user_only", True)
        
        try:
            import getpass
            current_user = getpass.getuser()
            
            processes = []
            for proc in psutil.process_iter(['pid', 'name', 'username', 'cpu_percent', 
                                            'memory_percent', 'status', 'create_time']):
                try:
                    info = proc.info
                    
                    # Filter by user if requested
                    if user_only and info.get('username') != current_user:
                        continue
                    
                    processes.append({
                        'pid': info['pid'],
                        'name': info['name'],
                        'user': info.get('username', 'N/A'),
                        'cpu': info.get('cpu_percent', 0),
                        'memory': info.get('memory_percent', 0),
                        'status': info.get('status', 'unknown'),
                        'created': info.get('create_time', 0),
                        'threads': proc.num_threads()
                    })
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            
            # Sort processes
            if sort_by == 'cpu':
                processes.sort(key=lambda x: x['cpu'], reverse=True)
            elif sort_by == 'memory':
                processes.sort(key=lambda x: x['memory'], reverse=True)
            elif sort_by == 'name':
                processes.sort(key=lambda x: x['name'].lower())
            
            # Apply limit
            processes = processes[:limit]
            
            # Get summary statistics
            total_cpu = sum(p['cpu'] for p in processes)
            total_memory = sum(p['memory'] for p in processes)
            
            return {
                "success": True,
                "count": len(processes),
                "total_cpu": total_cpu,
                "total_memory": total_memory,
                "processes": processes
            }
            
        except Exception as e:
            logger.error(f"List processes failed: {e}")
            return {"success": False, "error": str(e)}
    
    async def get_process_info(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Get detailed information about a process
        
        Args:
            pid: Process ID
            name: Process name (alternative to pid)
        """
        pid = params.get("pid")
        name = params.get("name")
        
        try:
            process = None
            
            if pid is not None:
                process = psutil.Process(pid)
            elif name is not None:
                # Find process by name
                for proc in psutil.process_iter(['name']):
                    try:
                        if proc.info['name'].lower() == name.lower():
                            process = proc
                            break
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        continue
            
            if process is None:
                return {"success": False, "error": "Process not found"}
            
            with process.oneshot():
                info = {
                    'pid': process.pid,
                    'name': process.name(),
                    'exe': process.exe(),
                    'cwd': process.cwd(),
                    'status': process.status(),
                    'created': process.create_time(),
                    'cpu_percent': process.cpu_percent(interval=0.1),
                    'memory_percent': process.memory_percent(),
                    'memory_info': process.memory_info()._asdict(),
                    'io_counters': process.io_counters()._asdict() if process.io_counters() else None,
                    'num_threads': process.num_threads(),
                    'num_fds': process.num_fds() if hasattr(process, 'num_fds') else None,
                    'connections': []
                }
                
                # Get network connections
                try:
                    connections = process.connections()
                    for conn in connections:
                        info['connections'].append({
                            'fd': conn.fd,
                            'family': conn.family,
                            'type': conn.type,
                            'local_address': conn.laddr,
                            'remote_address': conn.raddr,
                            'status': conn.status
                        })
                except (psutil.AccessDenied, psutil.Error):
                    pass
                
                # Get environment variables
                try:
                    info['environ'] = process.environ()
                except:
                    info['environ'] = {}
                
                # Get command line
                try:
                    info['cmdline'] = process.cmdline()
                except:
                    info['cmdline'] = []
            
            return {
                "success": True,
                "process": info
            }
            
        except psutil.NoSuchProcess:
            return {"success": False, "error": "Process not found"}
        except Exception as e:
            logger.error(f"Get process info failed: {e}")
            return {"success": False, "error": str(e)}
    
    async def kill_process(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Kill a process
        
        Args:
            pid: Process ID
            name: Process name (alternative to pid)
            force: Use SIGKILL instead of SIGTERM (default: False)
        """
        pid = params.get("pid")
        name = params.get("name")
        force = params.get("force", False)
        
        try:
            process = None
            
            if pid is not None:
                process = psutil.Process(pid)
            elif name is not None:
                # Find process by name
                for proc in psutil.process_iter(['name']):
                    try:
                        if proc.info['name'].lower() == name.lower():
                            process = proc
                            break
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        continue
            
            if process is None:
                return {"success": False, "error": "Process not found"}
            
            # Safety check - don't kill critical system processes
            critical_processes = ['system', 'init', 'launchd', 'svchost.exe', 'explorer.exe']
            if process.name().lower() in [p.lower() for p in critical_processes]:
                return {"success": False, "error": "Cannot kill critical system process"}
            
            if force:
                process.kill()
            else:
                process.terminate()
            
            # Wait for process to terminate
            try:
                process.wait(timeout=3)
            except psutil.TimeoutExpired:
                # Force kill if not terminated
                process.kill()
            
            return {
                "success": True,
                "pid": process.pid,
                "name": process.name(),
                "killed": True,
                "method": "kill" if force else "terminate"
            }
            
        except psutil.NoSuchProcess:
            return {"success": False, "error": "Process not found"}
        except Exception as e:
            logger.error(f"Kill process failed: {e}")
            return {"success": False, "error": str(e)}
    
    async def start_process(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Start a new process
        
        Args:
            command: Command to execute
            args: List of arguments (optional)
            cwd: Working directory (optional)
            env: Environment variables (optional)
            shell: Run in shell (default: True)
            background: Run in background (default: True)
        """
        command = params.get("command", "")
        args = params.get("args", [])
        cwd = params.get("cwd")
        env = params.get("env")
        shell = params.get("shell", True)
        background = params.get("background", True)
        
        if not command:
            return {"success": False, "error": "No command specified"}
        
        try:
            # Build command list
            cmd_list = [command]
            if args:
                if isinstance(args, list):
                    cmd_list.extend(args)
                else:
                    cmd_list.append(str(args))
            
            # Prepare subprocess arguments
            subprocess_args = {
                "shell": shell,
                "cwd": cwd,
                "env": env
            }
            
            if background:
                # Start in background
                process = subprocess.Popen(
                    cmd_list if not shell else " ".join(cmd_list),
                    **subprocess_args
                )
                
                return {
                    "success": True,
                    "pid": process.pid,
                    "command": command,
                    "background": True,
                    "status": "running"
                }
            else:
                # Run and wait for completion
                result = subprocess.run(
                    cmd_list if not shell else " ".join(cmd_list),
                    **subprocess_args,
                    capture_output=True,
                    text=True
                )
                
                return {
                    "success": result.returncode == 0,
                    "returncode": result.returncode,
                    "stdout": result.stdout,
                    "stderr": result.stderr,
                    "command": command,
                    "background": False
                }
            
        except Exception as e:
            logger.error(f"Start process failed: {e}")
            return {"success": False, "error": str(e)}
    
    async def monitor_process(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Monitor a process for a period of time
        
        Args:
            pid: Process ID to monitor
            duration: Monitoring duration in seconds (default: 10)
            interval: Check interval in seconds (default: 1)
        """
        pid = params.get("pid")
        duration = params.get("duration", 10)
        interval = params.get("interval", 1)
        
        if pid is None:
            return {"success": False, "error": "No PID specified"}
        
        try:
            process = psutil.Process(pid)
            samples = []
            start_time = asyncio.get_event_loop().time()
            
            while (asyncio.get_event_loop().time() - start_time) < duration:
                try:
                    with process.oneshot():
                        sample = {
                            'timestamp': asyncio.get_event_loop().time(),
                            'cpu_percent': process.cpu_percent(),
                            'memory_percent': process.memory_percent(),
                            'memory_rss': process.memory_info().rss,
                            'memory_vms': process.memory_info().vms,
                            'num_threads': process.num_threads(),
                            'status': process.status()
                        }
                        
                        # Get I/O if available
                        try:
                            io = process.io_counters()
                            if io:
                                sample['io_read_bytes'] = io.read_bytes
                                sample['io_write_bytes'] = io.write_bytes
                        except:
                            pass
                        
                        samples.append(sample)
                    
                    await asyncio.sleep(interval)
                    
                except psutil.NoSuchProcess:
                    break
            
            # Calculate statistics
            if samples:
                cpu_samples = [s['cpu_percent'] for s in samples]
                memory_samples = [s['memory_percent'] for s in samples]
                
                stats = {
                    'cpu_avg': sum(cpu_samples) / len(cpu_samples),
                    'cpu_max': max(cpu_samples),
                    'cpu_min': min(cpu_samples),
                    'memory_avg': sum(memory_samples) / len(memory_samples),
                    'memory_max': max(memory_samples),
                    'memory_min': min(memory_samples),
                    'duration': duration,
                    'samples': len(samples)
                }
            else:
                stats = {'duration': 0, 'samples': 0}
            
            return {
                "success": True,
                "pid": pid,
                "alive": len(samples) > 0,
                "stats": stats,
                "samples": samples[:100]  # Limit sample data
            }
            
        except psutil.NoSuchProcess:
            return {"success": False, "error": "Process not found"}
        except Exception as e:
            logger.error(f"Monitor process failed: {e}")
            return {"success": False, "error": str(e)}
    
    async def get_system_stats(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Get system-wide statistics
        
        Args:
            detailed: Include per-CPU stats (default: False)
        """
        detailed = params.get("detailed", False)
        
        try:
            # CPU statistics
            cpu_percent = psutil.cpu_percent(interval=0.1, percpu=detailed)
            
            # Memory statistics
            memory = psutil.virtual_memory()
            swap = psutil.swap_memory()
            
            # Disk statistics
            disk_usage = psutil.disk_usage('/')
            disk_io = psutil.disk_io_counters()
            
            # Network statistics
            net_io = psutil.net_io_counters()
            
            # Process count
            process_count = len(list(psutil.process_iter()))
            
            stats = {
                'cpu': {
                    'percent': cpu_percent if not detailed else cpu_percent[0],
                    'percent_per_cpu': cpu_percent if detailed else None,
                    'count': psutil.cpu_count(),
                    'frequency': psutil.cpu_freq().current if psutil.cpu_freq() else None
                },
                'memory': {
                    'total': memory.total,
                    'available': memory.available,
                    'used': memory.used,
                    'free': memory.free,
                    'percent': memory.percent
                },
                'swap': {
                    'total': swap.total,
                    'used': swap.used,
                    'free': swap.free,
                    'percent': swap.percent
                },
                'disk': {
                    'total': disk_usage.total,
                    'used': disk_usage.used,
                    'free': disk_usage.free,
                    'percent': disk_usage.percent,
                    'read_bytes': disk_io.read_bytes if disk_io else 0,
                    'write_bytes': disk_io.write_bytes if disk_io else 0
                },
                'network': {
                    'bytes_sent': net_io.bytes_sent,
                    'bytes_recv': net_io.bytes_recv,
                    'packets_sent': net_io.packets_sent,
                    'packets_recv': net_io.packets_recv
                },
                'processes': {
                    'total': process_count,
                    'running': len([p for p in psutil.process_iter(['status']) 
                                  if p.info.get('status') == 'running']),
                    'sleeping': len([p for p in psutil.process_iter(['status']) 
                                   if p.info.get('status') == 'sleeping'])
                },
                'boot_time': psutil.boot_time(),
                'uptime': asyncio.get_event_loop().time() - psutil.boot_time()
            }
            
            return {
                "success": True,
                "stats": stats
            }
            
        except Exception as e:
            logger.error(f"Get system stats failed: {e}")
            return {"success": False, "error": str(e)}
    
    async def find_process(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Find processes by various criteria
        
        Args:
            name: Process name (supports wildcards)
            user: Username
            cpu_above: Minimum CPU percentage
            memory_above: Minimum memory percentage
            status: Process status
        """
        name_pattern = params.get("name", "").lower()
        user = params.get("user", "").lower()
        cpu_above = params.get("cpu_above", 0)
        memory_above = params.get("memory_above", 0)
        status = params.get("status", "").lower()
        
        try:
            import fnmatch
            
            matches = []
            for proc in psutil.process_iter(['pid', 'name', 'username', 'cpu_percent', 
                                           'memory_percent', 'status']):
                try:
                    info = proc.info
                    
                    # Apply filters
                    if name_pattern and not fnmatch.fnmatch(info['name'].lower(), name_pattern):
                        continue
                    
                    if user and info.get('username', '').lower() != user:
                        continue
                    
                    if cpu_above > 0 and info.get('cpu_percent', 0) < cpu_above:
                        continue
                    
                    if memory_above > 0 and info.get('memory_percent', 0) < memory_above:
                        continue
                    
                    if status and info.get('status', '').lower() != status:
                        continue
                    
                    matches.append({
                        'pid': info['pid'],
                        'name': info['name'],
                        'user': info.get('username', 'N/A'),
                        'cpu': info.get('cpu_percent', 0),
                        'memory': info.get('memory_percent', 0),
                        'status': info.get('status', 'unknown')
                    })
                    
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            
            return {
                "success": True,
                "count": len(matches),
                "processes": matches
            }
            
        except Exception as e:
            logger.error(f"Find process failed: {e}")
            return {"success": False, "error": str(e)}