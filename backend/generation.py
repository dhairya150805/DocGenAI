"""
Generation Module — README and Tech Stack generation with multi-provider LLM support.
"""

import os
import re
from pathlib import Path
from typing import Optional, Dict, Any, Generator
from abc import ABC, abstractmethod
from datetime import datetime
import logging
import json

import sys
sys.path.append(str(Path(__file__).parent.parent))
from models.schemas import DocumentationResponse, DocumentationLevel
from app.config import DOC_LEVEL_PROMPTS

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ── LLM Provider Interface ──────────────────────────────────────────────────

class LLMProvider(ABC):
    @abstractmethod
    def generate(self, prompt: str, **kwargs) -> str:
        pass

    @abstractmethod
    def generate_stream(self, prompt: str, **kwargs) -> Generator[str, None, None]:
        pass


# ── Gemini ───────────────────────────────────────────────────────────────────

class GeminiProvider(LLMProvider):
    def __init__(self, api_key: Optional[str] = None, model: str = "gemini-2.5-flash"):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        self.model = model
        if not self.api_key:
            raise RuntimeError("Gemini API key is missing. Add GEMINI_API_KEY to your .env file.")
        self._client = None

    @property
    def client(self):
        if self._client is None:
            from google import genai
            self._client = genai.Client(api_key=self.api_key)
        return self._client

    def generate(self, prompt: str, **kwargs) -> str:
        try:
            response = self.client.models.generate_content(model=self.model, contents=prompt)
            return response.text
        except Exception as e:
            err = str(e).lower()
            if "api_key" in err or "401" in err:
                raise RuntimeError("Invalid Gemini API key.")
            if "429" in err or "quota" in err:
                raise RuntimeError("Gemini rate limit exceeded.")
            raise RuntimeError(f"Gemini generation failed: {e}")

    def generate_stream(self, prompt: str, **kwargs) -> Generator[str, None, None]:
        try:
            for chunk in self.client.models.generate_content_stream(model=self.model, contents=prompt):
                if chunk.text:
                    yield chunk.text
        except Exception as e:
            yield f"Error: {e}"


# ── Ollama ───────────────────────────────────────────────────────────────────

class OllamaProvider(LLMProvider):
    def __init__(self, base_url: str = "http://localhost:11434", model: str = "llama3.1"):
        self.base_url = base_url.rstrip("/")
        self.model = model

    def generate(self, prompt: str, **kwargs) -> str:
        import requests
        num_predict = kwargs.get("max_tokens", 600)
        try:
            resp = requests.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {"temperature": 0.1, "num_predict": num_predict},
                },
                timeout=300,
            )
            resp.raise_for_status()
            return resp.json().get("response", "")
        except requests.exceptions.ConnectionError:
            raise RuntimeError("Cannot connect to Ollama. Make sure Ollama is running (ollama serve).")
        except requests.exceptions.Timeout:
            raise RuntimeError("Ollama generation timed out.")
        except Exception as e:
            raise RuntimeError(f"Ollama generation failed: {e}")

    def generate_stream(self, prompt: str, **kwargs) -> Generator[str, None, None]:
        import requests
        try:
            resp = requests.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": True,
                    "options": {"temperature": 0.1, "num_predict": 600},
                },
                timeout=300,
                stream=True,
            )
            resp.raise_for_status()
            for line in resp.iter_lines():
                if line:
                    data = json.loads(line)
                    if data.get("response"):
                        yield data["response"]
        except Exception as e:
            yield f"Error: {e}"


# ── Groq ─────────────────────────────────────────────────────────────────────

class _GroqRateLimitError(Exception):
    def __init__(self, retry_after: float):
        self.retry_after = retry_after

class _GroqTooLargeError(Exception):
    pass

class GroqProvider(LLMProvider):
    BASE_URL = "https://api.groq.com/openai/v1"
    # Class-level cooldown: track when each successful call finishes
    _last_call_time: float = 0.0
    _MIN_GAP: float = 3.0  # minimum seconds between Groq calls
    # Fallback model with much higher TPM limits on free tier
    _FALLBACK_MODEL = "llama-3.1-8b-instant"

    def __init__(self, api_key: Optional[str] = None, model: str = "llama-3.3-70b-versatile"):
        self.api_key = api_key or os.getenv("GROQ_API_KEY")
        self.model = model
        if not self.api_key:
            raise RuntimeError("Groq API key is missing. Add GROQ_API_KEY to your .env file.")

    def _call_api(self, prompt: str, model: str, max_tokens: int, timeout: int = 180) -> str:
        """Make a single Groq API call. Returns response text or raises."""
        import requests
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        body = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.1,
            "max_tokens": max_tokens,
        }
        resp = requests.post(f"{self.BASE_URL}/chat/completions", headers=headers, json=body, timeout=timeout)
        if resp.status_code == 401:
            raise RuntimeError("Invalid Groq API key.")
        if resp.status_code == 429:
            retry_after = float(resp.headers.get("retry-after", 60))
            raise _GroqRateLimitError(retry_after)
        if resp.status_code == 413:
            raise _GroqTooLargeError()
        if resp.status_code != 200:
            raise RuntimeError(f"Groq API error ({resp.status_code}): {resp.text[:500]}")
        return resp.json()["choices"][0]["message"]["content"]

    def generate(self, prompt: str, **kwargs) -> str:
        import time

        # Enforce minimum gap between Groq calls to avoid rate limits
        now = time.time()
        elapsed = now - GroqProvider._last_call_time
        if elapsed < GroqProvider._MIN_GAP:
            wait = GroqProvider._MIN_GAP - elapsed
            logger.info(f"Groq cooldown: waiting {wait:.1f}s before next call")
            time.sleep(wait)

        max_tokens = kwargs.get("max_tokens", 4096)

        # Try primary model first
        try:
            result = self._call_api(prompt, self.model, max_tokens)
            GroqProvider._last_call_time = time.time()
            return result
        except _GroqRateLimitError as e:
            if e.retry_after <= 15:
                logger.warning(f"Groq rate limit on {self.model}, waiting {e.retry_after:.0f}s and retrying")
                time.sleep(e.retry_after)
                try:
                    result = self._call_api(prompt, self.model, max_tokens)
                    GroqProvider._last_call_time = time.time()
                    return result
                except (_GroqRateLimitError, _GroqTooLargeError):
                    pass  # fall through to fallback
            # Auto-fallback to smaller model with higher rate limits
            logger.warning(f"Groq {self.model} rate-limited ({e.retry_after:.0f}s wait). Falling back to {self._FALLBACK_MODEL}")
        except _GroqTooLargeError:
            logger.warning(f"Groq {self.model} request too large. Falling back to {self._FALLBACK_MODEL}")

        # Fallback: use smaller model with higher TPM limits
        try:
            time.sleep(1)
            result = self._call_api(prompt, self._FALLBACK_MODEL, max_tokens)
            GroqProvider._last_call_time = time.time()
            logger.info(f"Fallback to {self._FALLBACK_MODEL} succeeded")
            return result
        except _GroqRateLimitError as e2:
            raise RuntimeError(
                f"Groq rate limit on both {self.model} and {self._FALLBACK_MODEL}. "
                f"Wait {int(e2.retry_after)}s or try a different provider."
            )
        except _GroqTooLargeError:
            raise RuntimeError("Request too large for Groq even with fallback model.")
        except Exception as e2:
            raise RuntimeError(f"Groq fallback generation failed: {e2}")

    def generate_stream(self, prompt: str, **kwargs) -> Generator[str, None, None]:
        import requests
        headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        body = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.1,
            "max_tokens": 4096,
            "stream": True,
        }
        try:
            resp = requests.post(f"{self.BASE_URL}/chat/completions", headers=headers, json=body, timeout=120, stream=True)
            resp.raise_for_status()
            for line in resp.iter_lines():
                if line:
                    text = line.decode("utf-8")
                    if text.startswith("data: "):
                        text = text[6:]
                    if text.strip() == "[DONE]":
                        break
                    try:
                        data = json.loads(text)
                        delta = data["choices"][0].get("delta", {})
                        if delta.get("content"):
                            yield delta["content"]
                    except (json.JSONDecodeError, KeyError, IndexError):
                        continue
        except Exception as e:
            yield f"Error: {e}"


