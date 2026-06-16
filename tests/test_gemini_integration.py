"""
Tests for Google Gemini LLM Provider Integration
=================================================
Tests covering provider selection, env key loading, error handling,
and API endpoint config flow.
"""

import os
import sys
import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock

# Ensure project root is on sys.path
sys.path.insert(0, str(Path(__file__).parent.parent))


# ── Config tests ─────────────────────────────────────────────────────────────

class TestConfigGemini:
    """Tests for Gemini settings in app/config.py."""

    def test_resolve_api_key_gemini_from_env(self):
        """resolve_api_key returns GEMINI_API_KEY from environment."""
        with patch.dict(os.environ, {"GEMINI_API_KEY": "AIza_test123"}):
            import app.config as cfg
            cfg._settings_instance = None
            key = cfg.resolve_api_key("gemini")
            assert key == "AIza_test123"

    def test_resolve_api_key_gemini_fallback_google(self):
        """resolve_api_key falls back to GOOGLE_API_KEY when GEMINI_API_KEY absent."""
        import app.config as cfg

        mock_settings = MagicMock()
        mock_settings.gemini_api_key = None

        saved_gemini = os.environ.pop("GEMINI_API_KEY", None)
        saved_google = os.environ.pop("GOOGLE_API_KEY", None)
        try:
            os.environ["GOOGLE_API_KEY"] = "AIza_google"
            with patch.object(cfg, "get_settings", return_value=mock_settings):
                key = cfg.resolve_api_key("gemini")
                assert key == "AIza_google"
        finally:
            os.environ.pop("GOOGLE_API_KEY", None)
            if saved_gemini is not None:
                os.environ["GEMINI_API_KEY"] = saved_gemini
            if saved_google is not None:
                os.environ["GOOGLE_API_KEY"] = saved_google

    def test_resolve_api_key_gemini_ui_override(self):
        """UI-provided key takes priority over env."""
        from app.config import resolve_api_key
        key = resolve_api_key("gemini", ui_key="AIza_ui_key")
        assert key == "AIza_ui_key"

    def test_validate_api_key_gemini_missing(self):
        """Missing Gemini key returns clear error message."""
        from app.config import validate_api_key
        ok, msg = validate_api_key("gemini", None)
        assert not ok
        assert "GEMINI_API_KEY" in msg

    def test_validate_api_key_gemini_present(self):
        """Present Gemini key passes validation."""
        from app.config import validate_api_key
        ok, msg = validate_api_key("gemini", "AIza_valid")
        assert ok
        assert msg == ""

    def test_settings_accepts_gemini_provider(self):
        """Settings model accepts 'gemini' as llm_provider."""
        from app.config import Settings
        s = Settings(llm_provider="gemini", gemini_api_key="AIza_x")
        assert s.llm_provider == "gemini"
        assert s.gemini_model == "gemini-2.5-flash"

    def test_settings_rejects_openai(self):
        """Settings model no longer accepts 'openai'."""
        from app.config import Settings
        with pytest.raises(Exception):
            Settings(llm_provider="openai")

    def test_settings_rejects_huggingface(self):
        """Settings model no longer accepts 'huggingface'."""
        from app.config import Settings
        with pytest.raises(Exception):
            Settings(llm_provider="huggingface")


# ── Provider tests ───────────────────────────────────────────────────────────

class TestGeminiProvider:
    """Tests for backend/generation.py GeminiProvider."""

    def test_gemini_provider_missing_key_raises(self):
        """GeminiProvider raises RuntimeError when no key is set."""
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("GEMINI_API_KEY", None)
            os.environ.pop("GOOGLE_API_KEY", None)
            from backend.generation import GeminiProvider
            with pytest.raises(RuntimeError, match="GEMINI_API_KEY"):
                GeminiProvider(api_key=None)

    def test_gemini_provider_init_with_key(self):
        """GeminiProvider initializes successfully with a key."""
        from backend.generation import GeminiProvider
        p = GeminiProvider(api_key="AIza_test")
        assert p.model == "gemini-2.5-flash"
        assert p.api_key == "AIza_test"

    def test_gemini_provider_custom_model(self):
        """GeminiProvider accepts a custom model name."""
        from backend.generation import GeminiProvider
        p = GeminiProvider(api_key="AIza_test", model="gemini-2.5-pro")
        assert p.model == "gemini-2.5-pro"

    def test_gemini_provider_generate_success(self):
        """GeminiProvider.generate returns content on success."""
        from backend.generation import GeminiProvider
        p = GeminiProvider(api_key="AIza_test")

        mock_response = MagicMock()
        mock_response.text = "Generated documentation"

        mock_client = MagicMock()
        mock_client.models.generate_content.return_value = mock_response
        p._client = mock_client

        result = p.generate("Write a README")
        assert result == "Generated documentation"
        mock_client.models.generate_content.assert_called_once()

    def test_gemini_provider_generate_auth_error(self):
        """GeminiProvider raises on invalid API key."""
        from backend.generation import GeminiProvider
        p = GeminiProvider(api_key="AIza_bad")

        mock_client = MagicMock()
        mock_client.models.generate_content.side_effect = Exception("401 invalid api_key")
        p._client = mock_client

        with pytest.raises(RuntimeError, match="Invalid Gemini API key"):
            p.generate("test")

    def test_gemini_provider_generate_rate_limit(self):
        """GeminiProvider raises on rate limit."""
        from backend.generation import GeminiProvider
        p = GeminiProvider(api_key="AIza_test")

        mock_client = MagicMock()
        mock_client.models.generate_content.side_effect = Exception("429 quota exceeded")
        p._client = mock_client

        with pytest.raises(RuntimeError, match="rate limit"):
            p.generate("test")

    def test_gemini_provider_generate_generic_error(self):
        """GeminiProvider raises RuntimeError on generic failure."""
        from backend.generation import GeminiProvider
        p = GeminiProvider(api_key="AIza_test")

        mock_client = MagicMock()
        mock_client.models.generate_content.side_effect = Exception("something went wrong")
        p._client = mock_client

        with pytest.raises(RuntimeError, match="Gemini generation failed"):
            p.generate("test")


