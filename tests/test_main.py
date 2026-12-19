import os
import sys
import types
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def stub_module(name, **attributes):
    module = types.ModuleType(name)
    for attribute, value in attributes.items():
        setattr(module, attribute, value)
    return module


dotenv_module = stub_module("dotenv", load_dotenv=lambda: None)
groq_module = stub_module("groq", Groq=lambda **kwargs: SimpleNamespace(**kwargs))
mcp_module = stub_module(
    "mcp",
    ClientSession=object,
    StdioServerParameters=object,
)
mcp_module.__path__ = []
mcp_client_module = stub_module("mcp.client")
mcp_client_module.__path__ = []
mcp_stdio_module = stub_module("mcp.client.stdio", stdio_client=lambda *args: None)
with patch.dict(
    sys.modules,
    {
        "dotenv": dotenv_module,
        "groq": groq_module,
        "mcp": mcp_module,
        "mcp.client": mcp_client_module,
        "mcp.client.stdio": mcp_stdio_module,
    },
):
    with patch.dict(
        os.environ,
        {"GROQ_API_KEY": "test-key", "FIRECRAWL_API_KEY": "test-key"},
    ):
        import task_23.AI_Web_Search_Agent.main_updated as main


class DiscoverToolsTests(unittest.TestCase):
    def test_converts_mcp_tool_schema_to_groq_function_tool(self):
        schema = {
            "type": "object",
            "properties": {"query": {"type": "string"}},
        }
        tool = SimpleNamespace(
            name="firecrawl_search",
            description="Search the web",
            input_schema=schema,
        )

        tools_by_name, groq_tools, search_name, scrape_name = (
            main.discover_tools([tool])
        )

        self.assertEqual(tools_by_name, {"firecrawl_search": tool})
        self.assertEqual(
            groq_tools,
            [
                {
                    "type": "function",
                    "function": {
                        "name": "firecrawl_search",
                        "description": "Search the web",
                        "parameters": schema,
                    },
                }
            ],
        )
        self.assertEqual(search_name, "firecrawl_search")
        self.assertIsNone(scrape_name)


if __name__ == "__main__":
    unittest.main()
