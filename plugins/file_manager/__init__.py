import asyncio
import logging
import os
import shutil
from typing import Dict, Any, List
from pathlib import Path

from ..base_plugin import Plugin

logger = logging.getLogger(__name__)

class FileManagerPlugin(Plugin):
    """File management plugin"""
    
    def __init__(self):
        super().__init__("file_manager", "1.0.0")
        self.register_action("list_files", self.list_files)
        self.register_action("read_file", self.read_file)
        self.register_action("write_file", self.write_file)
        self.register_action("delete_file", self.delete_file)
        self.register_action("create_directory", self.create_directory)
        self.register_action("search_files", self.search_files)
        self.register_action("copy_file", self.copy_file)
        self.register_action("move_file", self.move_file)
        self.register_action("get_file_info", self.get_file_info)
    
    async def initialize(self, config: Dict[str, Any]) -> bool:
        """Initialize file manager plugin"""
        self.config = config
        self.base_path = config.get("base_path", ".")
        logger.info(f"File manager initialized with base path: {self.base_path}")
        return True
    
    async def shutdown(self):
        """Shutdown file manager"""
        logger.info("File manager plugin shutdown")
    
    async def list_files(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """List files in a directory
        
        Args:
            path: Directory path (default: current directory)
            recursive: List recursively (default: False)
            pattern: File pattern filter (default: *)
        """
        path = params.get("path", ".")
        recursive = params.get("recursive", False)
        pattern = params.get("pattern", "*")
        
        try:
            full_path = Path(self.base_path) / path if not os.path.isabs(path) else Path(path)
            
            if not full_path.exists():
                return {"success": False, "error": f"Path not found: {full_path}"}
            
            if not full_path.is_dir():
                return {"success": False, "error": f"Not a directory: {full_path}"}
            
            files = []
            
            if recursive:
                for root, dirs, filenames in os.walk(full_path):
                    for filename in filenames:
                        file_path = Path(root) / filename
                        if file_path.match(pattern):
                            files.append({
                                "name": filename,
                                "path": str(file_path),
                                "size": file_path.stat().st_size,
                                "modified": file_path.stat().st_mtime
                            })
            else:
                for item in full_path.iterdir():
                    if item.match(pattern):
                        files.append({
                            "name": item.name,
                            "path": str(item),
                            "size": item.stat().st_size if item.is_file() else 0,
                            "modified": item.stat().st_mtime,
                            "type": "file" if item.is_file() else "directory"
                        })
            
            return {
                "success": True,
                "path": str(full_path),
                "count": len(files),
                "files": files[:100]  # Limit results
            }
            
        except Exception as e:
            logger.error(f"List files failed: {e}")
            return {"success": False, "error": str(e)}
    
    async def read_file(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Read a file
        
        Args:
            path: File path
            encoding: File encoding (default: utf-8)
            max_size: Maximum bytes to read (default: 1048576 = 1MB)
        """
        path = params.get("path", "")
        encoding = params.get("encoding", "utf-8")
        max_size = params.get("max_size", 1024 * 1024)  # 1MB default
        
        if not path:
            return {"success": False, "error": "No path specified"}
        
        try:
            full_path = Path(self.base_path) / path if not os.path.isabs(path) else Path(path)
            
            if not full_path.exists():
                return {"success": False, "error": f"File not found: {full_path}"}
            
            if not full_path.is_file():
                return {"success": False, "error": f"Not a file: {full_path}"}
            
            file_size = full_path.stat().st_size
            if file_size > max_size:
                return {
                    "success": True,
                    "path": str(full_path),
                    "size": file_size,
                    "content": "",
                    "truncated": True,
                    "message": f"File too large ({file_size} bytes > {max_size} bytes)"
                }
            
            with open(full_path, 'r', encoding=encoding) as f:
                content = f.read()
            
            return {
                "success": True,
                "path": str(full_path),
                "size": file_size,
                "content": content
            }
            
        except Exception as e:
            logger.error(f"Read file failed: {e}")
            return {"success": False, "error": str(e)}
    
    async def write_file(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Write to a file
        
        Args:
            path: File path
            content: Content to write
            mode: Write mode - 'w' for write, 'a' for append (default: 'w')
            encoding: File encoding (default: utf-8)
        """
        path = params.get("path", "")
        content = params.get("content", "")
        mode = params.get("mode", "w")
        encoding = params.get("encoding", "utf-8")
        
        if not path:
            return {"success": False, "error": "No path specified"}
        
        if mode not in ['w', 'a']:
            return {"success": False, "error": "Mode must be 'w' (write) or 'a' (append)"}
        
        try:
            full_path = Path(self.base_path) / path if not os.path.isabs(path) else Path(path)
            
            # Create directory if it doesn't exist
            full_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(full_path, mode, encoding=encoding) as f:
                f.write(content)
            
            return {
                "success": True,
                "path": str(full_path),
                "size": len(content),
                "mode": mode
            }
            
        except Exception as e:
            logger.error(f"Write file failed: {e}")
            return {"success": False, "error": str(e)}
    
    async def delete_file(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Delete a file or directory
        
        Args:
            path: Path to delete
            recursive: Delete directories recursively (default: False)
            force: Force deletion without confirmation (default: False)
        """
        path = params.get("path", "")
        recursive = params.get("recursive", False)
        force = params.get("force", False)
        
        if not path:
            return {"success": False, "error": "No path specified"}
        
        try:
            full_path = Path(self.base_path) / path if not os.path.isabs(path) else Path(path)
            
            if not full_path.exists():
                return {"success": False, "error": f"Path not found: {full_path}"}
            
            # Safety check - don't delete important system directories
            system_paths = ["/", "/home", "/Users", "C:\\", "C:\\Windows"]
            if str(full_path.resolve()) in system_paths:
                return {"success": False, "error": "Cannot delete system directory"}
            
            if full_path.is_file():
                full_path.unlink()
            elif full_path.is_dir():
                if recursive:
                    shutil.rmtree(full_path)
                else:
                    if any(full_path.iterdir()):
                        return {"success": False, "error": "Directory not empty, use recursive=True"}
                    full_path.rmdir()
            
            return {
                "success": True,
                "path": str(full_path),
                "deleted": True
            }
            
        except Exception as e:
            logger.error(f"Delete file failed: {e}")
            return {"success": False, "error": str(e)}
    
    async def create_directory(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Create a directory
        
        Args:
            path: Directory path
            parents: Create parent directories if needed (default: True)
            exist_ok: Don't error if directory exists (default: True)
        """
        path = params.get("path", "")
        parents = params.get("parents", True)
        exist_ok = params.get("exist_ok", True)
        
        if not path:
            return {"success": False, "error": "No path specified"}
        
        try:
            full_path = Path(self.base_path) / path if not os.path.isabs(path) else Path(path)
            
            full_path.mkdir(parents=parents, exist_ok=exist_ok)
            
            return {
                "success": True,
                "path": str(full_path),
                "created": True
            }
            
        except Exception as e:
            logger.error(f"Create directory failed: {e}")
            return {"success": False, "error": str(e)}
    
    async def search_files(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Search for files
        
        Args:
            pattern: Search pattern (supports * wildcards)
            path: Root path to search from (default: current directory)
            recursive: Search recursively (default: True)
            case_sensitive: Case-sensitive search (default: False)
        """
        pattern = params.get("pattern", "*")
        path = params.get("path", ".")
        recursive = params.get("recursive", True)
        case_sensitive = params.get("case_sensitive", False)
        
        try:
            full_path = Path(self.base_path) / path if not os.path.isabs(path) else Path(path)
            
            if not full_path.exists():
                return {"success": False, "error": f"Path not found: {full_path}"}
            
            import fnmatch
            
            matches = []
            
            if recursive:
                for root, dirs, filenames in os.walk(full_path):
                    for filename in filenames:
                        if fnmatch.fnmatch(filename if case_sensitive else filename.lower(), 
                                         pattern if case_sensitive else pattern.lower()):
                            file_path = Path(root) / filename
                            matches.append({
                                "name": filename,
                                "path": str(file_path),
                                "size": file_path.stat().st_size,
                                "modified": file_path.stat().st_mtime
                            })
            else:
                for item in full_path.iterdir():
                    if item.is_file():
                        if fnmatch.fnmatch(item.name if case_sensitive else item.name.lower(),
                                         pattern if case_sensitive else pattern.lower()):
                            matches.append({
                                "name": item.name,
                                "path": str(item),
                                "size": item.stat().st_size,
                                "modified": item.stat().st_mtime
                            })
            
            return {
                "success": True,
                "pattern": pattern,
                "path": str(full_path),
                "count": len(matches),
                "matches": matches[:100]  # Limit results
            }
            
        except Exception as e:
            logger.error(f"Search files failed: {e}")
            return {"success": False, "error": str(e)}
    
    async def copy_file(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Copy a file or directory
        
        Args:
            source: Source path
            destination: Destination path
            overwrite: Overwrite if exists (default: False)
        """
        source = params.get("source", "")
        destination = params.get("destination", "")
        overwrite = params.get("overwrite", False)
        
        if not source or not destination:
            return {"success": False, "error": "Source and destination required"}
        
        try:
            source_path = Path(self.base_path) / source if not os.path.isabs(source) else Path(source)
            dest_path = Path(self.base_path) / destination if not os.path.isabs(destination) else Path(destination)
            
            if not source_path.exists():
                return {"success": False, "error": f"Source not found: {source_path}"}
            
            if dest_path.exists() and not overwrite:
                return {"success": False, "error": f"Destination exists: {dest_path}"}
            
            if source_path.is_file():
                shutil.copy2(source_path, dest_path)
            else:
                shutil.copytree(source_path, dest_path, dirs_exist_ok=overwrite)
            
            return {
                "success": True,
                "source": str(source_path),
                "destination": str(dest_path),
                "copied": True
            }
            
        except Exception as e:
            logger.error(f"Copy file failed: {e}")
            return {"success": False, "error": str(e)}
    
    async def move_file(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Move a file or directory
        
        Args:
            source: Source path
            destination: Destination path
            overwrite: Overwrite if exists (default: False)
        """
        source = params.get("source", "")
        destination = params.get("destination", "")
        overwrite = params.get("overwrite", False)
        
        if not source or not destination:
            return {"success": False, "error": "Source and destination required"}
        
        try:
            source_path = Path(self.base_path) / source if not os.path.isabs(source) else Path(source)
            dest_path = Path(self.base_path) / destination if not os.path.isabs(destination) else Path(destination)
            
            if not source_path.exists():
                return {"success": False, "error": f"Source not found: {source_path}"}
            
            if dest_path.exists() and not overwrite:
                return {"success": False, "error": f"Destination exists: {dest_path}"}
            
            if dest_path.exists() and overwrite:
                if dest_path.is_file():
                    dest_path.unlink()
                else:
                    shutil.rmtree(dest_path)
            
            shutil.move(source_path, dest_path)
            
            return {
                "success": True,
                "source": str(source_path),
                "destination": str(dest_path),
                "moved": True
            }
            
        except Exception as e:
            logger.error(f"Move file failed: {e}")
            return {"success": False, "error": str(e)}
    
    async def get_file_info(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Get detailed file information
        
        Args:
            path: File path
        """
        path = params.get("path", "")
        
        if not path:
            return {"success": False, "error": "No path specified"}
        
        try:
            full_path = Path(self.base_path) / path if not os.path.isabs(path) else Path(path)
            
            if not full_path.exists():
                return {"success": False, "error": f"Path not found: {full_path}"}
            
            stat = full_path.stat()
            
            info = {
                "path": str(full_path),
                "name": full_path.name,
                "size": stat.st_size,
                "created": stat.st_ctime,
                "modified": stat.st_mtime,
                "accessed": stat.st_atime,
                "is_file": full_path.is_file(),
                "is_dir": full_path.is_dir(),
                "is_symlink": full_path.is_symlink(),
                "parent": str(full_path.parent),
                "suffix": full_path.suffix,
                "stem": full_path.stem
            }
            
            # Try to get additional info for common file types
            if full_path.is_file():
                import mimetypes
                mime_type, encoding = mimetypes.guess_type(str(full_path))
                if mime_type:
                    info["mime_type"] = mime_type
                if encoding:
                    info["encoding"] = encoding
                
                # Get file hash if it's a reasonable size
                if stat.st_size < 10 * 1024 * 1024:  # 10MB
                    import hashlib
                    with open(full_path, 'rb') as f:
                        file_hash = hashlib.md5()
                        for chunk in iter(lambda: f.read(4096), b""):
                            file_hash.update(chunk)
                    info["md5_hash"] = file_hash.hexdigest()
            
            return {
                "success": True,
                "info": info
            }
            
        except Exception as e:
            logger.error(f"Get file info failed: {e}")
            return {"success": False, "error": str(e)}