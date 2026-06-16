"""
Chunking Module for Generative Documentation Assistant
=======================================================
Smart code chunking with AST-based parsing for Python, JavaScript, and Java.
Preserves semantic structure and maintains function/class boundaries.
"""

import ast
import re
import hashlib
from pathlib import Path
from typing import List, Optional, Dict, Any, Tuple
from dataclasses import dataclass
import logging

import sys
sys.path.append(str(Path(__file__).parent.parent))
from models.schemas import CodeChunk, FileInfo

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Default chunking configuration
DEFAULT_CHUNK_CONFIG = {
    "max_chunk_size": 800,
    "chunk_overlap": 80,
    "min_chunk_size": 40,
    "preserve_functions": True,
    "preserve_classes": True,
    "include_context": True
}


def generate_chunk_id(content: str, file_path: str, start_line: int) -> str:
    """Generate unique ID for a chunk."""
    unique_str = f"{file_path}:{start_line}:{content[:50]}"
    return hashlib.md5(unique_str.encode()).hexdigest()[:12]


class CodeChunker:
    """
    Smart code chunker that preserves semantic structure.
    
    Uses AST parsing to identify function and class boundaries,
    creating chunks that maintain code coherence.
    
    Attributes:
        config: Chunking configuration dictionary
        
    Example:
        >>> chunker = CodeChunker()
        >>> chunks = chunker.chunk_file("main.py", code_content)
        >>> for chunk in chunks:
        ...     print(f"{chunk.name}: {len(chunk.content)} chars")
    """
    
    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        Initialize the code chunker.
        
        Args:
            config: Optional configuration dictionary
        """
        self.config = {**DEFAULT_CHUNK_CONFIG, **(config or {})}
    
    def chunk_file(self, file_path: str, content: str, language: str) -> List[CodeChunk]:
        """
        Chunk a source file based on its language.
        
        Args:
            file_path: Path to the source file
            content: File content
            language: Programming language
            
        Returns:
            List of CodeChunk objects
        """
        if language == "python":
            return self._chunk_python(file_path, content)
        elif language in ["javascript", "typescript"]:
            return self._chunk_javascript(file_path, content)
        elif language == "java":
            return self._chunk_java(file_path, content)
        else:
            return self._chunk_generic(file_path, content, language)
    
    def chunk_files(self, files: List[FileInfo]) -> List[CodeChunk]:
        """
        Chunk multiple files.
        
        Args:
            files: List of FileInfo objects
            
        Returns:
            List of all CodeChunks
        """
        all_chunks = []
        
        for file_info in files:
            try:
                file_path = Path(file_info.absolute_path)
                # For notebooks, extract code cells instead of reading raw JSON
                if file_path.suffix.lower() == ".ipynb":
                    from backend.ingestion import extract_notebook_code
                    content = extract_notebook_code(file_path)
                else:
                    content = file_path.read_text(
                        encoding="utf-8", errors="ignore"
                    )
                chunks = self.chunk_file(
                    file_info.path,
                    content,
                    file_info.language
                )
                all_chunks.extend(chunks)
                logger.info(f"Chunked {file_info.path}: {len(chunks)} chunks")
                
            except Exception as e:
                logger.warning(f"Failed to chunk {file_info.path}: {e}")
        
        return all_chunks
    
    def _chunk_python(self, file_path: str, content: str) -> List[CodeChunk]:
        """
        Chunk Python code using AST parsing.
        
        Extracts:
        - Module-level docstring
        - Imports (grouped)
        - Functions with docstrings
        - Classes with methods
        """
        chunks = []
        lines = content.split('\n')
        
        try:
            tree = ast.parse(content)
        except SyntaxError as e:
            logger.warning(f"Syntax error in {file_path}: {e}")
            return self._chunk_generic(file_path, content, "python")
        
        # Extract module docstring
        if (ast.get_docstring(tree)):
            docstring = ast.get_docstring(tree)
            chunks.append(CodeChunk(
                id=generate_chunk_id(docstring, file_path, 1),
                content=f'"""{docstring}"""',
                file_path=file_path,
                start_line=1,
                end_line=docstring.count('\n') + 3,
                chunk_type="module_docstring",
                name="module_docstring",
                language="python",
                docstring=docstring
            ))
        
        # Extract imports
        imports = []
        import_start = None
        import_end = None
        
        for node in ast.walk(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                if import_start is None:
                    import_start = node.lineno
                import_end = node.lineno
                imports.append(ast.unparse(node) if hasattr(ast, 'unparse') 
                              else self._get_source_segment(lines, node.lineno, node.lineno))
        
        if imports:
            import_content = '\n'.join(imports)
            chunks.append(CodeChunk(
                id=generate_chunk_id(import_content, file_path, import_start),
                content=import_content,
                file_path=file_path,
                start_line=import_start,
                end_line=import_end,
                chunk_type="imports",
                name="imports",
                language="python"
            ))
        
        # Extract functions and classes
        for node in ast.iter_child_nodes(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                chunk = self._extract_python_function(node, file_path, lines)
                if chunk:
                    chunks.append(chunk)
                    
            elif isinstance(node, ast.ClassDef):
                # Add class chunk
                class_chunk = self._extract_python_class(node, file_path, lines)
                if class_chunk:
                    chunks.append(class_chunk)
                
                # Add method chunks
                for item in node.body:
                    if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        method_chunk = self._extract_python_function(
                            item, file_path, lines,
                            class_name=node.name
                        )
                        if method_chunk:
                            chunks.append(method_chunk)
        
        return chunks
    
    def _extract_python_function(
        self, 
        node: ast.FunctionDef, 
        file_path: str, 
        lines: List[str],
        class_name: Optional[str] = None
    ) -> Optional[CodeChunk]:
        """Extract a Python function as a chunk."""
        start_line = node.lineno
        end_line = node.end_lineno or start_line
        
        # Get function source
        func_lines = lines[start_line - 1:end_line]
        content = '\n'.join(func_lines)
        
        # Check minimum size
        if len(content) < self.config["min_chunk_size"]:
            return None
        
        # Split if too large
        if len(content) > self.config["max_chunk_size"]:
            content = content[:self.config["max_chunk_size"]]
        
        # Get docstring
        docstring = ast.get_docstring(node)
        
        # Build name
        name = f"{class_name}.{node.name}" if class_name else node.name
        
        return CodeChunk(
            id=generate_chunk_id(content, file_path, start_line),
            content=content,
            file_path=file_path,
            start_line=start_line,
            end_line=end_line,
            chunk_type="method" if class_name else "function",
            name=name,
            language="python",
            docstring=docstring,
            metadata={
                "args": [arg.arg for arg in node.args.args],
                "decorators": [self._get_decorator_name(d) for d in node.decorator_list],
                "is_async": isinstance(node, ast.AsyncFunctionDef)
            }
        )
    
    def _extract_python_class(
        self, 
        node: ast.ClassDef, 
        file_path: str, 
        lines: List[str]
    ) -> Optional[CodeChunk]:
        """Extract a Python class definition as a chunk."""
        start_line = node.lineno
        
        # Find end of class definition (before first method or end of class)
        end_line = start_line
        for item in node.body:
            if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                end_line = item.lineno - 1
                break
        else:
            end_line = node.end_lineno or start_line
        
        # Get class header and docstring
        class_lines = lines[start_line - 1:min(end_line, start_line + 20)]
        content = '\n'.join(class_lines)
        
        docstring = ast.get_docstring(node)
        
        # Get base classes
        bases = []
        for base in node.bases:
            if isinstance(base, ast.Name):
                bases.append(base.id)
            elif isinstance(base, ast.Attribute):
                bases.append(f"{base.value.id if hasattr(base.value, 'id') else ''}.{base.attr}")
        
        return CodeChunk(
            id=generate_chunk_id(content, file_path, start_line),
            content=content,
            file_path=file_path,
            start_line=start_line,
            end_line=end_line,
            chunk_type="class",
            name=node.name,
            language="python",
            docstring=docstring,
            metadata={
                "bases": bases,
                "decorators": [self._get_decorator_name(d) for d in node.decorator_list],
                "methods": [
                    item.name for item in node.body 
                    if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))
                ]
            }
        )
    
    def _get_decorator_name(self, decorator) -> str:
        """Get decorator name from AST node."""
        if isinstance(decorator, ast.Name):
            return decorator.id
        elif isinstance(decorator, ast.Attribute):
            return decorator.attr
        elif isinstance(decorator, ast.Call):
            return self._get_decorator_name(decorator.func)
        return "unknown"
    
    def _get_source_segment(self, lines: List[str], start: int, end: int) -> str:
        """Get source code segment by line numbers."""
        return '\n'.join(lines[start - 1:end])
    
    def _chunk_javascript(self, file_path: str, content: str) -> List[CodeChunk]:
        """
        Chunk JavaScript/TypeScript code using regex patterns.
        
        Extracts:
        - Imports
        - Functions (regular, arrow, async)
        - Classes with methods
        - Exports
        """
        chunks = []
        lines = content.split('\n')
        
        # Extract imports
        import_pattern = r'^(import\s+.*?(?:from\s+[\'"][^\'"]+[\'"])?;?)\s*$'
        imports = []
        import_lines = []
        
        for i, line in enumerate(lines):
            if re.match(import_pattern, line.strip(), re.MULTILINE):
                imports.append(line.strip())
                import_lines.append(i + 1)
        
        if imports:
            chunks.append(CodeChunk(
                id=generate_chunk_id('\n'.join(imports), file_path, import_lines[0]),
                content='\n'.join(imports),
                file_path=file_path,
                start_line=import_lines[0],
                end_line=import_lines[-1],
                chunk_type="imports",
                name="imports",
                language="javascript"
            ))
        
        # Function patterns
        patterns = [
            # Regular function
            (r'((?:async\s+)?function\s+(\w+)\s*\([^)]*\)\s*\{)', 'function'),
            # Arrow function assigned to const/let/var
            (r'((?:export\s+)?(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s+)?\([^)]*\)\s*=>)', 'function'),
            # Class definition
            (r'((?:export\s+)?class\s+(\w+)(?:\s+extends\s+\w+)?\s*\{)', 'class'),
        ]
        
        for pattern, chunk_type in patterns:
            for match in re.finditer(pattern, content, re.MULTILINE):
                name = match.group(2)
                start_pos = match.start()
                start_line = content[:start_pos].count('\n') + 1
                
                # Find matching closing brace
                end_pos = self._find_matching_brace(content, match.end() - 1)
                end_line = content[:end_pos].count('\n') + 1
                
                chunk_content = content[match.start():end_pos + 1]
                
                # Limit size
                if len(chunk_content) > self.config["max_chunk_size"]:
                    chunk_content = chunk_content[:self.config["max_chunk_size"]]
                
                if len(chunk_content) >= self.config["min_chunk_size"]:
                    chunks.append(CodeChunk(
                        id=generate_chunk_id(chunk_content, file_path, start_line),
                        content=chunk_content,
                        file_path=file_path,
                        start_line=start_line,
                        end_line=end_line,
                        chunk_type=chunk_type,
                        name=name,
                        language="javascript"
                    ))
        
        return chunks
    
    def _chunk_java(self, file_path: str, content: str) -> List[CodeChunk]:
        """
        Chunk Java code using regex patterns.
        
        Extracts:
        - Package declaration
        - Imports
        - Classes
        - Methods
        """
        chunks = []
        lines = content.split('\n')
        
        # Extract package
        package_match = re.search(r'^package\s+([\w.]+);', content, re.MULTILINE)
        if package_match:
            chunks.append(CodeChunk(
                id=generate_chunk_id(package_match.group(0), file_path, 1),
                content=package_match.group(0),
                file_path=file_path,
                start_line=1,
                end_line=1,
                chunk_type="package",
                name="package",
                language="java"
            ))
        
        # Extract imports
        imports = re.findall(r'^import\s+[\w.*]+;', content, re.MULTILINE)
        if imports:
            import_content = '\n'.join(imports)
            chunks.append(CodeChunk(
                id=generate_chunk_id(import_content, file_path, 2),
                content=import_content,
                file_path=file_path,
                start_line=2,
                end_line=len(imports) + 1,
                chunk_type="imports",
                name="imports",
                language="java"
            ))
        
        # Extract classes
        class_pattern = r'((?:public|private|protected)?\s*(?:abstract)?\s*class\s+(\w+)(?:\s+extends\s+\w+)?(?:\s+implements\s+[\w,\s]+)?\s*\{)'
        for match in re.finditer(class_pattern, content):
            class_name = match.group(2)
            start_pos = match.start()
            start_line = content[:start_pos].count('\n') + 1
            
            end_pos = self._find_matching_brace(content, match.end() - 1)
            end_line = content[:end_pos].count('\n') + 1
            
            chunk_content = content[match.start():end_pos + 1]
            
            if len(chunk_content) > self.config["max_chunk_size"]:
                chunk_content = chunk_content[:self.config["max_chunk_size"]]
            
            chunks.append(CodeChunk(
                id=generate_chunk_id(chunk_content, file_path, start_line),
                content=chunk_content,
                file_path=file_path,
                start_line=start_line,
                end_line=end_line,
                chunk_type="class",
                name=class_name,
                language="java"
            ))
        
        # Extract methods
        method_pattern = r'((?:public|private|protected)?\s*(?:static)?\s*(?:final)?\s*(?:\w+(?:<[^>]+>)?)\s+(\w+)\s*\([^)]*\)\s*(?:throws\s+[\w,\s]+)?\s*\{)'
        for match in re.finditer(method_pattern, content):
            method_name = match.group(2)
            
            # Skip constructors (same name as class)
            if method_name in [c.name for c in chunks if c.chunk_type == "class"]:
                continue
            
            start_pos = match.start()
            start_line = content[:start_pos].count('\n') + 1
            
            end_pos = self._find_matching_brace(content, match.end() - 1)
            end_line = content[:end_pos].count('\n') + 1
            
            chunk_content = content[match.start():end_pos + 1]
            
            if len(chunk_content) >= self.config["min_chunk_size"]:
                chunks.append(CodeChunk(
                    id=generate_chunk_id(chunk_content, file_path, start_line),
                    content=chunk_content,
                    file_path=file_path,
                    start_line=start_line,
                    end_line=end_line,
                    chunk_type="method",
                    name=method_name,
                    language="java"
                ))
        
        return chunks
    
    def _chunk_generic(self, file_path: str, content: str, language: str) -> List[CodeChunk]:
        """
        Generic chunking for unsupported languages.
        Uses sliding window with overlap.
        """
        chunks = []
        lines = content.split('\n')
        
        max_size = self.config["max_chunk_size"]
        overlap = self.config["chunk_overlap"]
        
        current_chunk = []
        current_size = 0
        start_line = 1
        
        for i, line in enumerate(lines):
            line_size = len(line) + 1  # +1 for newline
            
            if current_size + line_size > max_size and current_chunk:
                # Create chunk
                chunk_content = '\n'.join(current_chunk)
                chunks.append(CodeChunk(
                    id=generate_chunk_id(chunk_content, file_path, start_line),
                    content=chunk_content,
                    file_path=file_path,
                    start_line=start_line,
                    end_line=start_line + len(current_chunk) - 1,
                    chunk_type="code",
                    name=f"chunk_{len(chunks) + 1}",
                    language=language
                ))
                
                # Keep overlap
                overlap_lines = min(len(current_chunk), overlap // 50)
                current_chunk = current_chunk[-overlap_lines:] if overlap_lines > 0 else []
                current_size = sum(len(l) + 1 for l in current_chunk)
                start_line = i + 1 - len(current_chunk)
            
            current_chunk.append(line)
            current_size += line_size
        
        # Last chunk
        if current_chunk:
            chunk_content = '\n'.join(current_chunk)
            if len(chunk_content) >= self.config["min_chunk_size"]:
                chunks.append(CodeChunk(
                    id=generate_chunk_id(chunk_content, file_path, start_line),
                    content=chunk_content,
                    file_path=file_path,
                    start_line=start_line,
                    end_line=len(lines),
                    chunk_type="code",
                    name=f"chunk_{len(chunks) + 1}",
                    language=language
                ))
        
        return chunks
    
    def _find_matching_brace(self, content: str, start: int) -> int:
        """Find the matching closing brace for an opening brace."""
        if start >= len(content) or content[start] != '{':
            return start
        
        count = 1
        i = start + 1
        in_string = False
        string_char = None
        
        while i < len(content) and count > 0:
            char = content[i]
            
            # Handle strings
            if char in '"\'`' and (i == 0 or content[i-1] != '\\'):
                if not in_string:
                    in_string = True
                    string_char = char
                elif char == string_char:
                    in_string = False
            
            # Count braces only outside strings
            if not in_string:
                if char == '{':
                    count += 1
                elif char == '}':
                    count -= 1
            
            i += 1
        
        return i - 1


if __name__ == "__main__":
    # Test chunking
    chunker = CodeChunker()
    
    test_python = '''
"""
Test module docstring.
"""

import os
from typing import List

def hello(name: str) -> str:
    """Say hello to someone."""
    return f"Hello, {name}!"

class Greeter:
    """A greeting class."""
    
    def __init__(self, prefix: str = "Hello"):
        self.prefix = prefix
    
    def greet(self, name: str) -> str:
        """Greet someone."""
        return f"{self.prefix}, {name}!"
'''
    
    chunks = chunker.chunk_file("test.py", test_python, "python")
    
    print(f"Found {len(chunks)} chunks:\n")
    for chunk in chunks:
        print(f"[{chunk.chunk_type}] {chunk.name} (lines {chunk.start_line}-{chunk.end_line})")
        print(f"  Content preview: {chunk.content[:50]}...")
        print()
