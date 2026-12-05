"""Registry tests — no API keys needed, no network."""
import os
import tempfile
import unittest
from unittest import mock

from codereview.config import get_provider, list_models

KEY_VARS = ["MUSE_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY", "ANTHROPIC_API_KEY",
            "AWS_BEARER_TOKEN_BEDROCK", "MOONSHOT_API_KEY", "OPENAI_COMPATIBLE_API_KEY"]


class TestRegistry(unittest.TestCase):
    def test_list_models_works_without_keys(self):
        env = {k: "" for k in KEY_VARS}
        with mock.patch.dict(os.environ, env, clear=True):
            models = list_models()
        names = {m.name for m in models}
        self.assertTrue({"muse", "gemini", "claude", "ergo", "kimi", "generic"} <= names)
        self.assertTrue(all(not m.configured for m in models))

    def test_list_models_marks_configured_when_key_set(self):
        with mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "sk-test"}, clear=True):
            by_name = {m.name: m for m in list_models()}
        self.assertTrue(by_name["claude"].configured)
        self.assertFalse(by_name["gemini"].configured)

    def test_unknown_model_raises_with_valid_list(self):
        with self.assertRaises(ValueError) as ctx:
            get_provider("not-a-model")
        self.assertIn("claude", str(ctx.exception))
        self.assertIn("ergo", str(ctx.exception))

    def test_get_provider_builds_adapters_without_keys(self):
        # Building must not require a key; only *using* it does.
        for name in ("muse", "gemini", "claude", "ergo", "kimi", "generic"):
            provider = get_provider(name)
            self.assertEqual(provider.name, name)

    def test_config_file_adds_openai_compatible_model(self):
        yaml_text = (
            "models:\n"
            "  - name: deepseek\n"
            "    provider: openai-compatible\n"
            "    model: deepseek-chat\n"
            "    base_url: https://api.deepseek.com/v1\n"
            "    api_key_env: DEEPSEEK_API_KEY\n"
        )
        with tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=False) as fh:
            fh.write(yaml_text)
            path = fh.name
        try:
            with mock.patch.dict(os.environ, {"DEEPSEEK_API_KEY": "x"}, clear=True):
                models = {m.name: m for m in list_models(config_path=path)}
            self.assertIn("deepseek", models)
            self.assertEqual(models["deepseek"].model, "deepseek-chat")
            provider = get_provider("deepseek", config_path=path)
            self.assertEqual(provider.model, "deepseek-chat")
        finally:
            os.unlink(path)

    def test_env_model_override_shows_in_list(self):
        with mock.patch.dict(os.environ, {"ANTHROPIC_MODEL": "claude-opus-4-5"}, clear=True):
            by_name = {m.name: m for m in list_models()}
        self.assertEqual(by_name["claude"].model, "claude-opus-4-5")


if __name__ == "__main__":
    unittest.main()
