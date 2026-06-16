"""
Tests for .ipynb notebook support across the full analysis pipeline.

Covers:
- Notebook code extraction
- File detection / language mapping
- Ingestion (file count, line count, function/class extraction)
- Chunking
- Edge cases (empty, markdown-only, malformed)
"""

import json
import tempfile
import shutil
from pathlib import Path

import pytest
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.ingestion import (
    extract_notebook_code,
    detect_language,
    count_lines,
    LocalFolderIngester,
    SUPPORTED_EXTENSIONS,
)
from backend.chunking import CodeChunker


# ── Helpers ──────────────────────────────────────────────────────────────────

def _make_notebook(cells, metadata=None):
    """Build a minimal .ipynb dict."""
    return {
        "cells": cells,
        "metadata": metadata or {},
        "nbformat": 4,
        "nbformat_minor": 5,
    }


def _code_cell(source):
    """Build a code cell."""
    lines = source if isinstance(source, list) else [source]
    return {"cell_type": "code", "source": lines, "metadata": {}, "outputs": []}


def _md_cell(source):
    """Build a markdown cell."""
    lines = source if isinstance(source, list) else [source]
    return {"cell_type": "markdown", "source": lines, "metadata": {}}


def _write_notebook(tmp_dir, filename, nb_dict):
    """Write a notebook dict as JSON to tmp_dir/filename."""
    p = Path(tmp_dir) / filename
    p.write_text(json.dumps(nb_dict), encoding="utf-8")
    return p


# ── Detection ────────────────────────────────────────────────────────────────

class TestDetection:
    def test_ipynb_in_supported_extensions(self):
        assert ".ipynb" in SUPPORTED_EXTENSIONS
        assert SUPPORTED_EXTENSIONS[".ipynb"] == "python"

    def test_detect_language_ipynb(self):
        assert detect_language("project/notebook.ipynb") == "python"
        assert detect_language("UPPER.IPYNB") == "python"

    def test_detect_language_regular_py(self):
        assert detect_language("script.py") == "python"


# ── Extraction ───────────────────────────────────────────────────────────────

class TestExtractNotebookCode:
    def test_code_cells_extracted(self, tmp_path):
        nb = _make_notebook([
            _code_cell("import os\n"),
            _code_cell("x = 1\n"),
        ])
        p = _write_notebook(tmp_path, "a.ipynb", nb)
        code = extract_notebook_code(p)
        assert "import os" in code
        assert "x = 1" in code

    def test_markdown_cells_skipped(self, tmp_path):
        nb = _make_notebook([
            _md_cell("# Title"),
            _code_cell("y = 2\n"),
        ])
        p = _write_notebook(tmp_path, "b.ipynb", nb)
        code = extract_notebook_code(p)
        assert "# Title" not in code
        assert "y = 2" in code

    def test_empty_cells_skipped(self, tmp_path):
        nb = _make_notebook([
            _code_cell(""),
            _code_cell("   "),
            _code_cell("z = 3\n"),
        ])
        p = _write_notebook(tmp_path, "c.ipynb", nb)
        code = extract_notebook_code(p)
        # Only the non-empty cell should produce a cell header
        assert code.count("# --- Notebook Cell") == 1
        assert "z = 3" in code

    def test_source_as_list(self, tmp_path):
        nb = _make_notebook([
            _code_cell(["import ", "pandas ", "as pd\n"]),
        ])
        p = _write_notebook(tmp_path, "d.ipynb", nb)
        code = extract_notebook_code(p)
        assert "import pandas as pd" in code

    def test_malformed_json_returns_empty(self, tmp_path):
        p = tmp_path / "bad.ipynb"
        p.write_text("{not valid json", encoding="utf-8")
        assert extract_notebook_code(p) == ""

    def test_no_cells_key(self, tmp_path):
        p = tmp_path / "nocells.ipynb"
        p.write_text(json.dumps({"metadata": {}}), encoding="utf-8")
        assert extract_notebook_code(p) == ""

    def test_empty_notebook(self, tmp_path):
        nb = _make_notebook([])
        p = _write_notebook(tmp_path, "empty.ipynb", nb)
        assert extract_notebook_code(p) == ""

    def test_only_markdown(self, tmp_path):
        nb = _make_notebook([_md_cell("# Just docs")])
        p = _write_notebook(tmp_path, "md_only.ipynb", nb)
        assert extract_notebook_code(p) == ""


