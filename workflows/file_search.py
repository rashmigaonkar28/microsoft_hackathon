import asyncio
import logging
import os
import fnmatch
from typing import Dict, Any, List
from pathlib import Path
import hashlib

logger = logging.getLogger(__name__)

class FileSearchWorkflow:
    """File search and management workflows"""
    
    def __init__(self):
        self.workflows = {
            "find_files": self.find_files,
            "search_content": self.search_content,
            "organize_files": self.organize_files,
            "duplicate_finder": self.duplicate_finder,
            "recent_files": self.recent_files
        }
    
    async def execute(self, workflow_name: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a file search workflow"""
        if workflow_name not in self.workflows:
            return {"success": False, "error": f"Unknown workflow: {workflow_name}"}
        
        try:
            return await self.workflows[workflow_name](params)
        except Exception as e:
            logger.error(f"File search workflow failed: {e}")
            return {"success": False, "error": str(e)}
    
    async def find_files(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Find files by name pattern"""
        directory = params.get('directory', '.')
        pattern = params.get('pattern', '*')
        recursive = params.get('recursive', True)
        limit = params.get('limit', 100)
        
        try:
            directory = Path(directory).expanduser().resolve()
            
            if not directory.exists():
                return {"success": False, "error": f"Directory not found: {directory}"}
            
            if not directory.is_dir():
                return {"success": False, "error": f"Not a directory: {directory}"}
            
            matches = []
            
            if recursive:
                for root, dirs, files in os.walk(directory):
                    for filename in files:
                        if fnmatch.fnmatch(filename, pattern):
                            file_path = Path(root) / filename
                            matches.append({
                                'name': filename,
                                'path': str(file_path),
                                'size': file_path.stat().st_size,
                                'modified': file_path.stat().st_mtime,
                                'type': self._get_file_type(file_path)
                            })
                            
                            if len(matches) >= limit:
                                break
                    
                    if len(matches) >= limit:
                        break
            else:
                for item in directory.iterdir():
                    if item.is_file() and fnmatch.fnmatch(item.name, pattern):
                        matches.append({
                            'name': item.name,
                            'path': str(item),
                            'size': item.stat().st_size,
                            'modified': item.stat().st_mtime,
                            'type': self._get_file_type(item)
                        })
                        
                        if len(matches) >= limit:
                            break
            
            return {
                "success": True,
                "directory": str(directory),
                "pattern": pattern,
                "count": len(matches),
                "files": matches,
                "message": f"Found {len(matches)} files matching '{pattern}'"
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def search_content(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Search for files containing specific text"""
        directory = params.get('directory', '.')
        search_text = params.get('text', '')
        file_pattern = params.get('file_pattern', '*')
        case_sensitive = params.get('case_sensitive', False)
        limit = params.get('limit', 50)
        
        if not search_text:
            return {"success": False, "error": "No search text specified"}
        
        try:
            directory = Path(directory).expanduser().resolve()
            
            if not directory.exists():
                return {"success": False, "error": f"Directory not found: {directory}"}
            
            matches = []
            
            for root, dirs, files in os.walk(directory):
                for filename in files:
                    if fnmatch.fnmatch(filename, file_pattern):
                        file_path = Path(root) / filename
                        
                        try:
                            # Try to read and search the file
                            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                                content = f.read()
                                
                                search_in = content if case_sensitive else content.lower()
                                text_to_find = search_text if case_sensitive else search_text.lower()
                                
                                if text_to_find in search_in:
                                    # Count occurrences
                                    occurrences = search_in.count(text_to_find)
                                    
                                    # Find first occurrence position
                                    first_pos = search_in.find(text_to_find)
                                    context_start = max(0, first_pos - 50)
                                    context_end = min(len(content), first_pos + len(search_text) + 50)
                                    context = content[context_start:context_end]
                                    
                                    matches.append({
                                        'name': filename,
                                        'path': str(file_path),
                                        'occurrences': occurrences,
                                        'context': context,
                                        'size': file_path.stat().st_size,
                                        'type': self._get_file_type(file_path)
                                    })
                                    
                                    if len(matches) >= limit:
                                        break
                        
                        except (UnicodeDecodeError, PermissionError, IOError):
                            # Skip files that can't be read
                            continue
                
                if len(matches) >= limit:
                    break
            
            return {
                "success": True,
                "directory": str(directory),
                "search_text": search_text,
                "count": len(matches),
                "files": matches,
                "message": f"Found {len(matches)} files containing '{search_text}'"
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def organize_files(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Organize files by type/date"""
        directory = params.get('directory', '.')
        organize_by = params.get('organize_by', 'type')  # 'type', 'date', 'size'
        action = params.get('action', 'report')  # 'report', 'organize'
        
        try:
            directory = Path(directory).expanduser().resolve()
            
            if not directory.exists():
                return {"success": False, "error": f"Directory not found: {directory}"}
            
            files_by_category = {}
            total_files = 0
            
            for item in directory.iterdir():
                if item.is_file():
                    total_files += 1
                    
                    if organize_by == 'type':
                        category = self._get_file_type(item)
                    elif organize_by == 'date':
                        import datetime
                        mtime = datetime.datetime.fromtimestamp(item.stat().st_mtime)
                        category = mtime.strftime('%Y-%m')
                    elif organize_by == 'size':
                        size = item.stat().st_size
                        if size < 1024:  # < 1KB
                            category = 'tiny'
                        elif size < 1024 * 1024:  # < 1MB
                            category = 'small'
                        elif size < 1024 * 1024 * 100:  # < 100MB
                            category = 'medium'
                        else:
                            category = 'large'
                    else:
                        category = 'other'
                    
                    if category not in files_by_category:
                        files_by_category[category] = []
                    
                    files_by_category[category].append({
                        'name': item.name,
                        'path': str(item),
                        'size': item.stat().st_size,
                        'modified': item.stat().st_mtime
                    })
            
            result = {
                "success": True,
                "directory": str(directory),
                "organize_by": organize_by,
                "total_files": total_files,
                "categories": {
                    category: len(files) 
                    for category, files in files_by_category.items()
                },
                "message": f"Found {total_files} files in {len(files_by_category)} categories"
            }
            
            if action == 'organize':
                # Actually organize files into subdirectories
                organized_count = await self._organize_files(directory, files_by_category, organize_by)
                result['organized_count'] = organized_count
                result['action'] = 'organized'
                result['message'] = f"Organized {organized_count} files"
            
            return result
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def _organize_files(self, directory: Path, files_by_category: dict, organize_by: str) -> int:
        """Actually organize files into subdirectories"""
        organized_count = 0
        
        for category, files in files_by_category.items():
            # Create category directory
            category_dir = directory / category
            category_dir.mkdir(exist_ok=True)
            
            for file_info in files:
                file_path = Path(file_info['path'])
                
                try:
                    # Move file to category directory
                    new_path = category_dir / file_path.name
                    
                    # Handle filename conflicts
                    counter = 1
                    while new_path.exists():
                        stem = file_path.stem
                        suffix = file_path.suffix
                        new_path = category_dir / f"{stem}_{counter}{suffix}"
                        counter += 1
                    
                    file_path.rename(new_path)
                    organized_count += 1
                    
                except Exception as e:
                    logger.warning(f"Failed to organize {file_path}: {e}")
                    continue
        
        return organized_count
    
    async def duplicate_finder(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Find duplicate files"""
        directory = params.get('directory', '.')
        recursive = params.get('recursive', True)
        min_size = params.get('min_size', 1024)  # 1KB minimum
        
        try:
            directory = Path(directory).expanduser().resolve()
            
            if not directory.exists():
                return {"success": False, "error": f"Directory not found: {directory}"}
            
            # Collect file hashes
            file_hashes = {}
            duplicates = []
            
            if recursive:
                walker = os.walk(directory)
            else:
                walker = [(str(directory), [], [f.name for f in directory.iterdir() if f.is_file()])]
            
            for root, dirs, files in walker:
                for filename in files:
                    file_path = Path(root) / filename
                    
                    try:
                        file_size = file_path.stat().st_size
                        
                        if file_size < min_size:
                            continue
                        
                        # Calculate file hash
                        file_hash = await self._calculate_file_hash(file_path)
                        
                        if file_hash in file_hashes:
                            # Found duplicate
                            original = file_hashes[file_hash]
                            duplicates.append({
                                'original': original,
                                'duplicate': {
                                    'name': filename,
                                    'path': str(file_path),
                                    'size': file_size,
                                    'hash': file_hash
                                }
                            })
                        else:
                            file_hashes[file_hash] = {
                                'name': filename,
                                'path': str(file_path),
                                'size': file_size,
                                'hash': file_hash
                            }
                    
                    except (PermissionError, IOError) as e:
                        continue
            
            # Group duplicates
            duplicate_groups = {}
            for dup in duplicates:
                original_hash = dup['original']['hash']
                if original_hash not in duplicate_groups:
                    duplicate_groups[original_hash] = {
                        'original': dup['original'],
                        'duplicates': []
                    }
                duplicate_groups[original_hash]['duplicates'].append(dup['duplicate'])
            
            total_duplicates = sum(len(group['duplicates']) for group in duplicate_groups.values())
            total_space = sum(dup['duplicate']['size'] for group in duplicate_groups.values() for dup in group['duplicates'])
            
            return {
                "success": True,
                "directory": str(directory),
                "files_scanned": len(file_hashes) + total_duplicates,
                "unique_files": len(file_hashes),
                "duplicate_groups": len(duplicate_groups),
                "total_duplicates": total_duplicates,
                "wasted_space": total_space,
                "duplicates": list(duplicate_groups.values()),
                "message": f"Found {total_duplicates} duplicate files wasting {self._format_size(total_space)}"
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def _calculate_file_hash(self, file_path: Path, chunk_size: int = 8192) -> str:
        """Calculate MD5 hash of a file"""
        hasher = hashlib.md5()
        
        with open(file_path, 'rb') as f:
            while chunk := f.read(chunk_size):
                hasher.update(chunk)
        
        return hasher.hexdigest()
    
    async def recent_files(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Find recently modified files"""
        directory = params.get('directory', '.')
        hours = params.get('hours', 24)
        limit = params.get('limit', 20)
        
        try:
            directory = Path(directory).expanduser().resolve()
            
            if not directory.exists():
                return {"success": False, "error": f"Directory not found: {directory}"}
            
            import time
            cutoff_time = time.time() - (hours * 3600)
            
            recent_files = []
            
            for root, dirs, files in os.walk(directory):
                for filename in files:
                    file_path = Path(root) / filename
                    
                    try:
                        mtime = file_path.stat().st_mtime
                        
                        if mtime > cutoff_time:
                            recent_files.append({
                                'name': filename,
                                'path': str(file_path),
                                'size': file_path.stat().st_size,
                                'modified': mtime,
                                'modified_human': time.ctime(mtime),
                                'hours_ago': (time.time() - mtime) / 3600
                            })
                            
                            if len(recent_files) >= limit:
                                break
                    
                    except (PermissionError, IOError):
                        continue
                
                if len(recent_files) >= limit:
                    break
            
            # Sort by modification time (newest first)
            recent_files.sort(key=lambda x: x['modified'], reverse=True)
            
            return {
                "success": True,
                "directory": str(directory),
                "hours": hours,
                "count": len(recent_files),
                "files": recent_files,
                "message": f"Found {len(recent_files)} files modified in the last {hours} hours"
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def _get_file_type(self, file_path: Path) -> str:
        """Get file type from extension"""
        suffix = file_path.suffix.lower()
        
        type_map = {
            '.txt': 'text',
            '.pdf': 'document',
            '.doc': 'document',
            '.docx': 'document',
            '.xls': 'spreadsheet',
            '.xlsx': 'spreadsheet',
            '.jpg': 'image',
            '.jpeg': 'image',
            '.png': 'image',
            '.gif': 'image',
            '.mp3': 'audio',
            '.wav': 'audio',
            '.mp4': 'video',
            '.avi': 'video',
            '.py': 'code',
            '.js': 'code',
            '.html': 'code',
            '.css': 'code',
            '.zip': 'archive',
            '.tar': 'archive',
            '.gz': 'archive'
        }
        
        return type_map.get(suffix, 'other')
    
    def _format_size(self, size_bytes: int) -> str:
        """Format file size in human-readable format"""
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.2f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.2f} PB"