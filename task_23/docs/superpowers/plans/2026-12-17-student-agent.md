# Student Agent Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a terminal demo that visibly shows a Groq agent requesting a student lookup function, Python querying local SQLite, and the model answering from the returned record.

**Architecture:** `student_db.py` owns SQLite schema, synthetic seed data, and parameterized lookups. `student_agent.py` exposes and dispatches the `search_student` function and runs the Groq tool-call loop; `main.py` loads environment configuration and starts the interactive demo.

**Tech Stack:** Python, standard-library `sqlite3` and `unittest`, Groq Python SDK, python-dotenv.

**Spec:** `docs/superpowers/specs/2026-12-17-student-agent-design.md`

## Global Constraints

- Use Python and the standard-library `sqlite3` module for storage.
- Seed 10 fictional students with names, unique registration numbers, and non-deliverable `.invalid` email addresses.
- Seed three fictional faculty records with names, addresses, and non-deliverable `.invalid` email addresses.
- Keep the student and faculty tables independent; no student-to-faculty relationship is required.
- The database query must use parameters rather than string interpolation.
- Read the Groq API key and model selection from environment configuration. Never include credentials in source.
- SQLite and synthetic seed data run locally; only the question and matching synthetic student result are sent to Groq.
- Seed the database idempotently so rerunning the demo does not duplicate records.
- The app must report missing API configuration explicitly and must not silently fall back to a fake model answer.

## Review Focus

- Unknown registration numbers must return a clear not-found result; pin this in `test_search_student_returns_none_for_unknown_registration` and `test_agent_reports_missing_student`.
- SQL metacharacters in a registration number must not alter or broaden the query; pin this in `test_search_student_treats_registration_as_data`.
- Repeated database initialization and seeding must leave exactly 10 students and three faculty records; pin this in `test_seed_sample_data_is_idempotent`.
- Unknown tool names and malformed tool arguments must return an explicit tool error rather than executing arbitrary database operations; pin this in `test_execute_tool_rejects_unknown_tool` and `test_execute_tool_rejects_invalid_registration_number`.
- Repeated model tool-call responses must not create an unbounded loop; pin this in `test_run_agent_stops_after_eight_tool_rounds`.
- Missing Groq configuration must fail before making a model request; pin this in `test_load_config_requires_api_key_and_model`.

---

### Task 1: Create the SQLite student and faculty database

**Files:**
- Create: `student_db.py`
- Test: `tests/test_student_db.py`

**Interfaces:**
- Produces `initialize_database(db_path: str | Path) -> sqlite3.Connection`, which creates the schema and returns an open connection.
- Produces `seed_sample_data(conn: sqlite3.Connection) -> None`, which inserts the fixed synthetic sample records idempotently.
- Produces `search_student(conn: sqlite3.Connection, registration_no: str) -> dict[str, str] | None`.

- [ ] **Step 1: Write failing database tests**

Add tests named `test_initialize_database_creates_independent_tables`, `test_seed_sample_data_is_idempotent`, `test_search_student_returns_matching_record`, `test_search_student_returns_none_for_unknown_registration`, and `test_search_student_treats_registration_as_data`. Use a temporary database. Assert the exact table columns, 10 student rows, three faculty rows, one correct record for a known registration number, `None` for an unknown number, and no broadened result for a value such as `"' OR 1=1 --"`.

- [ ] **Step 2: Run the tests and verify the expected failure**

Run: `python -m unittest discover -s tests -p "test_student_db.py" -v`

Expected: FAIL because `student_db.py` and the tested functions do not exist yet.

- [ ] **Step 3: Implement the database interface**

In `student_db.py`, create `students(registration_no TEXT PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL)` and `faculty(id INTEGER PRIMARY KEY, name TEXT NOT NULL, address TEXT NOT NULL, email TEXT NOT NULL)`. Use 10 stable fictional student rows and three fictional faculty rows with `.invalid` emails. Use `INSERT OR IGNORE` for repeatable seeding and a SQL placeholder for the registration-number lookup.

- [ ] **Step 4: Run the database tests**

Run: `python -m unittest discover -s tests -p "test_student_db.py" -v`

Expected: PASS for all database tests.

### Task 2: Implement and test the visible Groq tool-call cycle

**Files:**
- Create: `student_agent.py`
- Test: `tests/test_student_agent.py`

**Interfaces:**
- Consumes: `search_student(conn, registration_no)` from Task 1.
- Produces `execute_tool(conn: sqlite3.Connection, name: str, arguments: dict[str, object]) -> dict[str, object]`.
- Produces `run_agent(client: Groq, model: str, conn: sqlite3.Connection, question: str) -> str`.

