
"""
Three-node article-writing workflow using LangGraph and Google Gemini.

Node 1: Generate title
Node 2: Generate article body
Node 3: Generate conclusion
"""

import os
from pathlib import Path
from typing import TypedDict

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import StateGraph, START, END


# ==========================================
# 1. LOAD ENVIRONMENT VARIABLES
# ==========================================

load_dotenv()


# ==========================================
# 2. DEFINE SHARED STATE
# ==========================================

class ArticleState(TypedDict, total=False):

    topic: str
    audience: str
    tone: str

    title: str
    body: str
    conclusion: str


# ==========================================
# 3. INITIALIZE GEMINI MODEL
# ==========================================

def create_llm():

    api_key = (
        os.getenv("GEMINI_API_KEY")
        or os.getenv("GOOGLE_API_KEY")
    )

    if not api_key:
        raise ValueError(
            "Gemini API key not found. "
            "Please add GEMINI_API_KEY to your .env file."
        )

    model_name = os.getenv(
        "GEMINI_MODEL",
        "gemini-3.8-flash"
    )

    llm = ChatGoogleGenerativeAI(
        model=model_name,
        api_key=api_key,
        temperature=0.4,
        max_retries=2,
        timeout=60,
    )

    return llm


# Initialize model once
llm = create_llm()


# ==========================================
# 4. NODE 1: GENERATE TITLE
# ==========================================

def generate_title(state: ArticleState):

    print("\n[Node 1] Generating article title...")

    prompt = f"""
    You are a professional article title writer.

    Generate ONE attractive, clear and easy title.

    Topic: {state['topic']}
    Audience: {state.get('audience', 'Beginners')}
    Tone: {state.get('tone', 'Clear and friendly')}

    Requirements:
    - Use simple English.
    - Make the title interesting.
    - Keep it between 6 and 12 words.
    - Make it relevant to the topic.
    - Do not generate multiple titles.
    - Return only the title.
    """

    response = llm.invoke(prompt)

    title = response.content

    if isinstance(title, list):
        title = "\n".join(
            block["text"]
            for block in title
            if isinstance(block, dict)
            and isinstance(block.get("text"), str)
        )

    return {
        "title": str(title).strip()
    }


# ==========================================
# 5. NODE 2: GENERATE ARTICLE BODY
# ==========================================

def generate_body(state: ArticleState):

    print("[Node 2] Generating article body...")

    prompt = f"""
    You are a professional educational article writer.

    Write the BODY of an article.

    Topic: {state['topic']}
    Generated Title: {state['title']}
    Audience: {state.get('audience', 'Beginners')}
    Tone: {state.get('tone', 'Clear and friendly')}

    Requirements:

    1. Start with a short introduction.
    2. Explain the topic in simple language.
    3. Use 3 to 4 Markdown subheadings.
    4. Include practical real-life examples.
    5. Keep paragraphs short.
    6. Make the content educational and useful.
    7. Do not repeat the title.
    8. Do not write a conclusion.
    9. Do not invent statistics or research.

    Return only the article body in Markdown.
    """

    response = llm.invoke(prompt)

    body = response.content

    if isinstance(body, list):
        body = "\n".join(
            block["text"]
            for block in body
            if isinstance(block, dict)
            and isinstance(block.get("text"), str)
        )

    return {
        "body": str(body).strip()
    }


# ==========================================
# 6. NODE 3: GENERATE CONCLUSION
# ==========================================

def generate_conclusion(state: ArticleState):

    print("[Node 3] Generating article conclusion...")

    prompt = f"""
    You are a professional article editor.

    Write a meaningful conclusion for this article.

    Article Topic: {state['topic']}

    Article Title:
    {state['title']}

    Article Body:
    {state['body']}

    Tone: {state.get('tone', 'Clear and friendly')}

    Requirements:

    1. Summarize the main idea.
    2. Do not repeat the entire article.
    3. Explain why this topic matters.
    4. End with a useful takeaway.
    5. Use simple English.
    6. Keep the conclusion between 100 and 150 words.

    Return only the conclusion.
    """

    response = llm.invoke(prompt)

    conclusion = response.content

    if isinstance(conclusion, list):
        conclusion = "\n".join(
            block["text"]
            for block in conclusion
            if isinstance(block, dict)
            and isinstance(block.get("text"), str)
        )

    return {
        "conclusion": str(conclusion).strip()
    }


# ==========================================
# 7. BUILD LANGGRAPH WORKFLOW
# ==========================================

def build_workflow():

    workflow = StateGraph(ArticleState)

    # Register nodes
    workflow.add_node(
        "generate_title",
        generate_title
    )

    workflow.add_node(
        "generate_body",
        generate_body
    )

    workflow.add_node(
        "generate_conclusion",
        generate_conclusion
    )

    # Connect nodes
    workflow.add_edge(
        START,
        "generate_title"
    )

    workflow.add_edge(
        "generate_title",
        "generate_body"
    )

    workflow.add_edge(
        "generate_body",
        "generate_conclusion"
    )

    workflow.add_edge(
        "generate_conclusion",
        END
    )

    # Compile graph
    app = workflow.compile()

    return app


# ==========================================
# 8. SAVE FINAL ARTICLE
# ==========================================

def save_article(result: ArticleState):

    article = f"""
# {result['title']}

{result['body']}

## Conclusion

{result['conclusion']}
"""

    output_file = Path("article.md")

    output_file.write_text(
        article.strip(),
        encoding="utf-8"
    )

    return output_file


# ==========================================
# 9. MAIN FUNCTION
# ==========================================

def main():

    print("=" * 60)
    print("       LANGGRAPH + GEMINI ARTICLE GENERATOR")
    print("=" * 60)

    # Get user input
    topic = input("\nEnter article topic: ").strip()

    if not topic:
        print("Please enter a valid topic.")
        return

    audience = (
        input("Target audience [Beginners]: ").strip()
        or "Beginners"
    )

    tone = (
        input("Writing tone [Clear and friendly]: ").strip()
        or "Clear and friendly"
    )

    # Initial shared state
    initial_state: ArticleState = {
        "topic": topic,
        "audience": audience,
        "tone": tone
    }

    try:

        # Build workflow
        app = build_workflow()

        # Execute workflow
        result = app.invoke(initial_state)

        # Display result
        print("\n" + "=" * 60)
        print("              GENERATED ARTICLE")
        print("=" * 60)

        print("\nTITLE:\n")
        print(result["title"])

        print("\nARTICLE BODY:\n")
        print(result["body"])

        print("\nCONCLUSION:\n")
        print(result["conclusion"])

        # Save article
        output_file = save_article(result)

        print("\n" + "=" * 60)
        print("Article successfully saved!")
        print(f"File location: {output_file.resolve()}")
        print("=" * 60)

    except Exception as error:

        print("\nWorkflow failed!")
        print(f"Error: {error}")


# ==========================================
# 10. RUN APPLICATION
# ==========================================

if __name__ == "__main__":
    main()
