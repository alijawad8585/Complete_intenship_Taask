import unittest
from pathlib import Path

from main import load_config


class MainConfigTests(unittest.TestCase):
    def test_load_config_returns_environment_values(self):
        config = load_config(
            {
                "GROQ_API_KEY": "test-key",
                "GROQ_MODEL": "test-tool-model",
                "STUDENT_DB_PATH": "data/demo.sqlite3",
            }
        )

        self.assertEqual(
            config,
            ("test-key", "test-tool-model", Path("data/demo.sqlite3")),
        )

    def test_load_config_requires_api_key_and_model(self):
        with self.assertRaisesRegex(ValueError, "GROQ_API_KEY"):
            load_config({"GROQ_MODEL": "test-tool-model"})

        with self.assertRaisesRegex(ValueError, "GROQ_MODEL"):
            load_config({"GROQ_API_KEY": "test-key"})


if __name__ == "__main__":
    unittest.main()
