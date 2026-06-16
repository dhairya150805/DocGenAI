"""
File Utilities Module for Generative Documentation Assistant
=============================================================
File operation utilities and helpers.
"""

import os
import hashlib
import shutil
from pathlib import Path
from typing import List, Optional, Dict, Any
from datetime import datetime
import json
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class FileUtils:
    """Utility class for file operations."""
    
    @staticmethod
    def read_file(path: str, encoding: str = 'utf-8') -> str:
        """Read file content safely."""
        try:
            return Path(path).read_text(encoding=encoding, errors='ignore')
        except Exception as e:
            logger.error(f"Error reading {path}: {e}")
            return ""
    
    @staticmethod
    def write_file(path: str, content: str, encoding: str = 'utf-8') -> bool:
        """Write content to file."""
        try:
            Path(path).parent.mkdir(parents=True, exist_ok=True)
            Path(path).write_text(content, encoding=encoding)
            return True
        except Exception as e:
            logger.error(f"Error writing {path}: {e}")
            return False
    
    @staticmethod
    def get_file_hash(path: str) -> str:
        """Calculate MD5 hash of file content."""
        try:
            content = Path(path).read_bytes()
            return hashlib.md5(content).hexdigest()
        except Exception:
            return ""
    
    @staticmethod
    def get_file_info(path: str) -> Dict[str, Any]:
        """Get file metadata."""
        p = Path(path)
        if not p.exists():
            return {}
        
        stat = p.stat()
        return {
            'name': p.name,
            'path': str(p),
            'size': stat.st_size,
            'modified': datetime.fromtimestamp(stat.st_mtime).isoformat(),
            'extension': p.suffix,
            'is_file': p.is_file()
        }
    
    @staticmethod
    def find_files(directory: str, extensions: List[str], exclude_dirs: Optional[List[str]] = None) -> List[str]:
        """Find files with given extensions."""
        exclude_dirs = set(exclude_dirs or ['__pycache__', 'node_modules', '.git', 'venv', '.venv'])
        files = []
        
        for path in Path(directory).rglob('*'):
            if any(part in exclude_dirs for part in path.parts):
                continue
            if path.is_file() and path.suffix in extensions:
                files.append(str(path))
        
        return files
    
    @staticmethod
    def save_json(path: str, data: Any) -> bool:
        """Save data as JSON."""
        try:
            Path(path).parent.mkdir(parents=True, exist_ok=True)
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, default=str)
            return True
        except Exception as e:
            logger.error(f"Error saving JSON to {path}: {e}")
            return False
    
    @staticmethod
    def load_json(path: str) -> Optional[Any]:
        """Load JSON data."""
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Error loading JSON from {path}: {e}")
            return None
    
    @staticmethod
    def copy_file(src: str, dest: str) -> bool:
        """Copy file to destination."""
        try:
            Path(dest).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dest)
            return True
        except Exception as e:
            logger.error(f"Error copying {src} to {dest}: {e}")
            return False
    
    @staticmethod
    def ensure_directory(path: str) -> bool:
        """Ensure directory exists."""
        try:
            Path(path).mkdir(parents=True, exist_ok=True)
            return True
        except Exception as e:
            logger.error(f"Error creating directory {path}: {e}")
            return False
    
    @staticmethod
    def get_relative_path(path: str, base: str) -> str:
        """Get path relative to base."""
        try:
            return str(Path(path).relative_to(base))
        except ValueError:
            return path
    
    @staticmethod
    def cleanup_directory(path: str, keep_patterns: Optional[List[str]] = None) -> int:
        """Clean up directory, optionally keeping files matching patterns."""
        removed = 0
        keep_patterns = keep_patterns or []
        
        for item in Path(path).iterdir():
            should_keep = any(pattern in item.name for pattern in keep_patterns)
            if not should_keep:
                if item.is_file():
                    item.unlink()
                    removed += 1
                elif item.is_dir():
                    shutil.rmtree(item)
                    removed += 1
        
        return removed
