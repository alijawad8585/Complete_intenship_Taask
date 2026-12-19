
import os
import asyncio
import sqlite3

from pathlib import Path
from dotenv import load_dotenv
from ddgs import DDGS

from llama_index.llms.google_genai import GoogleGenAI
from llama_index.core.agent.workflow import FunctionAgent


# ==========================================
# 1. LOAD ENVIRONMENT VARIABLES
# ==========================================

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if not GEMINI_API_KEY:
    raise ValueError(
        "GEMINI_API_KEY not found. Add it to your .env file."
    )

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "university.db"


# ==========================================
# 2. INITIALIZE GEMINI
# ==========================================

llm = GoogleGenAI(
    model="gemini-3.5-flash-lite",
    api_key=GEMINI_API_KEY,
    temperature=0.2
)


# ==========================================
# TOOL 1: DUCKDUCKGO WEB SEARCH
# ==========================================

def duckduckgo_search(query: str) -> str:
    """
    Search the internet using DuckDuckGo.

    Args:
        query: The topic or question to search for.

    Returns:
        Search results containing titles, URLs and descriptions.
    """

    print(f"\n[TOOL 1] DuckDuckGo Search: {query}")

    try:
        results = DDGS().text(
            query,
            max_results=5
        )

        if not results:
            return "No search results found."

        formatted_results = []

        for index, result in enumerate(results, start=1):

            title = result.get("title", "No title")
            url = result.get("href", "")
            description = result.get("body", "")

            formatted_results.append(
                f"""
                Result {index}
                Title: {title}
                URL: {url}
                Description: {description}
                """
            )

        return "\n".join(formatted_results)

    except Exception as e:
        return f"Search error: {str(e)}"


# ==========================================
# TOOL 2: CREATE UNIVERSITY DATABASE
# ==========================================

def create_university_database() -> str:
    """
    Create a SQLite university database with two tables.

    Table 1: students
    Columns: student_id, name, email, address

    Table 2: faculty
    Columns: faculty_id, name, email, address

    Returns:
        Database creation status and table information.
    """

    print("\n[TOOL 2] Creating University Database...")

    try:

        # Connect to SQLite database
        connection = sqlite3.connect(DB_PATH)

        cursor = connection.cursor()

        # Create STUDENTS table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS students (

                student_id INTEGER PRIMARY KEY AUTOINCREMENT,

                name TEXT NOT NULL,

                email TEXT UNIQUE NOT NULL,

                address TEXT
            )
        """)

        # Create FACULTY table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS faculty (

                faculty_id INTEGER PRIMARY KEY AUTOINCREMENT,

                name TEXT NOT NULL,

                email TEXT UNIQUE NOT NULL,

                address TEXT
            )
        """)

        connection.commit()

        # Verify created tables
        cursor.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            AND name NOT LIKE 'sqlite_%'
        """)

        tables = cursor.fetchall()

        connection.close()

        table_names = [
            table[0] for table in tables
        ]

        return (
            "University database created successfully!\n"
            f"Database location: {DB_PATH}\n"
            f"Created tables: {table_names}\n"
            "Students table: student_id, name, email, address.\n"
            "Faculty table: faculty_id, name, email, address."
        )

    except sqlite3.Error as e:

        return f"Database error: {str(e)}"


# ==========================================
# 3. CREATE LLAMAINDEX AGENT
# ==========================================

agent = FunctionAgent(

    tools=[
        duckduckgo_search,
        create_university_database
    ],

    llm=llm,

    system_prompt="""
    You are an intelligent University AI Assistant.

    You have exactly two tools:

    TOOL 1: duckduckgo_search
    Use this tool whenever the user asks for:
    - Web searches
    - Latest information
    - Internet research
    - Online articles
    - Recent developments

    TOOL 2: create_university_database
    Use this tool whenever the user asks to:
    - Create a university database
    - Create student and faculty tables
    - Initialize the university database

    IMPORTANT RULES:

    1. Understand the user's request.
    2. Select the appropriate tool.
    3. Execute the selected tool.
    4. Analyze the tool output.
    5. Explain the result in simple language.
    6. Never claim a database was created unless
       the database tool reports success.
    7. Never invent web search results.
    8. Do not expose private student or faculty data.

    If a request does not require a tool,
    answer directly using your knowledge.
    """
)


# ==========================================
# 4. CHAT FUNCTION
# ==========================================

async def chat(question: str):

    print("\n" + "=" * 60)
    print("USER:", question)
    print("=" * 60)

    try:

        response = await agent.run(
            user_msg=question
        )

        print("\nAI AGENT RESPONSE:\n")
        print(str(response))

    except Exception as e:

        print("\nAgent Error:", str(e))


# ==========================================
# 5. TERMINAL CHAT LOOP
# ==========================================

async def main():

    print("\n" + "=" * 60)
    print("      GEMINI + LLAMAINDEX UNIVERSITY AI AGENT")
    print("=" * 60)

    print("LLM: Gemini 2.5 Flash")
    print("Framework: LlamaIndex")
    print("Tool 1: DuckDuckGo Search")
    print("Tool 2: SQLite Database Creator")

    print("\nType 'exit' to stop.")

    while True:

        question = input("\nYou: ").strip()

        if question.lower() in ["exit", "quit", "stop"]:
            print("\nAgent stopped.")
            break

        if not question:
            continue

        await chat(question)


# ==========================================
# 6. RUN APPLICATION
# ==========================================

if __name__ == "__main__":

    asyncio.run(main())
