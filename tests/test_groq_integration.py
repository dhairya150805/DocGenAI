"""
Tests for Groq LLM Provider Integration
========================================
Tests covering provider selection, env key loading, error handling,
and frontend config flow.
"""

import os
import sys
import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock

# Ensure project root is on sys.path
sys.path.insert(0, str(Path(__file__).parent.parent))


# ── Config tests ─────────────────────────────────────────────────────────────

class TestConfigGroq:
    """Tests for Groq settings in app/config.py."""

    def test_resolve_api_key_groq_from_env(self):
        """resolve_api_key returns GROQ_API_KEY from environment."""
        with patch.dict(os.environ, {"GROQ_API_KEY": "gsk_test123"}):
            # Force fresh settings
            import app.config as cfg
            cfg._settings_instance = None
            key = cfg.resolve_api_key("groq")
            assert key == "gsk_test123"

    def test_resolve_api_key_groq_ui_override(self):
        """UI-provided key takes priority over env."""
        from app.config import resolve_api_key
        key = resolve_api_key("groq", ui_key="gsk_ui_key")
        assert key == "gsk_ui_key"

    def test_validate_api_key_groq_missing(self):
        """Missing Groq key returns clear error message."""
        from app.config import validate_api_key
        ok, msg = validate_api_key("groq", None)
        assert not ok
        assert "GROQ_API_KEY" in msg

    def test_validate_api_key_groq_present(self):
        """Present Groq key passes validation."""
        from app.config import validate_api_key
        ok, msg = validate_api_key("groq", "gsk_valid")
        assert ok
        assert msg == ""

    def test_validate_api_key_ollama_no_key_needed(self):
        """Ollama still doesn't require a key."""
        from app.config import validate_api_key
        ok, msg = validate_api_key("ollama", None)
        assert ok

    def test_settings_accepts_groq_provider(self):
        """Settings model accepts 'groq' as llm_provider."""
        from app.config import Settings
        s = Settings(llm_provider="groq", groq_api_key="gsk_x")
        assert s.llm_provider == "groq"
        assert s.groq_model == "llama-3.3-70b-versatile"


# ── Provider tests ───────────────────────────────────────────────────────────

class TestGroqProvider:
    """Tests for backend/generation.py GroqProvider."""

    def test_groq_provider_missing_key_raises(self):
        """GroqProvider raises RuntimeError when no key is set."""
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("GROQ_API_KEY", None)
            from backend.generation import GroqProvider
            with pytest.raises(RuntimeError, match="GROQ_API_KEY"):
                GroqProvider(api_key=None)

    def test_groq_provider_init_with_key(self):
        """GroqProvider initializes successfully with a key."""
        from backend.generation import GroqProvider
        p = GroqProvider(api_key="gsk_test")
        assert p.model == "llama-3.3-70b-versatile"
        assert p.api_key == "gsk_test"

    def test_groq_provider_custom_model(self):
        """GroqProvider accepts a custom model name."""
        from backend.generation import GroqProvider
        p = GroqProvider(api_key="gsk_test", model="mixtral-8x7b-32768")
        assert p.model == "mixtral-8x7b-32768"

    @patch("requests.post")
    def test_groq_provider_generate_success(self, mock_post):
        """GroqProvider.generate returns content on success."""
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "choices": [{"message": {"content": "Generated docs"}}]
        }
        mock_resp.raise_for_status = MagicMock()
        mock_post.return_value = mock_resp

        from backend.generation import GroqProvider
        p = GroqProvider(api_key="gsk_test")
        result = p.generate("Write a README")
        assert result == "Generated docs"
        mock_post.assert_called_once()

    @patch("requests.post")
    def test_groq_provider_generate_401(self, mock_post):
        """GroqProvider raises on invalid API key (401)."""
        mock_resp = MagicMock()
        mock_resp.status_code = 401
        mock_post.return_value = mock_resp

        from backend.generation import GroqProvider
        p = GroqProvider(api_key="gsk_bad")
        with pytest.raises(RuntimeError, match="Invalid Groq API key"):
            p.generate("test")

    @patch("requests.post")
    def test_groq_provider_generate_429(self, mock_post):
        """GroqProvider raises on rate limit (429)."""
        mock_resp = MagicMock()
        mock_resp.status_code = 429
        mock_post.return_value = mock_resp

        from backend.generation import GroqProvider
        p = GroqProvider(api_key="gsk_test")
        with pytest.raises(RuntimeError, match="rate limit"):
            p.generate("test")

    @patch("requests.post")
    def test_groq_provider_generate_connection_error(self, mock_post):
        """GroqProvider raises on connection error."""
        import requests as req_lib
        mock_post.side_effect = req_lib.exceptions.ConnectionError("no network")

        from backend.generation import GroqProvider
        p = GroqProvider(api_key="gsk_test")
        with pytest.raises(RuntimeError, match="Cannot connect"):
            p.generate("test")


# ── DocumentationGenerator factory tests ─────────────────────────────────────

class TestGeneratorFactory:
    """Tests for provider factory in DocumentationGenerator."""

    def test_create_groq_provider(self):
        """Factory creates GroqProvider when provider='groq'."""
        from backend.generation import DocumentationGenerator
        gen = DocumentationGenerator(provider="groq", api_key="gsk_test")
        from backend.generation import GroqProvider
        assert isinstance(gen.provider, GroqProvider)

    def test_create_ollama_provider(self):
        """Factory still creates OllamaProvider."""
        from backend.generation import DocumentationGenerator, OllamaProvider
        gen = DocumentationGenerator(provider="ollama")
        assert isinstance(gen.provider, OllamaProvider)

    def test_unknown_provider_raises(self):
        """Factory raises ValueError on unknown provider."""
        from backend.generation import DocumentationGenerator
        with pytest.raises(ValueError, match="Unknown provider"):
            DocumentationGenerator(provider="nonexistent")


# ── API endpoint tests ───────────────────────────────────────────────────────

class TestAPIProviderInfo:
    """Tests for /api/provider-info endpoint."""

    def test_provider_info_returns_groq_status(self):
        """provider-info endpoint reports groq key status."""
        from fastapi.testclient import TestClient
        from app.api import app

        client = TestClient(app)
        resp = client.get("/api/provider-info")
        assert resp.status_code == 200
        data = resp.json()
        assert "groq_key_set" in data
        assert "default_groq_model" in data
        assert data["default_groq_model"] == "llama-3.3-70b-versatile"

    def test_generate_groq_missing_key_returns_400(self):
        """Generate with groq and no key returns 400 (either no-project or missing-key)."""
        from fastapi.testclient import TestClient
        from app.api import app
        import app.config as cfg

        # Clear settings cache and env
        cfg._settings_instance = None
        saved = os.environ.pop("GROQ_API_KEY", None)
        try:
            client = TestClient(app)
            resp = client.post("/api/generate", json={
                "doc_type": "README",
                "llm_provider": "groq",
            })
            assert resp.status_code == 400
            detail = resp.json()["detail"]
            # Either no project processed or missing key - both are valid 400s
            assert "project" in detail.lower() or "GROQ_API_KEY" in detail
        finally:
            if saved is not None:
                os.environ["GROQ_API_KEY"] = saved
            cfg._settings_instance = None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
