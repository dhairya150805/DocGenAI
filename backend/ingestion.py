"""
Ingestion Module for Generative Documentation Assistant
========================================================
Handles parsing of GitHub repositories and local project folders.
Supports Python, JavaScript, and Java codebases.
"""

import os
import shutil
import hashlib
import tempfile
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict, Tuple
from dataclasses import dataclass
import logging

try:
    from git import Repo
    GIT_AVAILABLE = True
except ImportError:
    GIT_AVAILABLE = False
    
import sys
sys.path.append(str(Path(__file__).parent.parent))
from models.schemas import FileInfo, ProjectMetadata

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Supported file extensions
SUPPORTED_EXTENSIONS = {
    ".py": "python",
    ".js": "javascript",
    ".jsx": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".java": "java",
    ".ipynb": "python",
}

# Directories to ignore
IGNORE_DIRS = {
    "__pycache__", ".git", "node_modules", ".venv", "venv",
    "env", ".env", "dist", "build", ".idea", ".vscode",
    "target", ".gradle", "bin", "obj", ".pytest_cache"
}

# Files to ignore
IGNORE_FILES = {
    ".gitignore", ".env", "package-lock.json", "yarn.lock",
    "poetry.lock", "Pipfile.lock"
}


def calculate_file_hash(content: str) -> str:
    """
    Calculate MD5 hash of file content for change detection.
    
    Args:
        content: File content as string
        
    Returns:
        MD5 hash string
    """
    return hashlib.md5(content.encode()).hexdigest()


def detect_language(file_path: str) -> Optional[str]:
    """
    Detect programming language from file extension.
    
    Args:
        file_path: Path to the file
        
    Returns:
        Language name or None if not supported
    """
    ext = Path(file_path).suffix.lower()
    return SUPPORTED_EXTENSIONS.get(ext)


def extract_notebook_code(file_path: Path) -> str:
    """
    Extract Python source code from a Jupyter Notebook (.ipynb) file.

    Reads code cells and joins them with comment separators.

    Args:
        file_path: Path to the .ipynb file

    Returns:
        Concatenated Python source code from all code cells
    """
    import json

    try:
        raw = file_path.read_text(encoding="utf-8", errors="ignore")
        nb = json.loads(raw)
    except (json.JSONDecodeError, KeyError) as e:
        logger.warning(f"Failed to parse notebook {file_path}: {e}")
        return ""

    cells = nb.get("cells", [])
    parts = []
    for idx, cell in enumerate(cells, 1):
        if cell.get("cell_type") != "code":
            continue
        source = cell.get("source", [])
        if isinstance(source, list):
            source = "".join(source)
        source = source.strip()
        if source:
            parts.append(f"# --- Notebook Cell {idx} ---")
            parts.append(source)
    return "\n\n".join(parts)


def count_lines(content: str) -> int:
    """Count non-empty lines in content."""
    return len([line for line in content.split('\n') if line.strip()])


class GitHubIngester:
    """
    Ingests code from GitHub repositories.
    
    Clones the repository to a temporary directory and parses source files.
    
    Attributes:
        repo_url: GitHub repository URL
        temp_dir: Temporary directory for cloned repo
        branch: Branch to clone
    
    Example:
        >>> ingester = GitHubIngester("https://github.com/user/repo")
        >>> metadata = ingester.ingest()
        >>> print(f"Found {metadata.total_files} files")
    """
    
    def __init__(self, repo_url: str, branch: str = "main"):
        """
        Initialize GitHub ingester.
        
        Args:
            repo_url: GitHub repository URL
            branch: Branch to clone (default: main)
        """
        self.repo_url = repo_url
        self.branch = branch
        self.temp_dir: Optional[Path] = None
        self.repo: Optional[Repo] = None
        
    def _extract_repo_name(self) -> str:
        """Extract repository name from URL."""
        # Handle both HTTPS and SSH URLs
        url = self.repo_url.rstrip("/").rstrip(".git")
        return url.split("/")[-1]
    
    def clone(self) -> Path:
        """
        Clone the repository to a temporary directory.
        
        Returns:
            Path to cloned repository
            
        Raises:
            ImportError: If GitPython is not installed
            Exception: If cloning fails
        """
        if not GIT_AVAILABLE:
            raise ImportError(
                "GitPython is required for GitHub ingestion. "
                "Install with: pip install GitPython"
            )
        
        # Create temporary directory
        self.temp_dir = Path(tempfile.mkdtemp(prefix="doc_assistant_"))
        
        logger.info(f"Cloning {self.repo_url} to {self.temp_dir}")
        
        try:
            self.repo = Repo.clone_from(
                self.repo_url,
                self.temp_dir,
                branch=self.branch,
                depth=1,  # Shallow clone for efficiency
                env={"GIT_SSL_NO_VERIFY": "1"},
            )
            logger.info("Clone successful")
            return self.temp_dir
            
        except Exception as e:
            logger.error(f"Failed to clone repository: {e}")
            self.cleanup()
            raise
    
    def ingest(self) -> ProjectMetadata:
        """
        Clone and parse the GitHub repository.
        
        Returns:
            ProjectMetadata: Metadata about the project
        """
        # Clone the repository
        repo_path = self.clone()
        
        # Use LocalFolderIngester to parse the cloned repo
        local_ingester = LocalFolderIngester(str(repo_path))
        metadata = local_ingester.ingest()
        
        # Update metadata with GitHub-specific info
        metadata.name = self._extract_repo_name()
        metadata.source = "github"
        
        return metadata
    
    def cleanup(self):
        """Remove temporary directory."""
        if self.temp_dir and self.temp_dir.exists():
            shutil.rmtree(self.temp_dir, ignore_errors=True)
            logger.info("Cleaned up temporary directory")
    
    def get_path(self) -> Optional[Path]:
        """Get path to cloned repository."""
        return self.temp_dir