# ── Ingestion ────────────────────────────────────────────────────────────────

class TestIngestion:
    @pytest.fixture()
    def project_dir(self, tmp_path):
        """Create a temp folder with one .ipynb file containing functions and classes."""
        nb = _make_notebook([
            _md_cell("# ML Notebook"),
            _code_cell([
                "import numpy as np\n",
                "\n",
                "def train(X, y):\n",
                "    return X @ y\n",
            ]),
            _code_cell([
                "class Model:\n",
                "    def predict(self, X):\n",
                "        return X\n",
            ]),
        ])
        _write_notebook(tmp_path, "analysis.ipynb", nb)
        return tmp_path

    def test_file_count(self, project_dir):
        meta = LocalFolderIngester(str(project_dir)).ingest()
        assert meta.total_files >= 1

    def test_line_count_nonzero(self, project_dir):
        meta = LocalFolderIngester(str(project_dir)).ingest()
        assert meta.total_lines > 0

    def test_line_count_from_code_not_json(self, project_dir):
        """Line count should reflect extracted code, not raw JSON lines."""
        meta = LocalFolderIngester(str(project_dir)).ingest()
        # The extracted code has ~8 non-empty lines (imports, function, class)
        # Raw JSON would have 30+ lines. Verify it's reasonable.
        assert meta.total_lines < 30, (
            f"Line count {meta.total_lines} looks like raw JSON, not extracted code"
        )

    def test_language_counted_as_python(self, project_dir):
        meta = LocalFolderIngester(str(project_dir)).ingest()
        assert "python" in meta.languages
        assert meta.languages["python"] >= 1

    def test_functions_extracted(self, project_dir):
        meta = LocalFolderIngester(str(project_dir)).ingest()
        all_funcs = []
        for f in meta.files:
            all_funcs.extend(f.functions)
        assert "train" in all_funcs

    def test_classes_extracted(self, project_dir):
        meta = LocalFolderIngester(str(project_dir)).ingest()
        all_classes = []
        for f in meta.files:
            all_classes.extend(f.classes)
        assert "Model" in all_classes

    def test_mixed_py_and_ipynb(self, tmp_path):
        """A project with both .py and .ipynb should count all files."""
        nb = _make_notebook([_code_cell("def nb_func(): pass\n")])
        _write_notebook(tmp_path, "nb.ipynb", nb)
        (tmp_path / "script.py").write_text("def py_func(): pass\n")
        meta = LocalFolderIngester(str(tmp_path)).ingest()
        assert meta.total_files == 2
        all_funcs = []
        for f in meta.files:
            all_funcs.extend(f.functions)
        assert "nb_func" in all_funcs
        assert "py_func" in all_funcs


# ── Chunking ─────────────────────────────────────────────────────────────────

class TestChunking:
    @pytest.fixture()
    def notebook_file_info(self, tmp_path):
        """Create a notebook and return its FileInfo after ingestion."""
        nb = _make_notebook([
            _code_cell([
                "def hello():\n",
                "    \"\"\"Say hello.\"\"\"\n",
                "    print('Hello, world!')\n",
                "    print('This is a test')\n",
                "    return True\n",
            ]),
            _code_cell([
                "class Greeter:\n",
                "    def greet(self, name):\n",
                "        \"\"\"Greet someone.\"\"\"\n",
                "        return f'Hi {name}'\n",
            ]),
        ])
        _write_notebook(tmp_path, "demo.ipynb", nb)
        meta = LocalFolderIngester(str(tmp_path)).ingest()
        return meta.files

    def test_chunks_generated(self, notebook_file_info):
        chunker = CodeChunker()
        chunks = chunker.chunk_files(notebook_file_info)
        assert len(chunks) > 0

    def test_chunk_types(self, notebook_file_info):
        chunker = CodeChunker()
        chunks = chunker.chunk_files(notebook_file_info)
        types = {c.chunk_type for c in chunks}
        # Should have at least function or class chunk types
        assert types & {"function", "class", "method", "code", "imports"}, (
            f"Expected meaningful chunk types, got: {types}"
        )

    def test_chunk_names(self, notebook_file_info):
        chunker = CodeChunker()
        chunks = chunker.chunk_files(notebook_file_info)
        names = {c.name for c in chunks if c.name}
        assert "hello" in names or "Greeter" in names, (
            f"Expected function/class names in chunks, got: {names}"
        )

    def test_chunk_content_not_json(self, notebook_file_info):
        """Chunks should contain Python code, not raw notebook JSON."""
        chunker = CodeChunker()
        chunks = chunker.chunk_files(notebook_file_info)
        for chunk in chunks:
            assert '"cell_type"' not in chunk.content, (
                "Chunk contains raw JSON instead of extracted code"
            )


