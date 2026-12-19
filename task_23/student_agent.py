import json
import sqlite3
from typing import TYPE_CHECKING

from student_db import search_student

if TYPE_CHECKING:
    from groq import Groq


MAX_TOOL_ROUNDS = 8
STUDENT_SEARCH_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "search_student",
            "description": "Look up one student using their registration number.",
            "parameters": {
                "type": "object",
                "properties": {
                    "registration_no": {
                        "type": "string",
                        "description": "The student's exact registration number.",
                    }
                },
                "required": ["registration_no"],
                "additionalProperties": False,
            },
        },
    }
]


def execute_tool(
    conn: sqlite3.Connection,
    name: str,
    arguments: dict[str, object],
) -> dict[str, object]:
    """Validate and execute a registered student lookup tool."""
    if name != "search_student":
        return {"error": f"Unknown tool: {name}"}

    registration_no = arguments.get("registration_no")
    if not isinstance(registration_no, str) or not registration_no.strip():
        return {"error": "registration_no must be a non-empty string"}

    student = search_student(conn, registration_no.strip())
    if student is None:
        return {
            "found": False,
            "message": (
                "No student found for registration number "
                f"{registration_no.strip()}"
            ),
        }
    return {"found": True, "student": student}


def run_agent(
    client: "Groq",
    model: str,
    conn: sqlite3.Connection,
    question: str,
) -> str:
    """Run a bounded model-tool-model loop for student lookups."""
    messages = [
        {
            "role": "system",
            "content": (
                "You are a student lookup assistant. Use search_student when "
                "the user asks for student information by registration number. "
                "Only report details returned by the tool. If the tool says "
                "the record was not found, say so without inventing details."
            ),
        },
        {"role": "user", "content": question},
    ]

    for _ in range(MAX_TOOL_ROUNDS):
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            tools=STUDENT_SEARCH_TOOLS,
            tool_choice="auto",
            temperature=0.1,
            max_completion_tokens=1000,
        )
        assistant_message = response.choices[0].message
        messages.append(assistant_message.model_dump(exclude_none=True))

        if not assistant_message.tool_calls:
            if assistant_message.content is None:
                raise RuntimeError("The model returned no final answer.")
            return assistant_message.content

        for tool_call in assistant_message.tool_calls:
            name = tool_call.function.name
            print(f"Tool call requested: {name}")
            print(f"Tool call id: {tool_call.id}")

            try:
                arguments = json.loads(tool_call.function.arguments or "{}")
                if not isinstance(arguments, dict):
                    raise ValueError("Function arguments must be a JSON object.")
                result = execute_tool(conn, name, arguments)
            except json.JSONDecodeError:
                result = {"error": "Function arguments must be valid JSON"}
            except ValueError as error:
                result = {"error": str(error)}

            result_json = json.dumps(result, ensure_ascii=False)
            print(f"Tool result: {result_json}")
            messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": result_json,
                }
            )

    return "Maximum tool call rounds reached."
