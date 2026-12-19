import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from student_agent import execute_tool, run_agent
from student_db import initialize_database, seed_sample_data


def make_tool_response(registration_no):
    tool_call = SimpleNamespace(
        id="call-1",
        function=SimpleNamespace(
            name="search_student",
            arguments=json.dumps({"registration_no": registration_no}),
        ),
    )
    return SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=FakeAssistantMessage(content=None, tool_calls=[tool_call])
            )
        ]
    )


class FakeAssistantMessage:
    def __init__(self, content, tool_calls=None):
        self.content = content
        self.tool_calls = tool_calls or []

    def model_dump(self, exclude_none=True):
        message = {"role": "assistant"}
        if self.content is not None or not exclude_none:
            message["content"] = self.content
        if self.tool_calls:
            message["tool_calls"] = [
                {
                    "id": tool_call.id,
                    "type": "function",
                    "function": {
                        "name": tool_call.function.name,
                        "arguments": tool_call.function.arguments,
                    },
                }
                for tool_call in self.tool_calls
            ]
        return message


class FakeGroqClient:
    def __init__(self, responses=None, repeated_response=None):
        self.responses = list(responses or [])
        self.repeated_response = repeated_response
        self.requests = []
        self.chat = SimpleNamespace(
            completions=SimpleNamespace(create=self.create)
        )

    def create(self, **request):
        self.requests.append(request)
        if self.responses:
            return self.responses.pop(0)
        if self.repeated_response is not None:
            return self.repeated_response
        raise AssertionError("Unexpected Groq request")


class StudentAgentTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        db_path = Path(self.temp_dir.name) / "students.sqlite3"
        self.connection = initialize_database(db_path)
        self.addCleanup(self.connection.close)
        seed_sample_data(self.connection)

    def test_execute_tool_searches_by_registration_number(self):
        result = execute_tool(
            self.connection,
            "search_student",
            {"registration_no": "STU-2026-001"},
        )
        self.assertEqual(
            result,
            {
                "found": True,
                "student": {
                    "registration_no": "STU-2026-001",
                    "name": "Maya Chen",
                    "email": "maya.chen@student.example.invalid",
                },
            },
        )

    def test_execute_tool_rejects_unknown_tool(self):
        result = execute_tool(self.connection, "delete_student", {})
        self.assertEqual(
            result,
            {"error": "Unknown tool: delete_student"},
        )

    def test_execute_tool_rejects_invalid_registration_number(self):
        result = execute_tool(
            self.connection,
            "search_student",
            {"registration_no": 123},
        )
        self.assertEqual(
            result,
            {"error": "registration_no must be a non-empty string"},
        )

    def test_run_agent_dispatches_tool_and_uses_tool_result(self):
        final_message = FakeAssistantMessage(
            content="Maya Chen is registered as STU-2026-001."
        )
        client = FakeGroqClient(
            responses=[
                make_tool_response("STU-2026-001"),
                SimpleNamespace(
                    choices=[SimpleNamespace(message=final_message)]
                ),
            ]
        )
        output = io.StringIO()

        with contextlib.redirect_stdout(output):
            answer = run_agent(
                client,
                "test-tool-model",
                self.connection,
                "Find student STU-2026-001",
            )

        self.assertEqual(answer, "Maya Chen is registered as STU-2026-001.")
        self.assertEqual(client.requests[0]["model"], "test-tool-model")
        tool_messages = [
            message
            for message in client.requests[1]["messages"]
            if message["role"] == "tool"
        ]
        self.assertEqual(len(tool_messages), 1)
        tool_result = json.loads(tool_messages[0]["content"])
        self.assertEqual(tool_result["student"]["name"], "Maya Chen")
        self.assertNotIn("STU-2026-002", tool_messages[0]["content"])
        self.assertIn("Tool call requested: search_student", output.getvalue())
        self.assertIn("Tool result:", output.getvalue())

    def test_agent_reports_missing_student(self):
        final_message = FakeAssistantMessage(content="No matching student found.")
        client = FakeGroqClient(
            responses=[
                make_tool_response("STU-UNKNOWN"),
                SimpleNamespace(
                    choices=[SimpleNamespace(message=final_message)]
                ),
            ]
        )

        answer = run_agent(
            client,
            "test-tool-model",
            self.connection,
            "Find student STU-UNKNOWN",
        )

        self.assertEqual(answer, "No matching student found.")
        tool_messages = [
            message
            for message in client.requests[1]["messages"]
            if message["role"] == "tool"
        ]
        self.assertEqual(
            json.loads(tool_messages[0]["content"]),
            {
                "found": False,
                "message": "No student found for registration number STU-UNKNOWN",
            },
        )

    def test_run_agent_stops_after_eight_tool_rounds(self):
        client = FakeGroqClient(
            repeated_response=make_tool_response("STU-UNKNOWN")
        )

        answer = run_agent(
            client,
            "test-tool-model",
            self.connection,
            "Find student STU-UNKNOWN",
        )

        self.assertEqual(len(client.requests), 8)
        self.assertEqual(answer, "Maximum tool call rounds reached.")


if __name__ == "__main__":
    unittest.main()
