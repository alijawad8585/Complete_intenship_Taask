import importlib.util
import os
import unittest
from pathlib import Path
from unittest.mock import patch


PROJECT_ROOT = Path(__file__).resolve().parents[1]
MAIN_PATH = PROJECT_ROOT / "main.py"


def load_main_module():
    spec = importlib.util.spec_from_file_location("article_main", MAIN_PATH)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class GeminiProviderTests(unittest.TestCase):
    def setUp(self):
        self.module = load_main_module()
        self.original_google_key = os.environ.pop("GOOGLE_API_KEY", None)
        self.original_gemini_key = os.environ.pop("GEMINI_API_KEY", None)
        self.original_model = os.environ.pop("GEMINI_MODEL", None)

    def tearDown(self):
        os.environ.pop("GOOGLE_API_KEY", None)
        os.environ.pop("GEMINI_API_KEY", None)
        os.environ.pop("GEMINI_MODEL", None)
        if self.original_google_key is not None:
            os.environ["GOOGLE_API_KEY"] = self.original_google_key
        if self.original_gemini_key is not None:
            os.environ["GEMINI_API_KEY"] = self.original_gemini_key
        if self.original_model is not None:
            os.environ["GEMINI_MODEL"] = self.original_model

    def test_missing_api_key_names_gemini_environment_variables(self):
        with self.assertRaisesRegex(RuntimeError, "GOOGLE_API_KEY.*GEMINI_API_KEY"):
            self.module.create_llm()

    def test_google_api_key_is_preferred(self):
        os.environ["GOOGLE_API_KEY"] = "google-test-key"
        os.environ["GEMINI_API_KEY"] = "gemini-test-key"

        with patch.object(
            self.module,
            "ChatGoogleGenerativeAI",
            return_value="gemini-client",
        ) as constructor:
            result = self.module.create_llm()

        self.assertEqual(result, "gemini-client")
        constructor.assert_called_once()
        self.assertEqual(constructor.call_args.kwargs["google_api_key"], "google-test-key")

    def test_gemini_api_key_is_supported_as_fallback(self):
        os.environ["GEMINI_API_KEY"] = "gemini-test-key"

        with patch.object(
            self.module,
            "ChatGoogleGenerativeAI",
            return_value="gemini-client",
        ) as constructor:
            result = self.module.create_llm()

        self.assertEqual(result, "gemini-client")
        constructor.assert_called_once()
        self.assertEqual(constructor.call_args.kwargs["google_api_key"], "gemini-test-key")

    def test_custom_gemini_model_is_used(self):
        os.environ["GOOGLE_API_KEY"] = "google-test-key"
        os.environ["GEMINI_MODEL"] = "gemini-test-model"

        with patch.object(
            self.module,
            "ChatGoogleGenerativeAI",
            return_value="gemini-client",
        ) as constructor:
            self.module.create_llm()

        self.assertEqual(constructor.call_args.kwargs["model"], "gemini-test-model")


if __name__ == "__main__":
    unittest.main()
