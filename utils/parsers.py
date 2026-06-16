"""
Parsers Module for Generative Documentation Assistant
======================================================
Language-specific code parsers for Python, JavaScript, and Java.
"""

import ast
import re
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from abc import ABC, abstractmethod
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class BaseParser(ABC):
    """Abstract base class for language parsers."""
    
    @abstractmethod
    def parse(self, content: str) -> Dict[str, Any]:
        """Parse code and extract structure."""
        pass
    
    @abstractmethod
    def extract_functions(self, content: str) -> List[Dict[str, Any]]:
        """Extract function definitions."""
        pass
    
    @abstractmethod
    def extract_classes(self, content: str) -> List[Dict[str, Any]]:
        """Extract class definitions."""
        pass


class PythonParser(BaseParser):
    """Parser for Python source code using AST."""
    
    def parse(self, content: str) -> Dict[str, Any]:
        """Parse Python code and extract structure."""
        result = {'functions': [], 'classes': [], 'imports': [], 'docstring': None}
        
        try:
            tree = ast.parse(content)
            result['docstring'] = ast.get_docstring(tree)
            result['functions'] = self.extract_functions(content)
            result['classes'] = self.extract_classes(content)
            result['imports'] = self._extract_imports(tree)
        except SyntaxError as e:
            logger.warning(f"Python parse error: {e}")
        
        return result
    
    def extract_functions(self, content: str) -> List[Dict[str, Any]]:
        """Extract Python function definitions."""
        functions = []
        try:
            tree = ast.parse(content)
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    functions.append({
                        'name': node.name,
                        'args': [arg.arg for arg in node.args.args],
                        'docstring': ast.get_docstring(node),
                        'lineno': node.lineno,
                        'is_async': isinstance(node, ast.AsyncFunctionDef),
                        'decorators': [self._get_decorator_name(d) for d in node.decorator_list]
                    })
        except SyntaxError:
            pass
        return functions
    
    def extract_classes(self, content: str) -> List[Dict[str, Any]]:
        """Extract Python class definitions."""
        classes = []
        try:
            tree = ast.parse(content)
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    methods = [n.name for n in node.body 
                              if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
                    classes.append({
                        'name': node.name,
                        'bases': [self._get_base_name(b) for b in node.bases],
                        'methods': methods,
                        'docstring': ast.get_docstring(node),
                        'lineno': node.lineno
                    })
        except SyntaxError:
            pass
        return classes
    
    def _extract_imports(self, tree: ast.Module) -> List[str]:
        imports = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imports.extend(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                imports.append(node.module or '')
        return imports
    
    def _get_decorator_name(self, node) -> str:
        if isinstance(node, ast.Name):
            return node.id
        elif isinstance(node, ast.Attribute):
            return node.attr
        return "decorator"
    
    def _get_base_name(self, node) -> str:
        if isinstance(node, ast.Name):
            return node.id
        elif isinstance(node, ast.Attribute):
            return node.attr
        return "base"


class JavaScriptParser(BaseParser):
    """Parser for JavaScript source code using regex patterns."""
    
    def parse(self, content: str) -> Dict[str, Any]:
        return {
            'functions': self.extract_functions(content),
            'classes': self.extract_classes(content),
            'imports': self._extract_imports(content)
        }
    
    def extract_functions(self, content: str) -> List[Dict[str, Any]]:
        functions = []
        patterns = [
            (r'function\s+(\w+)\s*\(([^)]*)\)', 'function'),
            (r'(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s*)?\(([^)]*)\)\s*=>', 'arrow'),
            (r'(\w+)\s*:\s*(?:async\s*)?\(([^)]*)\)\s*(?:=>|\{)', 'method')
        ]
        
        for pattern, func_type in patterns:
            for match in re.finditer(pattern, content):
                functions.append({
                    'name': match.group(1),
                    'args': [a.strip() for a in match.group(2).split(',') if a.strip()],
                    'type': func_type,
                    'position': match.start()
                })
        return functions
    
    def extract_classes(self, content: str) -> List[Dict[str, Any]]:
        classes = []
        pattern = r'class\s+(\w+)(?:\s+extends\s+(\w+))?\s*\{'
        
        for match in re.finditer(pattern, content):
            classes.append({
                'name': match.group(1),
                'extends': match.group(2),
                'position': match.start()
            })
        return classes
    
    def _extract_imports(self, content: str) -> List[str]:
        imports = re.findall(r'import\s+.*?from\s+[\'"]([^\'"]+)[\'"]', content)
        imports.extend(re.findall(r'require\s*\(\s*[\'"]([^\'"]+)[\'"]\s*\)', content))
        return imports


class JavaParser(BaseParser):
    """Parser for Java source code using regex patterns."""
    
    def parse(self, content: str) -> Dict[str, Any]:
        return {
            'package': self._extract_package(content),
            'functions': self.extract_functions(content),
            'classes': self.extract_classes(content),
            'imports': self._extract_imports(content)
        }
    
    def extract_functions(self, content: str) -> List[Dict[str, Any]]:
        functions = []
        pattern = r'(?:public|private|protected)?\s*(?:static)?\s*(\w+)\s+(\w+)\s*\(([^)]*)\)\s*(?:throws\s+[\w,\s]+)?\s*\{'
        
        for match in re.finditer(pattern, content):
            functions.append({
                'return_type': match.group(1),
                'name': match.group(2),
                'args': [a.strip() for a in match.group(3).split(',') if a.strip()],
                'position': match.start()
            })
        return functions
    
    def extract_classes(self, content: str) -> List[Dict[str, Any]]:
        classes = []
        pattern = r'(?:public|private)?\s*(?:abstract)?\s*class\s+(\w+)(?:\s+extends\s+(\w+))?(?:\s+implements\s+([\w,\s]+))?\s*\{'
        
        for match in re.finditer(pattern, content):
            classes.append({
                'name': match.group(1),
                'extends': match.group(2),
                'implements': [i.strip() for i in (match.group(3) or '').split(',') if i.strip()],
                'position': match.start()
            })
        return classes
    
    def _extract_package(self, content: str) -> Optional[str]:
        match = re.search(r'package\s+([\w.]+);', content)
        return match.group(1) if match else None
    
    def _extract_imports(self, content: str) -> List[str]:
        return re.findall(r'import\s+([\w.*]+);', content)


def get_parser(language: str) -> BaseParser:
    """Get appropriate parser for language."""
    parsers = {
        'python': PythonParser,
        'javascript': JavaScriptParser,
        'typescript': JavaScriptParser,
        'java': JavaParser
    }
    parser_class = parsers.get(language.lower(), PythonParser)
    return parser_class()