# ── Unicode escape cleanup ──────────────────────────────────────────────────

# Matches raw \U0001fXXX, \U0001FXXX, U0001fXXX etc. that LLMs sometimes emit
_UNICODE_ESCAPE_RE = re.compile(
    r'\\?U0001[fF][0-9a-fA-F]{3}'   # \U0001fXXX or U0001fXXX
    r'|\\?U0001[0-9a-fA-F]{4}'       # other 8-digit escapes
    r'|\\u[0-9a-fA-F]{4}'            # \uXXXX stray escapes
)

def clean_unicode_escapes(text: str) -> str:
    """Remove raw unicode escape sequences that LLMs sometimes produce.

    First attempts to decode genuine Python unicode escapes (\\U0001f4ca → 📊).
    For any remaining raw escape text, strips it to keep output clean.
    """
    if not text:
        return text

    # Step 1: try to decode valid unicode_escape sequences
    def _try_decode(m: re.Match) -> str:
        raw = m.group(0)
        # Normalize: ensure it starts with backslash and uppercase U for 8-digit
        if raw.startswith('\\U') or raw.startswith('\\u'):
            normalized = raw
        elif raw.startswith('U'):
            normalized = '\\' + raw
        else:
            normalized = raw
        # Pad to 8 hex digits if needed (e.g. \U0001f4ca)
        if normalized.startswith('\\U') and len(normalized) == 10:
            try:
                return normalized.encode('utf-8').decode('unicode_escape')
            except (UnicodeDecodeError, ValueError):
                pass
        if normalized.startswith('\\u') and len(normalized) == 6:
            try:
                return normalized.encode('utf-8').decode('unicode_escape')
            except (UnicodeDecodeError, ValueError):
                pass
        # Could not decode — remove it
        return ''

    cleaned = _UNICODE_ESCAPE_RE.sub(_try_decode, text)

    # Step 2: clean up leftover artefacts (double spaces, leading spaces after newlines)
    cleaned = re.sub(r'  +', ' ', cleaned)
    return cleaned.strip()


# ── Documentation Generator ─────────────────────────────────────────────────