class LocalFolderIngester:
    """
    Ingests code from a local project folder.
    
    Scans the directory for supported source files and extracts metadata.
    
    Attributes:
        folder_path: Path to the project folder
        
    Example:
        >>> ingester = LocalFolderIngester("./my_project")
        >>> metadata = ingester.ingest()
        >>> for file in metadata.files:
        ...     print(f"{file.path}: {file.language}")
    """
    
    def __init__(self, folder_path: str):
        """
        Initialize local folder ingester.
        
        Args:
            folder_path: Path to the project folder
        """
        self.folder_path = Path(folder_path).resolve()
        
        if not self.folder_path.exists():
            raise FileNotFoundError(f"Folder not found: {folder_path}")
        if not self.folder_path.is_dir():
            raise ValueError(f"Not a directory: {folder_path}")
    
    def _should_ignore(self, path: Path) -> bool:
        """Check if path should be ignored."""
        # Check directory names
        for part in path.parts:
            if part in IGNORE_DIRS:
                return True
        
        # Check file names
        if path.is_file() and path.name in IGNORE_FILES:
            return True
            
        return False
    
    def _scan_files(self) -> List[Path]:
        """
        Scan folder for supported source files.
        
        Returns:
            List of file paths
        """
        files = []
        
        for path in self.folder_path.rglob("*"):
            # Skip ignored paths
            if self._should_ignore(path):
                continue
                
            # Check if it's a supported file
            if path.is_file() and detect_language(str(path)):
                files.append(path)
        
        logger.info(f"Found {len(files)} source files")
        return files
    
    def _parse_file(self, file_path: Path) -> FileInfo:
        """
        Parse a single file and extract metadata.
        
        Args:
            file_path: Path to the file
            
        Returns:
            FileInfo object with metadata
        """
        language = detect_language(str(file_path))
        
        # For notebooks, extract code cells as Python source
        is_notebook = file_path.suffix.lower() == ".ipynb"
        if is_notebook:
            content = extract_notebook_code(file_path)
        else:
            content = file_path.read_text(encoding="utf-8", errors="ignore")
        stat = file_path.stat()
        
        # Extract basic info
        file_info = FileInfo(
            path=str(file_path.relative_to(self.folder_path)),
            absolute_path=str(file_path),
            language=language,
            size_bytes=stat.st_size,
            last_modified=datetime.fromtimestamp(stat.st_mtime),
            hash=calculate_file_hash(content),
            functions=[],
            classes=[],
            imports=[]
        )
        
        # Extract functions, classes, and imports based on language
        if language == "python":
            file_info.functions, file_info.classes, file_info.imports = \
                self._extract_python_elements(content)
        elif language in ["javascript", "typescript"]:
            file_info.functions, file_info.classes, file_info.imports = \
                self._extract_js_elements(content)
        elif language == "java":
            file_info.functions, file_info.classes, file_info.imports = \
                self._extract_java_elements(content)
        
        return file_info
    
    def _extract_python_elements(self, content: str) -> Tuple[List[str], List[str], List[str]]:
        """Extract Python functions, classes, and imports."""
        import ast
        
        functions = []
        classes = []
        imports = []
        
        try:
            tree = ast.parse(content)
            
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    functions.append(node.name)
                elif isinstance(node, ast.AsyncFunctionDef):
                    functions.append(node.name)
                elif isinstance(node, ast.ClassDef):
                    classes.append(node.name)
                elif isinstance(node, ast.Import):
                    for alias in node.names:
                        imports.append(alias.name)
                elif isinstance(node, ast.ImportFrom):
                    module = node.module or ""
                    imports.append(module)
                    
        except SyntaxError:
            logger.warning("Failed to parse Python file")
            
        return functions, classes, imports
    
    def _extract_js_elements(self, content: str) -> Tuple[List[str], List[str], List[str]]:
        """Extract JavaScript/TypeScript functions, classes, and imports."""
        import re
        
        functions = []
        classes = []
        imports = []
        
        # Function patterns
        func_patterns = [
            r'function\s+(\w+)\s*\(',
            r'const\s+(\w+)\s*=\s*(?:async\s*)?\(',
            r'(\w+)\s*:\s*(?:async\s*)?\([^)]*\)\s*(?:=>|{)',
        ]
        
        for pattern in func_patterns:
            functions.extend(re.findall(pattern, content))
        
        # Class pattern
        classes = re.findall(r'class\s+(\w+)', content)
        
        # Import pattern
        imports = re.findall(r'import\s+.*?from\s+[\'"]([^\'"]+)[\'"]', content)
        imports.extend(re.findall(r'require\s*\(\s*[\'"]([^\'"]+)[\'"]\s*\)', content))
        
        return list(set(functions)), list(set(classes)), list(set(imports))
    
    def _extract_java_elements(self, content: str) -> Tuple[List[str], List[str], List[str]]:
        """Extract Java functions, classes, and imports."""
        import re
        
        functions = []
        classes = []
        imports = []
        
        # Class pattern
        classes = re.findall(r'class\s+(\w+)', content)
        
        # Method pattern (simplified)
        method_pattern = r'(?:public|private|protected)?\s*(?:static)?\s*\w+\s+(\w+)\s*\('
        functions = re.findall(method_pattern, content)
        
        # Import pattern
        imports = re.findall(r'import\s+([\w.]+);', content)
        
        return functions, classes, imports
    
    def ingest(self) -> ProjectMetadata:
        """Parse the local folder and extract project metadata."""
        logger.info(f"Ingesting folder: {self.folder_path}")
        
        files = self._scan_files()
        file_infos = []
        languages: Dict[str, int] = {}
        language_lines: Dict[str, int] = {}
        total_lines = 0
        
        for file_path in files:
            try:
                file_info = self._parse_file(file_path)

                # Count lines for this file
                if file_path.suffix.lower() == ".ipynb":
                    code_content = extract_notebook_code(file_path)
                else:
                    code_content = file_path.read_text(encoding="utf-8", errors="ignore")
                lc = count_lines(code_content)
                file_info.line_count = lc
                total_lines += lc

                file_infos.append(file_info)
                
                lang = file_info.language
                languages[lang] = languages.get(lang, 0) + 1
                language_lines[lang] = language_lines.get(lang, 0) + lc
                
            except Exception as e:
                logger.warning(f"Failed to parse {file_path}: {e}")
        
        metadata = ProjectMetadata(
            name=self.folder_path.name,
            root_path=str(self.folder_path),
            source="local",
            total_files=len(file_infos),
            total_lines=total_lines,
            languages=languages,
            language_lines=language_lines,
            files=file_infos,
            last_indexed=datetime.now()
        )
        
        logger.info(
            f"Ingestion complete: {metadata.total_files} files, "
            f"{metadata.total_lines} lines"
        )
        
        return metadata
    
    def get_changed_files(self, previous_metadata: ProjectMetadata) -> List[FileInfo]:
        """
        Detect files that have changed since last indexing.
        
        Args:
            previous_metadata: Previous project metadata
            
        Returns:
            List of changed files
        """
        current_metadata = self.ingest()
        changed = []
        
        # Create hash lookup from previous metadata
        previous_hashes = {
            f.path: f.hash for f in previous_metadata.files
        }
        
        for file_info in current_metadata.files:
            prev_hash = previous_hashes.get(file_info.path)
            
            # New file or changed content
            if prev_hash is None or prev_hash != file_info.hash:
                changed.append(file_info)
        
        logger.info(f"Detected {len(changed)} changed files")
        return changed


# Convenience function
def ingest_project(source: str) -> ProjectMetadata:
    """
    Ingest a project from either GitHub URL or local path.
    
    Args:
        source: GitHub URL or local folder path
        
    Returns:
        ProjectMetadata object
        
    Example:
        >>> metadata = ingest_project("https://github.com/user/repo")
        >>> metadata = ingest_project("./my_project")
    """
    if source.startswith(("http://", "https://", "git@")):
        ingester = GitHubIngester(source)
        return ingester.ingest()
    else:
        ingester = LocalFolderIngester(source)
        return ingester.ingest()


if __name__ == "__main__":
    # Test with current directory
    import sys
    
    if len(sys.argv) > 1:
        source = sys.argv[1]
    else:
        source = "."
    
    metadata = ingest_project(source)
    print(f"\nProject: {metadata.name}")
    print(f"Files: {metadata.total_files}")
    print(f"Lines: {metadata.total_lines}")
    print(f"Languages: {metadata.languages}")