# ── DocumentationGenerator factory tests ─────────────────────────────────────

class TestGeneratorGeminiFactory:
    """Tests for Gemini in provider factory."""

    def test_create_gemini_provider(self):
        """Factory creates GeminiProvider when provider='gemini'."""
        from backend.generation import DocumentationGenerator, GeminiProvider
        gen = DocumentationGenerator(provider="gemini", api_key="AIza_test")
        assert isinstance(gen.provider, GeminiProvider)

    def test_openai_provider_raises(self):
        """Factory raises ValueError for removed 'openai' provider."""
        from backend.generation import DocumentationGenerator
        with pytest.raises(ValueError, match="Unknown provider"):
            DocumentationGenerator(provider="openai")

    def test_huggingface_provider_raises(self):
        """Factory raises ValueError for removed 'huggingface' provider."""
        from backend.generation import DocumentationGenerator
        with pytest.raises(ValueError, match="Unknown provider"):
            DocumentationGenerator(provider="huggingface")


# ── API endpoint tests ───────────────────────────────────────────────────────

class TestAPIGemini:
    """Tests for Gemini-related API endpoints."""

    def test_provider_info_returns_gemini_status(self):
        """provider-info endpoint reports gemini key status."""
        from fastapi.testclient import TestClient
        from app.api import app

        client = TestClient(app)
        resp = client.get("/api/provider-info")
        assert resp.status_code == 200
        data = resp.json()
        assert "gemini_key_set" in data
        assert "default_gemini_model" in data
        assert data["default_gemini_model"] == "gemini-2.5-flash"

    def test_provider_info_no_openai(self):
        """provider-info no longer includes openai_key_set."""
        from fastapi.testclient import TestClient
        from app.api import app

        client = TestClient(app)
        resp = client.get("/api/provider-info")
        data = resp.json()
        assert "openai_key_set" not in data

    def test_generate_gemini_missing_key_returns_400(self):
        """Generate with gemini and no key returns 400."""
        from fastapi.testclient import TestClient
        from app.api import app
        import app.config as cfg

        cfg._settings_instance = None
        saved_gemini = os.environ.pop("GEMINI_API_KEY", None)
        saved_google = os.environ.pop("GOOGLE_API_KEY", None)
        try:
            client = TestClient(app)
            resp = client.post("/api/generate", json={
                "doc_type": "README",
                "llm_provider": "gemini",
            })
            assert resp.status_code == 400
            detail = resp.json()["detail"]
            assert "project" in detail.lower() or "GEMINI_API_KEY" in detail
        finally:
            if saved_gemini is not None:
                os.environ["GEMINI_API_KEY"] = saved_gemini
            if saved_google is not None:
                os.environ["GOOGLE_API_KEY"] = saved_google
            cfg._settings_instance = None

    def test_process_defaults_to_ollama(self):
        """ProcessRequest defaults to ollama provider."""
        from app.api import ProcessRequest
        req = ProcessRequest()
        assert req.llm_provider == "ollama"

    def test_generate_request_has_gemini_model(self):
        """GenerateRequest accepts gemini_model field."""
        from app.api import GenerateRequest
        req = GenerateRequest(
            doc_type="README",
            llm_provider="gemini",
            gemini_model="gemini-2.5-pro",
        )
        assert req.gemini_model == "gemini-2.5-pro"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
