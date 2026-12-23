# LangGraph + Groq Article Generator

A beginner-friendly, three-node LangGraph workflow that writes an article:

1. `generate_title` creates the title.
2. `generate_body` uses the topic and title to write the body.
3. `generate_conclusion` uses the title and body to write the conclusion.

The nodes share an `ArticleState`. Each node returns only the field it creates, and LangGraph merges that update into the shared state before calling the next node.

## 1. Requirements

- Python 3.10+
- A Gemini API key from https://aistudio.google.com/apikey

## 2. Install

```bash
python -m venv venv
```

Activate the environment:

**Windows Git Bash**

```bash
source venv/Scripts/activate
```

**Windows PowerShell**

```powershell
.\venv\Scripts\Activate.ps1
```

**macOS / Linux**

```bash
source venv/bin/activate
```

Install packages:

```bash
pip install -r requirements.txt
```

## 3. Configure the API key

Copy `.env.example` to `.env`, then open `.env` and replace the placeholder with your real key:

```env
GOOGLE_API_KEY=your_real_gemini_key_here
GEMINI_MODEL=gemini-2.5-flash
```

Do not share your `.env` file or commit it to GitHub. The `.gitignore` file excludes it.

## 4. Run

```bash
python main.py
```

Enter a topic, target audience, and writing tone. The completed article is printed in the terminal and saved as `article.md`.

## Workflow diagram

```text
START
  |
  v
[generate_title]
  |
  v
[generate_body]
  |
  v
[generate_conclusion]
  |
  v
 END
```

## Important learning point

This is a sequential LLM workflow, not yet an autonomous tool-using agent. LangGraph controls the order of execution and shared state; Groq provides the language model used by each node.
