"""Data Models for DocGen AI"""

from datetime import datetime
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field
from enum import Enum


class DocumentationLevel(str, Enum):
    BEGINNER = "Beginner"
    DEVELOPER = "Developer"
    ARCHITECT = "Architect"


class CodeChunk(BaseModel):
    id: str = Field(..., description="Unique chunk identifier")
    content: str = Field(..., description="Code content")
    file_path: str = Field(..., description="Source file path")
    start_line: int = Field(..., description="Starting line number")
    end_line: int = Field(..., description="Ending line number")
    chunk_type: str = Field(default="code")
    name: Optional[str] = Field(default=None)
    language: str = Field(..., description="Programming language")
    docstring: Optional[str] = Field(default=None)
    embedding: Optional[List[float]] = Field(default=None)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class FileInfo(BaseModel):
    path: str = Field(..., description="Relative file path")
    absolute_path: str = Field(..., description="Absolute file path")
    language: str = Field(..., description="Programming language")
    size_bytes: int = Field(..., description="File size")
    line_count: int = Field(default=0, description="Lines of code in file")
    last_modified: datetime = Field(..., description="Last modified time")
    hash: str = Field(..., description="Content hash")
    functions: List[str] = Field(default_factory=list)
    classes: List[str] = Field(default_factory=list)
    imports: List[str] = Field(default_factory=list)


class ProjectMetadata(BaseModel):
    name: str = Field(..., description="Project name")
    root_path: str = Field(..., description="Project root path")
    source: str = Field(default="local")
    total_files: int = Field(default=0)
    total_lines: int = Field(default=0)
    languages: Dict[str, int] = Field(default_factory=dict, description="Language file counts")
    language_lines: Dict[str, int] = Field(default_factory=dict, description="LOC per language")
    files: List[FileInfo] = Field(default_factory=list)
    last_indexed: Optional[datetime] = Field(default=None)


class DocumentationResponse(BaseModel):
    content: str = Field(..., description="Generated documentation")
    target: str = Field(..., description="Documented target")
    generated_at: datetime = Field(default_factory=datetime.now)


class RetrievalResult(BaseModel):
    chunks: List[CodeChunk] = Field(default_factory=list)
    query: str = Field(...)
    scores: List[float] = Field(default_factory=list)
    context: str = Field(default="")