- [ ] **Step 1: Write failing tool-dispatch tests**

Add tests named `test_execute_tool_searches_by_registration_number`, `test_execute_tool_rejects_unknown_tool`, and `test_execute_tool_rejects_invalid_registration_number`. Assert that only `search_student` is callable, valid arguments return only the matching student fields, and invalid calls return a structured error.

- [ ] **Step 2: Run the tests and verify the expected failure**

Run: `python -m unittest discover -s tests -p "test_student_agent.py" -v`

Expected: FAIL because `student_agent.py` and `execute_tool` do not exist yet.

- [ ] **Step 3: Implement the registered function and safe dispatcher**

Define one Groq function tool named `search_student` with a required string argument `registration_no`. Implement `execute_tool` to validate the tool name and argument type, call the database lookup, and return either the matching student record or a structured not-found/error result.

- [ ] **Step 4: Write failing agent-loop tests with a fake Groq client**

Add `test_run_agent_dispatches_tool_and_uses_tool_result`, `test_agent_reports_missing_student`, and `test_run_agent_stops_after_eight_tool_rounds`. The fake client first returns a `search_student` tool call and then a final response. Assert the returned answer is the fake final response, the matching row is sent back as a tool result, and captured terminal output shows the tool request and result. For the missing student, assert the not-found tool result is sent back to the model. For repeated tool calls, assert the agent stops after eight model rounds with an explicit limit message.

- [ ] **Step 5: Run the agent tests and verify the expected failure**

Run: `python -m unittest discover -s tests -p "test_student_agent.py" -v`

Expected: FAIL because `run_agent` does not yet execute the model/tool/model sequence.

- [ ] **Step 6: Implement the Groq tool-call loop**

In `run_agent`, submit the question and tool schema to Groq, dispatch each returned function call through `execute_tool`, append the result as a tool message, and continue until the model returns a final answer or eight model rounds complete. Print the requested tool, its execution, and the tool result without printing credentials or the full database.

- [ ] **Step 7: Run the agent tests**

Run: `python -m unittest discover -s tests -p "test_student_agent.py" -v`

Expected: PASS without network access.

### Task 3: Add configuration, terminal entry point, and run instructions

**Files:**
- Create: `main.py`
- Create: `tests/test_main.py`
- Create: `requirements.txt`
- Create: `.env.example`
- Create: `.gitignore`
- Create: `README.md`

**Interfaces:**
- Consumes: `initialize_database`, `seed_sample_data`, and `run_agent` from Tasks 1 and 2.
- Produces `load_config(environ: Mapping[str, str]) -> tuple[str, str, Path]`, returning the API key, model id, and database path or raising a clear `ValueError`.
- Produces `main() -> None`, which initializes the database, seeds records, and runs an input loop until the user enters `exit`, passing the configured model id to `run_agent`.

- [ ] **Step 1: Write failing configuration tests**

Add `test_load_config_returns_environment_values` and `test_load_config_requires_api_key_and_model`. Assert configuration reads `GROQ_API_KEY`, `GROQ_MODEL`, and optional `STUDENT_DB_PATH`; missing API key or model raises a clear error.

- [ ] **Step 2: Run the tests and verify the expected failure**

Run: `python -m unittest discover -s tests -p "test_main.py" -v`

Expected: FAIL because `main.py` and `load_config` do not exist yet.

- [ ] **Step 3: Implement config loading and the terminal entry point**

Load `.env` with `python-dotenv`, require `GROQ_API_KEY` and `GROQ_MODEL`, default `STUDENT_DB_PATH` to `students.db`, create the Groq client, initialize and seed the local database, and ask for user questions until `exit`. Surface missing configuration rather than substituting a fake response.

- [ ] **Step 4: Add dependencies and safe configuration files**

Add `groq` and `python-dotenv` to `requirements.txt`. Add `.env.example` with placeholder values only; do not add a real `.env` or credential.
Ignore `.env`, `.venv/`, Python bytecode, and `__pycache__/` in `.gitignore`; leave `students.db` unignored because the user requested the database file.

- [ ] **Step 5: Document setup and the demonstration**

In `README.md`, document installing dependencies, copying `.env.example` to `.env`, supplying the user's own Groq API key and a tool-calling model id, running `python main.py`, asking for a student by registration number, and running the unit tests. Explain that all seeded records are fictional and faculty records are independent.

- [ ] **Step 6: Run the complete test suite**

Run: `python -m unittest discover -s tests -v`

Expected: PASS for database, dispatcher, fake-client tool-call, and configuration tests.
