# Student Search Agent

A small terminal demonstration of agentic tool calling. The Groq model can request the `search_student` function; Python runs that function against a local SQLite database, returns only the matching synthetic student record to the model, and prints the final answer.

The database contains 10 fictional students and three fictional faculty members. Their email addresses use the reserved `.invalid` domain. The student and faculty tables are independent.

## Setup

1. Use Python 3.10 or later.
2. Install dependencies:

   ```powershell
   python -m pip install -r requirements.txt
   ```

3. Copy `.env.example` to `.env`, then set your own `GROQ_API_KEY` and a `GROQ_MODEL` that supports tool calling. Do not commit or share `.env`.
4. Optionally change `STUDENT_DB_PATH`; it defaults to `students.db`.

## Run

```powershell
python main.py
```

Ask a question such as `Find the student with registration number STU-2026-001`. The terminal displays the model's function request, the database tool result, and then the model's final answer. Type `exit` to stop.

## Test

```powershell
python -m unittest discover -s tests -v
```

The tests use temporary SQLite databases and a fake Groq client, so they do not call the network. Running the actual agent requires a valid Groq API key and a tool-calling model.
