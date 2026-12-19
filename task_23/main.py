import os
from collections.abc import Mapping
from pathlib import Path

from student_agent import run_agent
from student_db import initialize_database, seed_sample_data


def load_config(
    environ: Mapping[str, str],
) -> tuple[str, str, Path]:
    api_key = environ.get("GROQ_API_KEY", "").strip()
    model = environ.get("GROQ_MODEL", "").strip()
    db_path = environ.get("STUDENT_DB_PATH", "students.db").strip()
    missing = []
    if not api_key:
        missing.append("GROQ_API_KEY")
    if not model:
        missing.append("GROQ_MODEL")
    if missing:
        raise ValueError(
            "Set the required environment variable(s): "
            + ", ".join(missing)
        )
    return api_key, model, Path(db_path or "students.db").expanduser()


def main() -> None:
    from dotenv import load_dotenv
    from groq import Groq

    load_dotenv()
    api_key, model, db_path = load_config(os.environ)
    connection = initialize_database(db_path)
    try:
        seed_sample_data(connection)
        client = Groq(api_key=api_key)
        print("Student search agent ready.")
        print("Ask about a student using their registration number; type 'exit' to quit.")

        while True:
            question = input("\nAsk the agent: ").strip()
            if question.lower() in {"exit", "quit", "q"}:
                print("Goodbye.")
                break
            if not question:
                continue

            answer = run_agent(client, model, connection, question)
            print(f"\nFinal answer: {answer}")
    finally:
        connection.close()


if __name__ == "__main__":
    main()