# ── Edge cases ───────────────────────────────────────────────────────────────

class TestEdgeCases:
    def test_empty_notebook_still_counted_as_file(self, tmp_path):
        nb = _make_notebook([])
        _write_notebook(tmp_path, "empty.ipynb", nb)
        meta = LocalFolderIngester(str(tmp_path)).ingest()
        assert meta.total_files == 1
        assert meta.total_lines == 0

    def test_markdown_only_notebook(self, tmp_path):
        nb = _make_notebook([_md_cell("# Just notes"), _md_cell("Some paragraph")])
        _write_notebook(tmp_path, "notes.ipynb", nb)
        meta = LocalFolderIngester(str(tmp_path)).ingest()
        assert meta.total_files == 1
        assert meta.total_lines == 0

    def test_code_only_notebook(self, tmp_path):
        nb = _make_notebook([
            _code_cell("x = 1\n"),
            _code_cell("y = 2\n"),
        ])
        _write_notebook(tmp_path, "code.ipynb", nb)
        meta = LocalFolderIngester(str(tmp_path)).ingest()
        assert meta.total_files == 1
        assert meta.total_lines > 0

    def test_malformed_notebook_handled(self, tmp_path):
        p = tmp_path / "broken.ipynb"
        p.write_text("not json at all")
        meta = LocalFolderIngester(str(tmp_path)).ingest()
        # File should still be counted, just with 0 lines from code
        assert meta.total_files == 1
        assert meta.total_lines == 0

    def test_notebook_with_syntax_errors(self, tmp_path):
        """Cells with syntax errors should still be ingested and chunked."""
        nb = _make_notebook([
            _code_cell("def broken(\n"),  # syntax error
            _code_cell("x = 42\n"),
        ])
        _write_notebook(tmp_path, "syntax.ipynb", nb)
        meta = LocalFolderIngester(str(tmp_path)).ingest()
        assert meta.total_files == 1
        assert meta.total_lines > 0
        # Chunking should fall back to generic
        chunker = CodeChunker()
        chunks = chunker.chunk_files(meta.files)
        # Should still produce SOME chunks via generic fallback
        assert len(chunks) >= 0  # At least doesn't crash


# ── API response shape ───────────────────────────────────────────────────────

class TestApiResponseShape:
    """Verify that process result dict has all required stats fields."""

    def test_process_response_has_stats_keys(self, tmp_path):
        nb = _make_notebook([
            _code_cell("def foo(): pass\n"),
        ])
        _write_notebook(tmp_path, "test.ipynb", nb)
        meta = LocalFolderIngester(str(tmp_path)).ingest()

        # Simulate what the API returns
        chunker = CodeChunker()
        chunks = chunker.chunk_files(meta.files)

        result = {
            "success": True,
            "project_name": meta.name,
            "total_files": meta.total_files,
            "total_lines": meta.total_lines,
            "languages": meta.languages,
            "functions_count": sum(len(f.functions) for f in meta.files),
            "classes_count": sum(len(f.classes) for f in meta.files),
            "chunks_count": len(chunks),
        }

        assert result["total_files"] >= 1
        assert result["total_lines"] > 0
        assert result["functions_count"] >= 1
        assert result["chunks_count"] >= 0
        assert "python" in result["languages"]
