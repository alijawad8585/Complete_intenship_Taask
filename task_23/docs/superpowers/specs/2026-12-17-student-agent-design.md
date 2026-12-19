# Student Search Agent Design

## Intent

Build a small, runnable demonstration of agentic tool calling: a user asks the Groq-powered agent for a student by registration number, the agent requests a database lookup, application code executes it, and the agent uses the returned record to answer.

## Goals

- Create a local SQLite database with `students` and `faculty` tables.
- Seed 10 fictional students with names, unique registration numbers, and non-deliverable `.invalid` email addresses.
- Seed three fictional faculty records with names, addresses, and non-deliverable `.invalid` email addresses.
- Keep the student and faculty tables independent; no student-to-faculty relationship is required.
- Expose a `search_student` function to the Groq model. It accepts a registration number and performs a parameterized SQLite query.
- Make the agentic sequence visible in terminal output: model tool request, application tool execution and result, and final model response.
- Read the Groq API key and model selection from environment configuration. Never include credentials in source.
- Add tests for successful and missing-record lookups and for tool dispatch without requiring a live API call.

## Non-goals

- Firecrawl integration, web search, a user interface, or production hosting.
- Real student or faculty data.
- Searching faculty records or linking faculty to students.

## Approaches

- **Groq with SQLite (chosen):** uses the repository's existing Groq usage pattern and clearly demonstrates a model-requested function call against a local database. Requires a Groq API key in the environment.
- **Ollama with SQLite:** keeps model inference local, but requires installing and configuring a local model. This is not needed for the requested demo.

## Constraints and safety

- SQLite and synthetic seed data run locally; only the question and matching synthetic student result are sent to Groq.
- The database query must use parameters rather than string interpolation.
- Missing registration numbers return a clear not-found result.
- The app must report missing API configuration explicitly and must not silently fall back to a fake model answer.

## Implementation calls

- Use Python and the standard-library `sqlite3` module for storage.
- Seed the database idempotently so rerunning the demo does not duplicate records.
- Keep the model id configurable with an environment variable; do not hard-code credentials.
- Use environment-only test doubles for Groq behavior so unit tests do not need network access.