class DocumentationGenerator:
    def __init__(self, provider: str = "ollama", **provider_kwargs):
        self.provider = self._create_provider(provider, **provider_kwargs)
        self.provider_name = provider

    def _create_provider(self, provider: str, **kwargs) -> LLMProvider:
        if provider == "ollama":
            return OllamaProvider(
                base_url=kwargs.get("base_url", "http://localhost:11434"),
                model=kwargs.get("model", "llama3.1"),
            )
        elif provider == "groq":
            return GroqProvider(api_key=kwargs.get("api_key"), model=kwargs.get("model", "llama-3.3-70b-versatile"))
        elif provider == "gemini":
            return GeminiProvider(api_key=kwargs.get("api_key"), model=kwargs.get("model", "gemini-2.5-flash"))
        else:
            raise ValueError(f"Unknown provider: {provider}")

    def generate_readme(
        self, context: str, project_info: Dict[str, Any], level: DocumentationLevel = DocumentationLevel.DEVELOPER
    ) -> DocumentationResponse:
        # Trim context to stay under token limits
        if self.provider_name == "groq":
            context = context[:3000]
        else:
            context = context[:8000]
        prompt = self._build_readme_prompt(context, project_info, level)
        max_tokens = 1536 if self.provider_name == "groq" else 4096
        content = self.provider.generate(prompt, max_tokens=max_tokens)
        content = clean_unicode_escapes(content)
        return DocumentationResponse(content=content, target=project_info.get("name", "Project"), generated_at=datetime.now())

    def generate_tech_stack(
        self, context: str, project_info: Dict[str, Any], level: DocumentationLevel = DocumentationLevel.DEVELOPER
    ) -> DocumentationResponse:
        if self.provider_name == "groq":
            context = context[:3000]
        else:
            context = context[:6000]
        prompt = self._build_tech_stack_prompt(context, project_info, level)
        max_tokens = 1536 if self.provider_name == "groq" else 4096
        content = self.provider.generate(prompt, max_tokens=max_tokens)
        content = clean_unicode_escapes(content)
        return DocumentationResponse(content=content, target="TechStack", generated_at=datetime.now())

    def generate_dfd(self, context: str, project_info: Dict[str, Any], dfd_analysis: str = "") -> Dict[str, str]:
        """Generate DFD Level 0, 1, and 2 diagrams in a single LLM call for speed."""

        is_groq = self.provider_name == "groq"

        if is_groq:
            max_ctx = 2000
            max_analysis = 1500
            token_budget = 2048
        else:
            max_ctx = min(len(context), 6000)
            max_analysis = min(len(dfd_analysis), 4000)
            token_budget = 6144

        trimmed_ctx = context[:max_ctx]
        trimmed_analysis = dfd_analysis[:max_analysis]

        prompt = self._build_combined_dfd_prompt(trimmed_ctx, project_info, trimmed_analysis)
        raw = self.provider.generate(prompt, max_tokens=token_budget)
        raw = clean_unicode_escapes(raw)

        # Parse 3 levels from the single response
        results = self._parse_combined_dfd(raw)
        return results

    @staticmethod
    def _extract_mermaid(raw: str, level: int) -> str:
        """Pull the first ```mermaid ... ``` block out of LLM output and sanitize."""
        import re
        m = re.search(r"```mermaid\s*\n(.*?)```", raw, re.DOTALL)
        if m:
            code = m.group(1).strip()
        else:
            # Fallback: if the model returned bare mermaid without fences
            lines = [l for l in raw.strip().splitlines() if l.strip()]
            if lines and ("graph" in lines[0].lower() or "flowchart" in lines[0].lower()):
                code = raw.strip()
            else:
                return f'flowchart TD\n  A["DFD Level {level} generation failed - no valid Mermaid output"]'

        # Sanitize common LLM mistakes in Mermaid syntax
        code = DocumentationGenerator._sanitize_mermaid(code)
        return code

    @staticmethod
    def _sanitize_mermaid(code: str) -> str:
        """Fix common LLM Mermaid syntax errors so Mermaid can parse them."""
        import re

        # ── 1. Global pre-processing ─────────────────────────────────────

        # Remove stray > after pipe-close:  |> → |
        code = re.sub(r'\|\s*>', '|', code)

        # Normalise arrow spacing:  --> |  →  -->|
        code = re.sub(r'-->\s*\|\s*', '-->|', code)

        # Triple-dash arrows:  ---|"label"| → -->|"label"|
        code = re.sub(r'---\|', '-->|', code)

        # Single dash arrow:  ->  → -->   (but not inside -->)
        code = re.sub(r'(?<!--)->\s', '--> ', code)

        # Quad+ dash arrows:  ----> → -->
        code = re.sub(r'-{3,}>', '-->', code)

        # ── 2. Per-line processing ───────────────────────────────────────

        lines = code.split('\n')
        sanitized = []
        node_counter = [0]

        def next_id():
            node_counter[0] += 1
            return f"N{node_counter[0]}"

        for line in lines:
            stripped = line.strip()
            if not stripped or stripped.startswith('%%'):
                sanitized.append(line)
                continue

            # 2a. Clean arrow labels:  -->|...|  →  -->|"clean label"|
            def _clean_arrow_label(m):
                raw = m.group(1)
                label = raw.strip().strip('"').strip("'").strip()
                if not label:
                    return '-->'
                # Remove any surviving quotes/pipes inside label
                label = label.replace('"', '').replace("'", '').replace('|', '-')
                return f'-->|"{label}"|'

            line = re.sub(r'-->\|(.+?)\|', _clean_arrow_label, line)

            # 2b. Fix bare [[Label]] without a preceding node-ID
            line = re.sub(
                r'(?<![A-Za-z0-9_])\[\["?([^"\]]*)"?\]\]',
                lambda m: f'{next_id()}[["{m.group(1).strip()}"]]',
                line,
            )

            # 2c. Fix bare [(Label)] without a preceding node-ID
            line = re.sub(
                r'(?<![A-Za-z0-9_])\[\("?([^"\)]*)"?\)\]',
                lambda m: f'{next_id()}[("{m.group(1).strip()}")]',
                line,
            )

            # 2d. Remove problematic characters
            line = line.replace('`', "'")
            line = re.sub(r'<br\s*/?>', ' ', line)
            line = re.sub(r'<[^>]+>', '', line)

            sanitized.append(line)

        result = '\n'.join(sanitized)

        # ── 3. Ensure flowchart/graph directive exists ───────────────────
        first_meaningful = ''
        for ln in result.strip().splitlines():
            s = ln.strip()
            if s and not s.startswith('%%'):
                first_meaningful = s
                break
        if first_meaningful and not any(
            first_meaningful.lower().startswith(kw) for kw in ('flowchart', 'graph')
        ):
            result = 'flowchart TD\n' + result

        return result

    # ── Chat / Q&A ─────────────────────────────────────────────────────────

    def generate_chat_answer(self, question: str, context: str, project_info: Dict[str, Any]) -> str:
        """Generate a grounded answer to a user question about the repository."""
        if self.provider_name == "groq":
            context = context[:3000]
        else:
            context = context[:6000]
        prompt = self._build_chat_prompt(question, context, project_info)
        max_tokens = 700 if self.provider_name != "groq" else 512
        answer = self.provider.generate(prompt, max_tokens=max_tokens)
        return clean_unicode_escapes(answer)

    def _build_chat_prompt(self, question: str, context: str, project_info: Dict[str, Any]) -> str:
        name = project_info.get("name", "Unknown")
        languages = project_info.get("languages", {})
        total_files = project_info.get("total_files", 0)

        return f"""You are an intelligent repository assistant for the project "{name}".

YOUR ROLE:
- Answer the user's question using ONLY the provided repository context below.
- Be accurate, concise, and helpful.
- Explain clearly in simple words that a developer can easily understand.
- Mention specific source files, function names, or class names when relevant.
- If the answer is not clearly found in the provided context, say: "Not found in repository context."
- Do NOT invent or hallucinate any information not present in the context.
- Do NOT make up file names, function names, or features that are not in the context.

PROJECT METADATA:
- Project Name: {name}
- Total Files: {total_files}
- Languages: {languages}

REPOSITORY CODE CONTEXT:
{context}

USER QUESTION:
{question}

ANSWER (grounded in repository context only):"""

    # ── Prompts ──────────────────────────────────────────────────────────────

    def _build_readme_prompt(self, context: str, project_info: Dict[str, Any], level: DocumentationLevel) -> str:
        level_guidance = DOC_LEVEL_PROMPTS.get(level.value, "")
        name = project_info.get("name", "Unknown")
        total_files = project_info.get("total_files", 0)
        languages = project_info.get("languages", {})
        deps = project_info.get("dependencies", {})

        deps_section = ""
        if deps:
            deps_section = "## Detected Dependency Files\n"
            for label, content in deps.items():
                deps_section += f"**{label}:**\n```\n{content[:300]}\n```\n"

        return f"""You are a senior software engineer writing a professional README.md for a real project.

{level_guidance}

CRITICAL RULES:
- Base ALL content strictly on the provided source code context below.
- Do NOT invent features, files, endpoints, or class names that are not in the context.
- If something is unclear or missing from the context, write "Not found in codebase" for that section.
- Use proper Markdown with headers, code blocks, tables, and bullet points.

## Project Metadata
- **Name:** {name}
- **Total Source Files:** {total_files}
- **Languages:** {languages}

{deps_section}

## Source Code Context
{context}

---

Generate a comprehensive README.md with EXACTLY these sections:

# {name}

## Overview
Clear 3-5 sentence description of the project purpose and key capabilities.

## Features
Main features as bullet points verified from code context.

## Project Structure
Key folders and files with brief descriptions.

## Tech Stack
All technologies, frameworks, and libraries found in the code.

## Installation
Step-by-step setup instructions with code blocks.

## Usage
How to run and use the project with commands.

## API Reference
If API endpoints are visible, list them. Otherwise write "Not found in codebase."

## Configuration
Environment variables, config files, settings found in the code.

## Contributing
Brief contribution guidelines.

## License
State the license if found, otherwise "Not found in codebase."
"""

    def _build_tech_stack_prompt(self, context: str, project_info: Dict[str, Any], level: DocumentationLevel) -> str:
        name = project_info.get("name", "Unknown")
        languages = project_info.get("languages", {})
        deps = project_info.get("dependencies", {})

        deps_section = ""
        if deps:
            deps_section = "## Detected Dependency Files\n"
            for label, content in deps.items():
                deps_section += f"**{label}:**\n```\n{content[:400]}\n```\n"

        return f"""You are a senior engineer documenting the technology stack of a project.

CRITICAL RULES:
- List ONLY technologies you can verify from the code context and dependency files.
- Do NOT guess technologies not present in the source.

## Project: {name}
## Languages Detected: {languages}

{deps_section}

## Source Code Context
{context}

---

Generate a tech stack summary:

# Technology Stack — {name}

## Languages
Each programming language with file count and purpose.

## Frameworks & Libraries
| Category | Technology | Purpose |
|----------|-----------|---------|

## Infrastructure & Tools
Databases, vector stores, build tools, etc.

## AI/ML Stack
ML frameworks, models, embedding engines, etc. (if applicable)
"""

    @staticmethod
    def build_dfd_analysis(metadata) -> str:
        """Build a rich structured analysis of the repository for DFD generation."""
        from pathlib import Path as P
        lines = []

        # ── Project structure by directory ───────────────────────────────
        lines.append("## Project Structure Analysis")
        dir_files: Dict[str, list] = {}
        for f in metadata.files:
            d = str(P(f.path).parent)
            dir_files.setdefault(d, []).append(f)

        for d, files in sorted(dir_files.items()):
            lines.append(f"\n### Directory: {d}/")
            for f in files:
                funcs = ", ".join(f.functions[:10]) if f.functions else "none"
                cls = ", ".join(f.classes[:5]) if f.classes else ""
                lines.append(f"  - {f.path} ({f.language}, {f.line_count} lines)")
                lines.append(f"    Functions: {funcs}")
                if cls:
                    lines.append(f"    Classes: {cls}")

        # ── API endpoints ────────────────────────────────────────────────
        lines.append("\n## API Endpoints / Route Handlers")
        api_found = False
        for f in metadata.files:
            if any(kw in f.path.lower() for kw in ("api", "route", "endpoint", "server", "app")):
                for func in f.functions:
                    lines.append(f"  - {func}() in {f.path}")
                    api_found = True
        if not api_found:
            lines.append("  (none detected)")

        # ── Data stores / storage / caching ──────────────────────────────
        lines.append("\n## Data Stores and Storage")
        store_imports = set()
        for f in metadata.files:
            if any(kw in f.path.lower() for kw in ("store", "storage", "vector", "cache", "database", "db", "faiss", "index")):
                lines.append(f"  - {f.path}: functions = {', '.join(f.functions[:6])}")
            for imp in f.imports:
                low = imp.lower()
                if any(kw in low for kw in ("faiss", "chromadb", "sqlite", "redis", "mongo", "postgres", "pinecone")):
                    store_imports.add(imp)
        if store_imports:
            lines.append(f"  Libraries: {', '.join(sorted(store_imports))}")

        # ── External services / LLM providers ────────────────────────────
        lines.append("\n## External Services and LLM Providers")
        ext = set()
        for f in metadata.files:
            for imp in f.imports:
                low = imp.lower()
                if any(kw in low for kw in ("ollama", "groq", "openai", "gemini", "genai", "google")):
                    ext.add(f"LLM Provider: {imp}")
                if any(kw in low for kw in ("git", "github")):
                    ext.add(f"Git Service: {imp}")
                if any(kw in low for kw in ("requests", "httpx", "aiohttp")):
                    ext.add("HTTP Client (external API calls)")
        ext.add("User / Developer (browser or CLI)")
        for e in sorted(ext):
            lines.append(f"  - {e}")

        # ── Frontend components ──────────────────────────────────────────
        lines.append("\n## Frontend Components")
        fe_found = False
        for f in metadata.files:
            if f.language in ("javascript", "typescript") and any(kw in f.path.lower() for kw in ("component", "src/", "pages/")):
                exports = ", ".join(f.functions[:6]) if f.functions else f.path.split("/")[-1]
                lines.append(f"  - {f.path}: {exports}")
                fe_found = True
        if not fe_found:
            lines.append("  (none detected)")

        # ── Backend processing modules ───────────────────────────────────
        lines.append("\n## Backend Processing Modules")
        for f in metadata.files:
            if f.language == "python" and any(kw in f.path.lower() for kw in ("backend", "service", "pipeline", "process", "handler")):
                funcs = ", ".join(f.functions[:10]) if f.functions else "unknown"
                lines.append(f"  - {f.path}: {funcs}")

        # ── Key import relationships ─────────────────────────────────────
        stdlib = {"os", "sys", "re", "json", "typing", "pathlib", "datetime", "logging",
                  "abc", "dataclasses", "enum", "hashlib", "shutil", "tempfile",
                  "collections", "math", "io", "csv", "copy", "functools", "itertools",
                  "time", "ast", "inspect", "string", "textwrap", "uuid", "base64"}
        lines.append("\n## Key Import Relationships")
        for f in metadata.files:
            proj_imports = [i for i in f.imports if i.split(".")[0].lower() not in stdlib]
            if proj_imports:
                lines.append(f"  - {f.path} -> {', '.join(proj_imports[:10])}")

        return "\n".join(lines)

    def _build_combined_dfd_prompt(self, context: str, project_info: Dict[str, Any], dfd_analysis: str = "") -> str:
        """Build a single prompt that asks the LLM to produce all 3 DFD levels at once."""
        name = project_info.get("name", "Unknown")
        languages = project_info.get("languages", {})
        total_files = project_info.get("total_files", 0)

        analysis_section = ""
        if dfd_analysis:
            analysis_section = f"\n## Structured Repository Analysis\n{dfd_analysis}\n"

        return f"""You are a senior system analyst creating Data Flow Diagrams for the project "{name}".

OUTPUT FORMAT — Generate EXACTLY three Mermaid diagrams separated by markers. Use this EXACT format:

===LEVEL0===
```mermaid
flowchart TD
  ...Level 0 Context Diagram...
```

===LEVEL1===
```mermaid
flowchart TD
  ...Level 1 Decomposition...
```

===LEVEL2===
```mermaid
flowchart TD
  ...Level 2 Deep Decomposition...
```

MERMAID SYNTAX RULES:
- Use 'flowchart TD' as the first line of each diagram.
- Every node MUST have a unique alphanumeric ID prefix.
- External entities: EXT1[["User"]]  EXT2[["External API"]]
- Processes:         P1("Backend Server")  P2("Data Processor")
- Data stores:       D1[("Database")]  D2[("File Storage")]
- Arrows with labels: A -->|"request data"| B
- NEVER write bare [[Label]] or (Label) without an ID prefix.
- Use subgraph blocks to group related nodes.
- Do NOT use parentheses, brackets, or pipes inside label text.

LEVEL 0 (Context Diagram): Show the ENTIRE system as ONE central process. Identify ALL external entities (users, external APIs, data sources). Show all major data flows in and out. 4-6 external entities, 8-14 arrows.

LEVEL 1 (Decomposition): Break the system into its real internal subsystems based on actual code modules (ingestion, chunking, embedding, vector store, retrieval, generation, analysis, frontend). Show data stores (FAISS, cache, temp storage). 10-16 processes, 3-5 data stores.

LEVEL 2 (Deep Decomposition): Decompose the core backend pipeline into detailed sub-processes. Show the full data flow from repository input to generated output. Include validation, parsing, chunking, embedding, indexing, retrieval, prompt construction, LLM call, response extraction. 15-22 process nodes, 4-6 data stores.

STRICT RULES:
1. Base diagrams STRICTLY on the repository analysis and code context below.
2. Do NOT invent components not in the code.
3. Every arrow MUST have a meaningful label.
4. Use descriptive process names from actual module/function names.

## Project: {name}
## Languages: {languages}
## Total Files: {total_files}
{analysis_section}
## Source Code Context
{context}

Generate all three diagrams now using the ===LEVEL0===, ===LEVEL1===, ===LEVEL2=== markers.
"""

    def _parse_combined_dfd(self, raw: str) -> Dict[str, str]:
        """Parse a combined LLM response containing all 3 DFD levels."""
        import re

        results = {}
        for level in (0, 1, 2):
            marker = f"===LEVEL{level}==="
            next_marker = f"===LEVEL{level + 1}==="

            start = raw.find(marker)
            if start == -1:
                results[f"dfd_level_{level}"] = f'flowchart TD\n  A["DFD Level {level} generation failed - no valid Mermaid output"]'
                continue

            # Slice between this marker and the next (or end)
            section_start = start + len(marker)
            next_start = raw.find(next_marker, section_start)
            section = raw[section_start:next_start] if next_start != -1 else raw[section_start:]

            # Extract mermaid block from section
            m = re.search(r"```mermaid\s*\n(.*?)```", section, re.DOTALL)
            if m:
                code = m.group(1).strip()
            else:
                # Try bare flowchart
                lines = [l for l in section.strip().splitlines() if l.strip()]
                if lines and ("graph" in lines[0].lower() or "flowchart" in lines[0].lower()):
                    code = section.strip()
                else:
                    results[f"dfd_level_{level}"] = f'flowchart TD\n  A["DFD Level {level} generation failed - no valid Mermaid output"]'
                    continue

            code = self._sanitize_mermaid(code)
            results[f"dfd_level_{level}"] = code

        return results

    def _build_dfd_prompt(self, context: str, project_info: Dict[str, Any], level: int, dfd_analysis: str = "") -> str:
        name = project_info.get("name", "Unknown")
        languages = project_info.get("languages", {})
        total_files = project_info.get("total_files", 0)

        # ── Shared Mermaid syntax rules ──────────────────────────────────
        mermaid_rules = (
            "CRITICAL MERMAID SYNTAX RULES (follow exactly):\n"
            "- Use 'flowchart TD' as the first line.\n"
            "- Every node MUST have a unique alphanumeric ID prefix.\n"
            "- External entities: EXT1[[\"User\"]]  EXT2[[\"External API\"]]\n"
            "- Processes:         P1(\"Backend Server\")  P2(\"Data Processor\")\n"
            "- Data stores:       D1[(\"Database\")]  D2[(\"File Storage\")]\n"
            "- Arrows with labels: A -->|\"request data\"| B\n"
            "- NEVER write bare [[Label]] or (Label) without an ID prefix.\n"
            "- Use subgraph blocks to group related nodes for readability.\n"
            "- Use double-quotes inside labels for special characters.\n"
            "- Do NOT use parentheses, brackets, or pipes inside label text (replace with dashes or remove).\n"
        )

        analysis_section = ""
        if dfd_analysis:
            analysis_section = f"\n## Structured Repository Analysis\n{dfd_analysis}\n"

        # ── Level-specific prompts ───────────────────────────────────────

        if level == 0:
            level_block = f"""TASK: Generate a **DFD Level 0 (Context Diagram)** for the project "{name}".

You are a senior system analyst. Before drawing, deeply analyze the repository structure and code context provided below.

REQUIREMENTS FOR LEVEL 0:
- Represent the ENTIRE system as ONE central process node with a meaningful name (not just "System").
- Identify ALL external entities that interact with the system:
  * Human actors (end users, developers, administrators)
  * External services (LLM APIs like Ollama/Groq/Gemini, GitHub API, etc.)
  * External data sources (uploaded repositories, ZIP files, GitHub URLs)
- Show EVERY major category of data flowing INTO the system:
  * Repository source code (via URL, upload, or local path)
  * Configuration and API keys
  * User commands/requests (analyze, generate README, generate DFD, etc.)
- Show EVERY major category of data flowing OUT of the system:
  * Generated documentation (README, tech stack)
  * Generated diagrams (DFD Mermaid output)
  * Analysis results (module list, language stats, LOC, improvement suggestions)
  * Evaluation scores
- Label EVERY arrow with specific, meaningful data names (never "input" or "output").
- Aim for 4-6 external entities and 8-14 labeled data flow arrows.
- Use subgraph to clearly mark the system boundary.
- Keep the diagram clean and well-organized.
"""

        elif level == 1:
            level_block = f"""TASK: Generate a **DFD Level 1 (Major Process Decomposition)** for the project "{name}".

You are a senior system analyst. Break the single system process from Level 0 into its real internal subsystems based on the actual code modules.

REQUIREMENTS FOR LEVEL 1:
- Decompose the system into its REAL major processes found in the codebase. Look for these:
  * P1: Repository Ingestion - accepting and parsing uploaded repos (ZIP, GitHub URL, local path)
  * P2: Code Chunking - splitting source files into analyzable chunks
  * P3: Embedding Generation - converting code chunks into vector embeddings
  * P4: Vector Indexing - storing embeddings in FAISS or similar vector store
  * P5: RAG Retrieval - retrieving relevant code context for generation tasks
  * P6: README Generation - LLM-based README creation using retrieved context
  * P7: DFD Generation - LLM-based Data Flow Diagram generation
  * P8: Tech Stack Analysis - extracting frameworks, libraries, tools from code
  * P9: Language and LOC Analysis - counting languages, lines, file statistics
  * P10: Code Quality Analysis - improvement suggestions, missing docs detection
  * P11: Evaluation - BLEU/ROUGE scoring of generated text
  * P12: Frontend UI - React-based user interface for interaction
  Only include processes that actually exist in the code. Do NOT invent ones not present.

- Show ALL data stores visible in the codebase:
  * FAISS vector index
  * Embedding cache
  * Temporary file storage for uploads
  * Generated output storage (if present)

- Show external entities from Level 0 connecting to the correct internal processes.

- Label EVERY arrow with the specific data being transferred:
  * "Repository URL", "ZIP File", "Source Files", "File Metadata"
  * "Code Chunks", "Chunk Embeddings", "Vector Index"
  * "Retrieved Context", "LLM Prompt", "Generated README Markdown"
  * "Mermaid DFD Code", "Tech Stack JSON", "Language Statistics"
  * "Module List", "LOC Summary", "Improvement Suggestions"

- Use subgraphs to group: Frontend, API Layer, Processing Pipeline, Storage, External Services.
- Aim for 10-16 process nodes, 3-5 data stores, and 20-30 labeled arrows.
- Make the diagram detailed but still readable.
"""

        else:  # level == 2
            level_block = f"""TASK: Generate a **DFD Level 2 (Deep Process Decomposition)** for the project "{name}".

You are a senior system analyst performing deep decomposition of the CORE backend analysis pipeline.

REQUIREMENTS FOR LEVEL 2:
Decompose the main backend processing pipeline into its detailed internal sub-processes. Show the FULL data processing flow from repository input to generated output.

Include these sub-processes (based on actual code — only include what exists):

INGESTION PHASE:
  - Input Validation (URL format check, file type check, size validation)
  - Repository Cloning / ZIP Extraction / Local Path Resolution
  - File Discovery (walking directory tree, filtering by supported extensions)
  - File Metadata Extraction (language detection, line counting, hash computation)
  - Element Extraction (parsing functions, classes, imports from AST/regex)

PROCESSING PHASE:
  - Code Chunking (splitting files into semantic chunks with overlap)
  - Embedding Generation (sentence-transformers encoding of chunks)
  - FAISS Index Building (adding embeddings to vector store, saving index)

RETRIEVAL AND GENERATION PHASE:
  - Multi-Query Formulation (building diverse retrieval queries)
  - Vector Similarity Search (FAISS nearest-neighbor lookup)
  - Context Assembly (deduplicating and formatting retrieved chunks)
  - LLM Prompt Construction (combining context + project metadata + instructions)
  - LLM API Call (sending prompt to Ollama/Groq/Gemini provider)
  - Response Extraction and Formatting (parsing Mermaid/Markdown from response)

DATA STORES to show:
  - Temporary Upload Storage
  - FAISS Vector Index
  - Embedding Cache
  - Project Metadata State (in-memory)

Show ALL intermediate data flowing between sub-processes:
  - "Raw Source Files", "Parsed AST", "File Metadata List"
  - "Code Chunks with Boundaries", "Embedding Vectors"
  - "FAISS Index", "Similarity Scores", "Ranked Chunks"
  - "Assembled Context String", "Formatted LLM Prompt"
  - "Raw LLM Response", "Extracted Mermaid Code"
  - "Validated Output", "Error / Fallback Response"

- Use subgraphs to group: Ingestion, Processing, Retrieval, Generation, Storage.
- Aim for 15-22 process nodes, 4-6 data stores, and 25-40 labeled arrows.
- This diagram should feel SIGNIFICANTLY more detailed than Level 1.
- Show validation/error handling steps where they exist in the code.
"""

        return f"""You are a senior system analyst and software architect creating a Data Flow Diagram (DFD).
Your diagrams are used in academic presentations, engineering reviews, and project documentation.
Produce a DETAILED and ACCURATE DFD based strictly on the actual repository analysis below.

STRICT RULES:
1. Output ONLY a single Mermaid diagram inside a ```mermaid``` code fence.
2. Do NOT include any explanation, commentary, or text outside the code fence.
3. Base the diagram STRICTLY on the repository analysis and source code context provided.
4. Do NOT invent components, services, databases, or APIs not evident in the code.
5. Every data flow arrow MUST have a meaningful label describing the data (never "data", "input", "output").
6. Use descriptive process names based on actual module/function names from the codebase.
7. If something is unclear from the code, label it "Inferred" but do not omit important flows.

{mermaid_rules}

EXAMPLE of correct Mermaid syntax with subgraphs:
```mermaid
flowchart TD
  EXT1[["User"]] -->|"HTTP Request"| P1("API Gateway")

  subgraph Backend["Backend Processing"]
    P1 -->|"Route Params"| P2("Request Handler")
    P2 -->|"Query"| D1[("Database")]
    D1 -->|"Result Set"| P2
  end

  P2 -->|"JSON Response"| EXT1
```

{level_block}

## Project: {name}
## Languages: {languages}
## Total Files: {total_files}
{analysis_section}
## Source Code Context (RAG-retrieved)
{context}

Respond with ONLY the mermaid code block. No commentary before or after.
```mermaid
flowchart TD
  ...
```
"""

    def generate_architecture_diagram(self, context: str, project_info: Dict[str, Any], dfd_analysis: str = "") -> Dict[str, str]:
        """Generate an Architecture Diagram showing how system components interact."""
        import time

        is_groq = self.provider_name == "groq"

        if is_groq:
            max_ctx = 2000
            max_analysis = 1500
            token_budget = 1536
        else:
            max_ctx = min(len(context), 6000)
            max_analysis = min(len(dfd_analysis), 4000)
            token_budget = 4096

        trimmed_ctx = context[:max_ctx]
        trimmed_analysis = dfd_analysis[:max_analysis]

        prompt = self._build_architecture_prompt(trimmed_ctx, project_info, trimmed_analysis)
        raw = self.provider.generate(prompt, max_tokens=token_budget)
        raw = clean_unicode_escapes(raw)
        code = self._extract_mermaid(raw, level=0)
        return {"architecture_diagram": code}

    def generate_er_diagram(self, context: str, project_info: Dict[str, Any], er_analysis: str = "") -> Dict[str, str]:
        """Generate an ER Diagram in Mermaid erDiagram format."""

        is_groq = self.provider_name == "groq"

        if is_groq:
            max_ctx = 2000
            max_analysis = 1500
            token_budget = 1536
        else:
            max_ctx = min(len(context), 6000)
            max_analysis = min(len(er_analysis), 4000)
            token_budget = 4096

        trimmed_ctx = context[:max_ctx]
        trimmed_analysis = er_analysis[:max_analysis]

        prompt = self._build_er_prompt(trimmed_ctx, project_info, trimmed_analysis)
        raw = self.provider.generate(prompt, max_tokens=token_budget)
        raw = clean_unicode_escapes(raw)
        code = self._extract_er_mermaid(raw)
        return {"er_diagram": code}

    @staticmethod
    def _extract_er_mermaid(raw: str) -> str:
        """Pull the first ```mermaid ... ``` block and validate it as an ER diagram."""
        import re
        m = re.search(r"```mermaid\s*\n(.*?)```", raw, re.DOTALL)
        if m:
            code = m.group(1).strip()
        else:
            lines = [l for l in raw.strip().splitlines() if l.strip()]
            if lines and "erdiagram" in lines[0].lower().replace(" ", "").replace("-", ""):
                code = raw.strip()
            else:
                return 'erDiagram\n    UNKNOWN {\n        string note "ER diagram generation failed - no valid output"\n    }'

        # Ensure it starts with erDiagram
        first_line = ""
        for ln in code.splitlines():
            s = ln.strip()
            if s and not s.startswith("%%"):
                first_line = s
                break
        if "erdiagram" not in first_line.lower().replace(" ", "").replace("-", ""):
            code = "erDiagram\n" + code

        # Sanitize common ER diagram issues
        code = DocumentationGenerator._sanitize_er_mermaid(code)
        return code

    @staticmethod
    def _sanitize_er_mermaid(code: str) -> str:
        """Fix common LLM mistakes in Mermaid ER diagram syntax."""
        import re
        lines = code.split("\n")
        sanitized = []
        for line in lines:
            stripped = line.strip()
            if not stripped or stripped.startswith("%%"):
                sanitized.append(line)
                continue

            # Fix entity names with spaces - PascalCase
            if re.match(r'^\s+\w+\s+\w+\s*\{', line) and '||' not in line and '--' not in line:
                parts = stripped.split('{')
                if len(parts) == 2:
                    entity_name = parts[0].strip().replace(' ', '')
                    line = f"    {entity_name} {{{parts[1]}"

            # Remove backticks
            line = line.replace('`', '')

            # Fix attribute lines: remove quotes around attribute types/names
            line = re.sub(r'["\'](\w+)["\']\s+["\'](\w+)["\']', r'\1 \2', line)

            sanitized.append(line)

        return "\n".join(sanitized)

    def generate_structure_diagram(self, context: str, project_info: Dict[str, Any], dfd_analysis: str = "") -> Dict[str, str]:
        """Generate a Structure Diagram showing project folder/file hierarchy."""
        import time

        is_groq = self.provider_name == "groq"

        if is_groq:
            max_ctx = 2000
            max_analysis = 1500
            token_budget = 1536
        else:
            max_ctx = min(len(context), 6000)
            max_analysis = min(len(dfd_analysis), 4000)
            token_budget = 4096

        trimmed_ctx = context[:max_ctx]
        trimmed_analysis = dfd_analysis[:max_analysis]

        prompt = self._build_structure_prompt(trimmed_ctx, project_info, trimmed_analysis)
        raw = self.provider.generate(prompt, max_tokens=token_budget)
        raw = clean_unicode_escapes(raw)
        code = self._extract_mermaid(raw, level=0)
        return {"structure_diagram": code}

    def _build_architecture_prompt(self, context: str, project_info: Dict[str, Any], dfd_analysis: str = "") -> str:
        name = project_info.get("name", "Unknown")
        languages = project_info.get("languages", {})
        total_files = project_info.get("total_files", 0)

        analysis_section = ""
        if dfd_analysis:
            analysis_section = f"\n## Structured Repository Analysis\n{dfd_analysis}\n"

        mermaid_rules = (
            "CRITICAL MERMAID SYNTAX RULES (follow exactly):\n"
            "- Use 'flowchart TD' as the first line.\n"
            "- Every node MUST have a unique alphanumeric ID prefix.\n"
            "- External entities: EXT1[[\"User\"]]  EXT2[[\"External API\"]]\n"
            "- Processes:         P1(\"Backend Server\")  P2(\"Data Processor\")\n"
            "- Data stores:       D1[(\"Database\")]  D2[(\"File Storage\")]\n"
            "- Arrows with labels: A -->|\"request data\"| B\n"
            "- NEVER write bare [[Label]] or (Label) without an ID prefix.\n"
            "- Use subgraph blocks to group related nodes for readability.\n"
            "- Use double-quotes inside labels for special characters.\n"
            "- Do NOT use parentheses, brackets, or pipes inside label text.\n"
        )

        return f"""You are a senior software architect creating a System Architecture Diagram.
Your diagram will be used in engineering reviews and academic documentation.

STRICT RULES:
1. Output ONLY a single Mermaid diagram inside a ```mermaid``` code fence.
2. Do NOT include any explanation, commentary, or text outside the code fence.
3. Base the diagram STRICTLY on the repository analysis and source code context provided.
4. Do NOT invent components, services, or layers not evident in the code.
5. Every arrow MUST have a meaningful label describing the interaction.

{mermaid_rules}

TASK: Generate a **System Architecture Diagram** for the project "{name}".

REQUIREMENTS:
- Show the HIGH-LEVEL architecture of how the system's layers and components interact.
- Use subgraphs to represent architectural layers found in the code:
  * Frontend Layer (React components, UI pages if present)
  * API Layer (FastAPI routes, REST endpoints if present)
  * Business Logic Layer (core processing modules, services)
  * Data/Storage Layer (databases, vector stores, caches, file storage)
  * External Services (LLM providers, third-party APIs, Git services)
- Within each layer subgraph, show the key modules/components as nodes.
- Show interactions BETWEEN layers with labeled arrows describing what data flows.
- Show interactions with external services clearly.
- Use meaningful names from actual code modules - not generic names.
- Aim for 12-20 nodes grouped into 3-5 layer subgraphs, with 15-25 labeled arrows.
- Make it clear, organized, and professional.

EXAMPLE of correct architecture diagram syntax:
```mermaid
flowchart TD
  subgraph Frontend["Frontend Layer"]
    UI1("React App")
    UI2("Dashboard Component")
  end

  subgraph API["API Layer"]
    A1("REST Endpoints")
  end

  subgraph Core["Business Logic"]
    C1("Processing Engine")
    C2("Analysis Module")
  end

  subgraph Storage["Data Layer"]
    D1[("Vector Store")]
    D2[("Cache")]
  end

  UI1 -->|"API Calls"| A1
  A1 -->|"Process Request"| C1
  C1 -->|"Store Embeddings"| D1
```

## Project: {name}
## Languages: {languages}
## Total Files: {total_files}
{analysis_section}
## Source Code Context (RAG-retrieved)
{context}

Respond with ONLY the mermaid code block. No commentary before or after.
```mermaid
flowchart TD
  ...
```
"""

    def _build_structure_prompt(self, context: str, project_info: Dict[str, Any], dfd_analysis: str = "") -> str:
        name = project_info.get("name", "Unknown")
        languages = project_info.get("languages", {})
        total_files = project_info.get("total_files", 0)

        analysis_section = ""
        if dfd_analysis:
            analysis_section = f"\n## Structured Repository Analysis\n{dfd_analysis}\n"

        mermaid_rules = (
            "CRITICAL MERMAID SYNTAX RULES (follow exactly):\n"
            "- Use 'flowchart TD' as the first line.\n"
            "- Every node MUST have a unique alphanumeric ID prefix.\n"
            "- Folder nodes:     F1(\"backend/\")  F2(\"frontend/src/\")\n"
            "- File nodes:        FL1[\"api.py\"]  FL2[\"App.jsx\"]\n"
            "- Arrows with labels: A -->|\"contains\"| B\n"
            "- NEVER write bare labels without an ID prefix.\n"
            "- Use subgraph blocks to group directories.\n"
            "- Use double-quotes inside labels for special characters.\n"
            "- Do NOT use parentheses, brackets, or pipes inside label text.\n"
        )

        return f"""You are a senior software architect creating a Project Structure Diagram.
Your diagram will be used in engineering reviews and academic documentation.

STRICT RULES:
1. Output ONLY a single Mermaid diagram inside a ```mermaid``` code fence.
2. Do NOT include any explanation, commentary, or text outside the code fence.
3. Base the diagram STRICTLY on the repository analysis and source code context provided.
4. Do NOT invent folders, files, or modules not evident in the code.

{mermaid_rules}

TASK: Generate a **Project Structure Diagram** for the project "{name}".

REQUIREMENTS:
- Show how the project is organized into folders and key files as a hierarchical tree.
- Start with the project root at the top.
- Use subgraphs to represent major directories found in the project.
- Inside each subgraph, show the KEY files as nodes (not every single file - focus on important ones).
- Show relationships between modules:
  * Directory containment (folder --> file)
  * Key import dependencies between files (dotted arrows or labeled arrows)
- Annotate file nodes with their role where possible: "API Routes", "React Components", "LLM Providers", etc.
- Group files by their purpose/layer using subgraphs.
- Use different node shapes:
  * Folders: rounded boxes e.g. F1("backend/")
  * Python files: rectangles e.g. FL1["api.py - API Routes"]
  * JS/JSX files: rectangles e.g. FL2["App.jsx - Main App"]
  * Config files: hexagons e.g. CF1{{"vite.config.js"}}
- Aim for 15-25 nodes showing the most important folders and files.
- Show 10-20 arrows for containment and key file dependencies.
- Make the hierarchy clear, organized, and easy to understand.

EXAMPLE of correct structure diagram:
```mermaid
flowchart TD
  ROOT("Project Root")

  subgraph BE["backend/"]
    BF1["generation.py - LLM Generation"]
    BF2["retrieval.py - RAG Retrieval"]
    BF3["ingestion.py - Repo Ingestion"]
  end

  subgraph FE["frontend/src/"]
    FF1["App.jsx - Main App"]
    FF2["api.js - API Client"]
  end

  ROOT -->|"contains"| BE
  ROOT -->|"contains"| FE
  FF2 -.->|"calls"| BF1
```

## Project: {name}
## Languages: {languages}
## Total Files: {total_files}
{analysis_section}
## Source Code Context (RAG-retrieved)
{context}

Respond with ONLY the mermaid code block. No commentary before or after.
```mermaid
flowchart TD
  ...
```
"""

    def _build_er_prompt(self, context: str, project_info: Dict[str, Any], er_analysis: str = "") -> str:
        name = project_info.get("name", "Unknown")
        languages = project_info.get("languages", {})
        total_files = project_info.get("total_files", 0)

        analysis_section = ""
        if er_analysis:
            analysis_section = f"\n## Entity/Schema Analysis\n{er_analysis}\n"

        return f"""You are a senior database architect and data modeler performing ER (Entity-Relationship) analysis.
Your diagram will be used in academic presentations, engineering reviews, and project documentation.

STRICT RULES:
1. Output ONLY a single Mermaid ER diagram inside a ```mermaid``` code fence.
2. Do NOT include any explanation, commentary, or text outside the code fence.
3. Base the diagram STRICTLY on the repository analysis, detected entities, and source code context provided.
4. Do NOT invent entities, tables, attributes, or relationships that are not supported by the code.
5. If the repository does not have a clear database schema, infer conservative entity relationships only when strongly supported by code structures (Pydantic models, dataclasses, config objects, etc.)
6. Every entity MUST have meaningful attributes with types.
7. Every relationship MUST have a label and correct cardinality.

CRITICAL MERMAID ER SYNTAX RULES (follow exactly):
- Use 'erDiagram' as the first line (no space, no hyphen).
- Entity definition:
    ENTITY_NAME {{
        type attribute_name PK
        type attribute_name FK
        type attribute_name
    }}
- Entity names MUST be single words or PascalCase (NO spaces, NO quotes).
- Attribute lines inside braces MUST follow: type name [PK|FK|"comment"]
- Valid types: int, string, text, bool, float, datetime, date, uuid, json, list, dict, bigint, decimal, serial, blob
- Relationship syntax:
    ENTITY_A ||--o{{ ENTITY_B : "relationship_label"
    ENTITY_A ||--|| ENTITY_B : "one-to-one label"
    ENTITY_A }}o--o{{ ENTITY_B : "many-to-many label"
- Cardinality markers:
    ||  = exactly one
    o|  = zero or one
    }}o  = zero or more
    }}|  = one or more
- Relationship labels MUST be in double quotes.
- Do NOT use backticks, HTML, or markdown inside the diagram.
- Do NOT put quotes around type names or attribute names.

TASK: Generate a **detailed ER Diagram** for the project "{name}".

REQUIREMENTS:
- Identify ALL real entities/models/tables found in the codebase.
- For each entity, include:
  * Primary key attributes marked with PK
  * Foreign key attributes marked with FK
  * Important data attributes with their types
  * At least 3-5 attributes per entity when possible
- Show ALL relationships between entities:
  * one-to-one (||--||)
  * one-to-many (||--o{{)
  * many-to-many (}}o--o{{)
- Label every relationship meaningfully (e.g., "owns", "contains", "references").
- Include entities for:
  * Database models/ORM classes
  * Persistent data structures (Pydantic models used as data stores, schemas, etc.)
  * Configuration or metadata objects that represent real data entities
  * Any data that is stored, cached, or indexed
- Do NOT include utility classes, helper functions, controller classes, or UI components as entities.
- Aim for 4-15 entities depending on repository complexity.
- If the repo has no explicit database, infer entities from data structures that are serialized, stored, or exchanged.

EXAMPLE of correct Mermaid ER syntax:
```mermaid
erDiagram
    USER {{
        int id PK
        string name
        string email
        datetime created_at
    }}
    PROJECT {{
        int id PK
        string title
        string description
        int user_id FK
        datetime created_at
    }}
    DOCUMENT {{
        int id PK
        string content
        int project_id FK
        string doc_type
    }}
    USER ||--o{{ PROJECT : "owns"
    PROJECT ||--o{{ DOCUMENT : "contains"
```

## Project: {name}
## Languages: {languages}
## Total Files: {total_files}
{analysis_section}
## Source Code Context (RAG-retrieved)
{context}

Respond with ONLY the mermaid code block. No commentary before or after.
```mermaid
erDiagram
    ...
```
"""
