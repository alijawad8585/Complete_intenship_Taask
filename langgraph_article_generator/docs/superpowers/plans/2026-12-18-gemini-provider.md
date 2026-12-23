# Gemini Provider Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Replace the Groq model provider with Google Gemini while preserving the article-writing workflow and output format.

**Architecture:** Keep the LangGraph state and three-node sequence unchanged. Change only provider construction and project configuration: `create_llm()` will return `ChatGoogleGenerativeAI`, key lookup will use `GOOGLE_API_KEY` with `GEMINI_API_KEY` as a compatibility alias, and the model will default to `gemini-2.5-flash`.

**Tech Stack:** Python 3.10+, LangGraph, LangChain Google Generative AI integration, python-dotenv

**Spec:** `langgraph_article_generator/docs/superpowers/specs` (approved in conversation; no separate spec file required for this small change)

## Global Constraints

- Replace Groq completely; do not add Groq fallback behavior.
- Never place or print the real API key in source or documentation.
- Preserve `ArticleState`, node order, Markdown output, and `article.md` saving behavior.
- Accept `GOOGLE_API_KEY` first, then `GEMINI_API_KEY`, for local configuration.
- Keep missing-key errors explicit and actionable.

## Review Focus

- Missing API key must raise an actionable error before invoking Gemini.
- Both supported key environment variable names must work.
- Block-style Gemini responses must retain existing text extraction behavior.
- Groq package/import references must be removed from runtime code and requirements.
- README setup instructions must match actual environment variable names and model default.

---

### Task 1: Add Gemini provider configuration and documentation

**Files:**
- Modify: `langgraph_article_generator/main.py`
- Modify: `langgraph_article_generator/requirements.txt`
- Modify: `langgraph_article_generator/.env.example`
- Modify: `langgraph_article_generator/README.md`

**Interfaces:**
- Consumes: `GOOGLE_API_KEY` or `GEMINI_API_KEY` and `GEMINI_MODEL`
- Produces: `create_llm() -> ChatGoogleGenerativeAI`, with existing `get_llm()`, node functions, workflow, and `save_article()` interfaces unchanged

- [ ] **Step 1: Update provider imports and model creation**

In `main.py`, replace `langchain_groq.ChatGroq` with `langchain_google_genai.ChatGoogleGenerativeAI`. Add `GOOGLE_API_KEY` lookup first and `GEMINI_API_KEY` fallback. Set `GEMINI_MODEL` default to `gemini-2.5-flash`. Return `ChatGoogleGenerativeAI(model=model_name, google_api_key=api_key, temperature=0.4, max_retries=2)`.

- [ ] **Step 2: Update user-facing labels and missing-key guidance**

Replace the module and banner provider wording from Groq to Gemini/LANGGRAPH. Make the missing-key message require `GOOGLE_API_KEY` or `GEMINI_API_KEY`.

- [ ] **Step 3: Replace dependencies and environment template**

Remove `langchain-groq` and add `langchain-google-genai`. Replace `.env.example` with `GOOGLE_API_KEY=your_gemini_api_key_here` and `GEMINI_MODEL=gemini-2.5-flash`.

- [ ] **Step 4: Update README provider setup**

Replace Groq key/model instructions and learning-point wording with Gemini equivalents. Do not include a real key.

- [ ] **Step 5: Verify package installation and focused behavior**

Run `python -m pip install -r requirements.txt`.
Run a syntax check with `python -m compileall -q main.py`.
Run an import/provider probe that calls `create_llm()` only after setting each supported key name and verifies missing-key behavior.
Confirm no runtime `Groq`, `langchain_groq`, or `GROQ_API_KEY` references remain except if intentionally retained as history outside the current project files.
