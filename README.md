<div align="center">

# Complete Internship Tasks

### A structured collection of Python, machine learning, deep learning, data engineering, and AI-agent tasks

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Jupyter](https://img.shields.io/badge/Jupyter-Notebook-F37626?style=for-the-badge&logo=jupyter&logoColor=white)](https://jupyter.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![PyTorch](https://img.shields.io/badge/PyTorch-EE4C2C?style=for-the-badge&logo=pytorch&logoColor=white)](https://pytorch.org/)

</div>

---

## Overview

This repository brings together the tasks completed during an internship-style training programme. Each folder is a **self-contained task** covering one stage of the data/AI lifecycle — web scraping, preprocessing, exploratory analysis, feature engineering, validation, database import, clustering, deep learning, reinforcement learning, and AI agents.

The project is organized as a set of independent deliverables rather than a single deployable application. Individual task folders contain their own scripts, notebooks, sample outputs, and (where applicable) sub-READMEs.

---

## Task map

| # | Area | What it demonstrates | Main locations |
| --- | --- | --- | --- |
| 1 | News scraping | Async crawling, RSS/sitemap discovery, article extraction, and JSONL capture | `Task_1_Scraping/`, `Task_1_Scraper/`, `Scraper/`, `scraper.py`, `scrape_news.py`, `crawler.py` |
| 2 | Preprocessing | Column normalization, HTML/URL/timestamp cleanup, text cleaning | `Task_2_Preprocessing/`, `preprocess_data.py` |
| 3 | Cleaning | Article-level cleaning pipeline and JSONL/CSV outputs | `Task_3_Cleaning/`, `clean_data.py` |
| 4 | Combining | Merge multiple scraped CSV batches into one dataset | `Task_4_Combining/`, `combine_all.py` |
| 5 | EDA | Missingness, distributions, domain analysis, correlations, summary JSON | `Task_5_EDA/`, `eda_analysis.py`, `eda_output/` |
| 6 | Feature engineering | Derived text and metadata features | `Task_6_Feature_Engineering/`, `feature_engineering.py`, `output/` |
| 7 | Validation | Dataset contract, column/URL/text validation, quality summary | `Task_7_Validation/`, `validate_data.py`, `validation_output/` |
| 8 | Categorization & dates | Publication date handling and category distribution analysis | `Task_8_Categorization_and_Dates/`, `add_publish_date.py`, `data_catagory.ipynb` |
| 9 | Database | PostgreSQL import scripts and article count checks | `Task_9_Database/`, `connection.py`, `import_csv_to_existing_db.py`, `check_count.py` |
| 10 | Clustering | Topic discovery with embeddings and clustering | `Task_10_Clustering/` |
| 13 | CNN edge detection | Fixed Sobel kernels inside a PyTorch Conv2D layer, with NumPy image-processing steps | `task_13/CNN/` |
| 15 | RNN / LSTM | Sequence fundamentals with NumPy and LSTM notebook | `task_RNN_LSTM/`, `task15/`, `task_15/` |
| — | Reinforcement learning | DQN maze solver notebook and saved model | `Q_learning/` |
| — | AutoML & supervised learning | AutoML and supervised learning experiments | `AutoML_Task.ipynb`, `SL_Model.ipynb` |
| — | AI agents | Groq + DuckDuckGo research agent, Gemini + LlamaIndex agent, MCP/Firecrawl agent, SQLite student-search agent with tests | `AI_Agentic/`, `gemini_llamaindex_agent/`, `task_23/`, `main_updated.py` |
| — | Tests | Unit tests for the student-search agent task | `tests/`, `task_23/tests/` |

---

## Repository structure

```text
.
├── AI_Agentic/                     # Groq + DuckDuckGo research agent notebook
├── AutoML_Task.ipynb               # AutoML experiment notebook
├── SL_Model.ipynb                  # Supervised learning experiment notebook
├── Task_1_Scraping/                # Task 1 — scraper implementations + capture
├── Task_2_Preprocessing/           # Task 2 — preprocessing scripts and summary
├── Task_3_Cleaning/                # Task 3 — cleaning pipeline
├── Task_4_Combining/               # Task 4 — dataset merge
├── Task_5_EDA/                     # Task 5 — EDA scripts, plots, JSON summary
├── Task_6_Feature_Engineering/     # Task 6 — feature engineering
├── Task_7_Validation/              # Task 7 — validation and data contract
├── Task_8_Categorization_and_Dates/ # Task 8 — dates and categories
├── Task_9_Database/                # Task 9 — PostgreSQL import
├── Task_10_Clustering/             # Task 10 — topic discovery notebook
├── task_13/CNN/                    # CNN Sobel edge-detection notebook
├── task_RNN_LSTM/                  # RNN/LSTM learning module
├── task_15/, task15/               # LSTM notebooks
├── Q_learning/                     # DQN maze solver
├── task_23/                        # Student-search agent + tests
├── gemini_llamaindex_agent/        # Gemini + LlamaIndex agent
├── eda_output/                     # Saved EDA plots and metrics
├── validation_output/              # Saved validation summaries
├── preprocessed_output/            # Saved preprocessing summaries
├── requirements.txt                # Root agent dependencies
└── README.md
```

---

## Highlights by area

### Data collection & preparation (Tasks 1–9)

- Async Python scraping with `httpx`, `BeautifulSoup`, and RSS/sitemap discovery.
- Cleaning and standardization of URLs, timestamps, titles, and article content.
- Visual EDA (missingness, histograms, top domains, correlations) with saved PNGs and JSON summaries.
- A data-contract validator for required columns and column-level quality rules.
- PostgreSQL import and verification scripts for the article table.

### Topic discovery (Task 10)

- Notebook-based topic discovery using the scraped article corpus and clustering helpers.

### Deep learning & reinforcement learning

- **CNN edge detection (`task_13/CNN/`):** loads an image in PyTorch, applies fixed Sobel convolution kernels through a real `Conv2d` layer, uses ReLU and max-pooling, and produces an interpretable edge map.
- **RNN/LSTM module (`task_RNN_LSTM/`):** Module 1 sequence-fundamentals notebook with NumPy forward passes, saved checkpoints/statistics, and Roman Urdu intuition notes.
- **DQN maze solver (`Q_learning/`):** deep Q-learning notebook with a trained model checkpoint.

### AI agents & automation

- **`AI_Agentic/agebtic.ipynb`:** Groq + DuckDuckGo research agent that searches the web and returns an answer with source URLs.
- **`task_23/`:** a tested student-search agent using Groq function calling and a local SQLite database. Run its tests with:

  ```bash
  python -m unittest discover -s task_23/tests -v
  ```

- **`gemini_llamaindex_agent/`:** Gemini + LlamaIndex agent with its own `requirements.txt`.
- **`main_updated.py`:** MCP/Firecrawl-based agent script.

---

## Getting started

### Root environment

The root `requirements.txt` covers the Groq/MCP agent dependencies:

```bash
pip install -r requirements.txt
```

### Per-task environments

Several tasks pin their own dependencies. Install them from each task folder when working on that task:

```bash
pip install -r task_13/CNN/requirements.txt       # PyTorch Sobel CNN
pip install -r task_RNN_LSTM/requirements.txt     # RNN/LSTM notebook
pip install -r task_23/requirements.txt           # Student-search agent
pip install -r gemini_llamaindex_agent/requirements.txt
```

### Secrets and configuration

- Copy `.env.example` files inside agent tasks to `.env` and fill in your own keys.
- Never commit API keys, database passwords, or local `.env` files.
- For the PostgreSQL task, set `DB_PASSWORD` in your environment before running the import scripts.

---

## Running individual tasks

Each task is independent. Open the relevant notebook in Jupyter/Colab, or run a script from the repository root after staging the required input file. For example:

```bash
python validate_data.py          # Task 7 — validate a prepared CSV
python eda_analysis.py           # Task 5 — generate EDA outputs
python clean_data.py             # Task 3 — clean scraped JSONL
python task_23/main.py           # Student-search agent (interactive)
```

> Some scripts contain local Windows paths from the original development environment (for example `I:\Amazon\Playwright`, `P:\...`, or database paths). Update those constants before running them on another machine.

---

## Notes & limitations

- The repository is a task archive, not a packaged library; scripts are intentionally standalone.
- Some datasets and generated artifacts are partial or omitted for size reasons (for example the full scraped corpus and large model outputs).
- Several tasks include `*_legacy.py` versions kept for reference alongside the updated implementations.
- No license file is included in this repository; contact the author before redistributing third-party content.
