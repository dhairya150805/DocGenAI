"""Configuration for DocGen AI"""

import os
from pathlib import Path
from typing import Literal, Optional
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    llm_provider: Literal["ollama", "groq", "gemini"] = Field(default="ollama")
    ollama_base_url: str = Field(default="http://localhost:11434")
    ollama_model: str = Field(default="llama3.1")
    groq_api_key: Optional[str] = Field(default=None)
    groq_model: str = Field(default="llama-3.3-70b-versatile")
    gemini_api_key: Optional[str] = Field(default=None)
    gemini_model: str = Field(default="gemini-2.5-flash")
    embedding_model: str = Field(default="all-MiniLM-L6-v2")
    faiss_index_path: str = Field(default="./storage/faiss_indexes")
    faiss_dimension: int = Field(default=384)

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False
        extra = "ignore"


DOC_LEVEL_PROMPTS = {
    "Beginner": (
        "You are writing documentation for someone new to programming.\n"
        "Use simple language, explain concepts, provide step-by-step instructions.\n"
    ),
    "Developer": (
        "You are writing documentation for an experienced software developer.\n"
        "Include implementation details, code examples, and design decisions.\n"
    ),
    "Architect": (
        "You are writing documentation for a senior system architect.\n"
        "Focus on design patterns, scalability, and system boundaries.\n"
    ),
}

SUPPORTED_EXTENSIONS = {
    "python": [".py", ".ipynb"],
    "javascript": [".js", ".jsx", ".ts", ".tsx"],
    "java": [".java"],
}

_settings_instance = None


def get_settings() -> Settings:
    global _settings_instance
    if _settings_instance is None:
        _settings_instance = Settings()
    return _settings_instance


def resolve_api_key(provider: str, ui_key: str | None = None) -> str | None:
    if ui_key:
        return ui_key
    settings = get_settings()
    if provider == "groq":
        return settings.groq_api_key or os.environ.get("GROQ_API_KEY")
    if provider == "gemini":
        return settings.gemini_api_key or os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    return None


def validate_api_key(provider: str, api_key: str | None) -> tuple[bool, str]:
    if provider == "ollama":
        return True, ""
    if provider == "groq":
        if not api_key:
            return False, "Groq API key is missing. Add GROQ_API_KEY to your .env file."
        return True, ""
    if provider == "gemini":
        if not api_key:
            return False, "Gemini API key is missing. Add GEMINI_API_KEY to your .env file."
        return True, ""
    return True, ""


def get_project_root() -> Path:
    return Path(__file__).parent.parent


def ensure_directories():
    root = get_project_root()
    for d in [
        root / "storage" / "faiss_indexes",
        root / "storage" / "cache",
        root / "output" / "generated_docs",
    ]:
        d.mkdir(parents=True, exist_ok=True)


ensure_directories()
