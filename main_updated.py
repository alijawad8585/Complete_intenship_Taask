import asyncio
import csv
import json
import os
import platform
import re
import hashlib
import traceback
from datetime import datetime, timezone
from getpass import getpass
from pathlib import Path
from urllib.parse import urlparse, urldefrag

from dotenv import load_dotenv
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


# ============================================================
# 1. CONFIGURATION
# ============================================================

load_dotenv()

FIRECRAWL_API_KEY = os.getenv("FIRECRAWL_API_KEY")
if not FIRECRAWL_API_KEY:
    FIRECRAWL_API_KEY = getpass("Enter Firecrawl API Key: ").strip()

if not FIRECRAWL_API_KEY:
    raise ValueError("FIRECRAWL_API_KEY is required.")

TARGET_ARTICLES = int(os.getenv("TARGET_ARTICLES", "1000"))
SEARCH_RESULTS_PER_QUERY = int(os.getenv("SEARCH_RESULTS_PER_QUERY", "10"))
MIN_ARTICLE_WORDS = int(os.getenv("MIN_ARTICLE_WORDS", "100"))
MAX_SEARCH_QUERIES = int(os.getenv("MAX_SEARCH_QUERIES", "120"))
REQUEST_DELAY_SECONDS = float(os.getenv("REQUEST_DELAY_SECONDS", "1.0"))

OUTPUT_DIR = Path("output")
OUTPUT_DIR.mkdir(exist_ok=True)
CSV_PATH = OUTPUT_DIR / "ai_research_articles.csv"

# Simplified CSV fields for pure scraping (no AI analysis fields)
CSV_FIELDS = [
    "article_id",
    "title",
    "url",
    "source",
    "author",
    "published_date",
    "scraped_date",
    "content",
    "word_count",
    "status",
]

AI_RESEARCH_QUERIES = [
    "latest artificial intelligence research and developments",
    "latest large language models LLM research",
    "new generative AI models and releases",
    "OpenAI GPT models research and updates",
    "Google Gemini models research and updates",
    "Anthropic Claude models research and updates",
    "Meta Llama open source AI models",
    "open source foundation models benchmarks",
    "reasoning models test time compute research",
    "agentic AI autonomous agents research",
    "AI agents frameworks and applications",
    "multimodal large language models research",
    "vision language models recent research",
    "text to image generative models research",
    "text to video AI models research",
    "retrieval augmented generation RAG research",
    "AI model training and fine tuning methods",
    "parameter efficient fine tuning LoRA research",
    "transformer architecture alternatives research",
    "state space models Mamba AI research",
    "mixture of experts models research",
    "small language models SLM research",
    "AI model evaluation benchmarks and leaderboards",
    "AI safety alignment and model evaluations",
    "AI inference optimization quantization research",
    "computer vision foundation models research",
    "diffusion models latest research",
    "speech language models audio AI research",
    "robotics foundation models embodied AI research",
    "AI research papers machine learning deep learning",
    "AI coding models and software engineering agents",
    "AI applications in science and healthcare research",
    "AI model memory context window research",
    "synthetic data for training AI models",
    "federated learning and privacy preserving AI",
    "edge AI and on device language models",
    "AI model deployment serving and inference",
    "AI benchmarks reasoning mathematics coding",
    "new machine learning datasets and methods",
    "AI industry model announcements technical reports",
]

QUERY_VARIANTS = [
    "latest developments",
    "2024 research papers",
    "technical report and benchmark",
    "new models tools and releases",
]

ALL_SEARCH_QUERIES = list(dict.fromkeys(
    [q for base in AI_RESEARCH_QUERIES for q in (
        base,
        f"{base} latest developments",
        f"{base} 2024 research papers",
        f"{base} technical report benchmark",
        f"{base} new models tools releases",
    )]
))


# ============================================================
# 2. FIRECRAWL MCP CONNECTION
# ============================================================

def get_server_parameters():
    command = "npx.cmd" if platform.system() == "Windows" else "npx"
    return StdioServerParameters(
        command=command,
        args=["-y", "firecrawl-mcp@latest"],
        env={
            **os.environ,
            "FIRECRAWL_API_KEY": FIRECRAWL_API_KEY,
        },
    )


# ============================================================
# 3. MCP TOOL DISCOVERY
# ============================================================

def discover_tools(mcp_tools):
    tools_by_name = {tool.name: tool for tool in mcp_tools}

    search_name = next(
        (name for name in tools_by_name if "search" in name.lower()),
        None,
    )
    scrape_name = next(
        (name for name in tools_by_name if "scrape" in name.lower()),
        None,
    )

    print(f"[MCP] Discovered {len(tools_by_name)} tools.")
    print(f"[MCP] Search tool: {search_name}")
    print(f"[MCP] Scrape tool: {scrape_name}")

    return tools_by_name, search_name, scrape_name


def build_tool_arguments(tool, values):
    schema = tool.input_schema or {}
    properties = schema.get("properties", {})
    required = schema.get("required", [])

    arguments = {}
    for key, value in values.items():
        if key in properties:
            arguments[key] = value

    missing = [key for key in required if key not in arguments]
    if missing:
        raise ValueError(
            f"Cannot automatically build arguments for {tool.name}. "
            f"Required fields not mapped: {missing}. "
            f"Tool schema: {json.dumps(schema, ensure_ascii=False)}"
        )

    return arguments


# ============================================================
# 4. MCP RESULT NORMALIZATION
# ============================================================

def parse_possible_json(text):
    if not isinstance(text, str):
        return text
    stripped = text.strip()
    if not stripped:
        return text
    try:
        return json.loads(stripped)
    except json.JSONDecodeError:
        pass
    return text


def result_to_data(result):
    if getattr(result, "isError", False):
        raise RuntimeError("Firecrawl MCP returned an error.")

    pieces = []
    structured = getattr(result, "structuredContent", None)
    if structured:
        pieces.append(structured)

    for item in getattr(result, "content", []) or []:
        item_text = getattr(item, "text", None)
        if item_text:
            pieces.append(parse_possible_json(item_text))

    if not pieces:
        return {}
    if len(pieces) == 1:
        return pieces[0]
    return pieces


def walk_objects(value):
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from walk_objects(child)
    elif isinstance(value, list):
        for child in value:
            yield from walk_objects(child)


def extract_search_articles(data):
    candidates = []
    seen = set()

    for obj in walk_objects(data):
        url = obj.get("url") or obj.get("link") or obj.get("sourceURL")
        if not isinstance(url, str):
            continue

        url = normalize_url(url)
        if not url or url in seen:
            continue

        parsed = urlparse(url)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            continue

        title = (
            obj.get("title")
            or obj.get("name")
            or obj.get("metadata", {}).get("title", "")
            if isinstance(obj.get("metadata", {}), dict)
            else obj.get("title", "")
        )

        description = obj.get("description") or obj.get("snippet") or obj.get("content") or ""

        candidates.append({
            "url": url,
            "title": str(title or "").strip(),
            "description": str(description or "").strip()[:2000],
        })
        seen.add(url)

    return candidates


def normalize_url(url):
    if not isinstance(url, str):
        return ""
    url = url.strip()
    if not url.startswith(("http://", "https://")):
        return ""
    url, _fragment = urldefrag(url)
    return url.rstrip("/")


def extract_text(data):
    preferred_keys = ("markdown", "content", "text", "rawHtml", "html")
    found = []

    def visit(value):
        if isinstance(value, dict):
            for key in preferred_keys:
                child = value.get(key)
                if isinstance(child, str) and len(child.strip()) > 100:
                    found.append(child)
            for child in value.values():
                if isinstance(child, (dict, list)):
                    visit(child)
        elif isinstance(value, list):
            for child in value:
                visit(child)

    visit(data)
    if found:
        return max(found, key=len)
    if isinstance(data, str):
        return data
    return ""


def extract_metadata(data):
    metadata = {}
    for obj in walk_objects(data):
        candidate = obj.get("metadata")
        if isinstance(candidate, dict):
            metadata.update(candidate)
        for key in ("title", "author", "publishedDate", "published_date"):
            if obj.get(key) and key not in metadata:
                metadata[key] = obj[key]
    return metadata


# ============================================================
# 5. CSV CHECKPOINT AND STORAGE
# ============================================================

def load_existing_urls():
    if not CSV_PATH.exists():
        return set()
    urls = set()
    with CSV_PATH.open("r", encoding="utf-8-sig", newline="") as file:
        for row in csv.DictReader(file):
            url = normalize_url(row.get("url", ""))
            if url:
                urls.add(url)
    return urls


def ensure_csv():
    if not CSV_PATH.exists():
        with CSV_PATH.open("w", encoding="utf-8-sig", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=CSV_FIELDS)
            writer.writeheader()


def save_article(row):
    ensure_csv()
    with CSV_PATH.open("a", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=CSV_FIELDS)
        writer.writerow({key: row.get(key, "") for key in CSV_FIELDS})


# ============================================================
# 6. FIRECRAWL SEARCH AND SCRAPE
# ============================================================

async def call_firecrawl(session, tools_by_name, tool_name, values):
    tool = tools_by_name[tool_name]
    arguments = build_tool_arguments(tool, values)
    print(f"[FIRECRAWL] {tool_name}: {json.dumps(arguments, ensure_ascii=False)}")
    result = await session.call_tool(tool_name, arguments=arguments)
    return result_to_data(result)


async def search_articles(session, tools_by_name, search_name, query):
    tool = tools_by_name[search_name]
    values = {
        "query": query,
        "q": query,
        "limit": SEARCH_RESULTS_PER_QUERY,
        "sources": ["web"],
        "scrapeOptions": {"formats": ["markdown"]},
    }
    properties = (tool.input_schema or {}).get("properties", {})
    if "query" in properties:
        values["query"] = query
    elif "q" in properties:
        values["q"] = query

    data = await call_firecrawl(session, tools_by_name, search_name, values)
    return extract_search_articles(data)


async def scrape_article(session, tools_by_name, scrape_name, url):
    tool = tools_by_name[scrape_name]
    values = {
        "url": url,
        "formats": ["markdown"],
        "onlyMainContent": True,
        "only_main_content": True,
        "maxAge": 0,
    }
    data = await call_firecrawl(session, tools_by_name, scrape_name, values)
    content = extract_text(data)
    metadata = extract_metadata(data)
    return content, metadata


# ============================================================
# 7. ARTICLE COLLECTION PIPELINE (NO AI AGENT)
# ============================================================

def clean_text(text):
    text = re.sub(r"\x00", " ", str(text or ""))
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def make_article_id(url):
    return hashlib.sha256(url.encode("utf-8")).hexdigest()[:16]


async def collect_articles(session, tools_by_name, search_name, scrape_name):
    ensure_csv()
    collected_urls = load_existing_urls()
    
    print(f"\n[CSV] Existing saved articles: {len(collected_urls)}")
    print(f"[TARGET] Collect {TARGET_ARTICLES} unique articles.")
    print(f"[OUTPUT] {CSV_PATH.resolve()}")

    if len(collected_urls) >= TARGET_ARTICLES:
        print("[DONE] CSV already contains the target number of unique URLs.")
        return

    attempted_urls = set(collected_urls)
    saved_count = len(collected_urls)
    query_count = 0

    for query in ALL_SEARCH_QUERIES:
        if saved_count >= TARGET_ARTICLES:
            break
        if query_count >= MAX_SEARCH_QUERIES:
            break

        query_count += 1
        print("\n" + "=" * 70)
        print(f"[SEARCH {query_count}] {query}")
        print("=" * 70)

        try:
            candidates = await search_articles(session, tools_by_name, search_name, query)
            print(f"[SEARCH] Found {len(candidates)} candidate URLs.")
        except Exception as error:
            print(f"[SEARCH ERROR] {error}")
            await asyncio.sleep(REQUEST_DELAY_SECONDS * 2)
            continue

        for candidate in candidates:
            if saved_count >= TARGET_ARTICLES:
                break

            url = candidate["url"]
            if url in attempted_urls:
                continue
            
            # AGGRESSIVE URL FILTERING (Prevents scraping junk)
            parsed_url = urlparse(url)
            path = parsed_url.path.lower()
            
            # 1. Skip media, PDFs, and archives
            if any(path.endswith(ext) for ext in ['.png', '.jpg', '.jpeg', '.gif', '.svg', '.webp', '.pdf', '.mp4', '.zip']):
                print(f"[SKIP] Media/PDF file: {url}")
                continue
                
            # 2. Skip homepages, root paths, and user profiles
            if path in ['/', '/home', '/about', '/contact', ''] or '@' in path or 'author' in path or 'user' in path or 'profile' in path:
                print(f"[SKIP] Homepage/Profile: {url}")
                continue

            attempted_urls.add(url)
            print(f"\n[ARTICLE] {saved_count + 1}/{TARGET_ARTICLES}")
            print(f"[URL] {url}")

            try:
                content, metadata = await scrape_article(session, tools_by_name, scrape_name, url)
                content = clean_text(content)
                word_count = len(content.split())

                if word_count < MIN_ARTICLE_WORDS:
                    print(f"[SKIP] Too little content ({word_count} words). Preview: {repr(content[:150])}")
                    continue

                title = (
                    metadata.get("title")
                    or candidate.get("title")
                    or urlparse(url).path.rsplit("/", 1)[-1]
                    or "Untitled article"
                )
                title = clean_text(title)

                source = urlparse(url).netloc.lower().removeprefix("www.")
                published_date = (
                    metadata.get("publishedDate")
                    or metadata.get("published_date")
                    or metadata.get("date")
                    or ""
                )
                author = metadata.get("author") or ""

                row = {
                    "article_id": make_article_id(url),
                    "title": title,
                    "url": url,
                    "source": source,
                    "author": author,
                    "published_date": published_date,
                    "scraped_date": datetime.now(timezone.utc).isoformat(),
                    "content": content,
                    "word_count": word_count,
                    "status": "success",
                }

                save_article(row)
                saved_count += 1
                print(f"[SAVED] {saved_count}/{TARGET_ARTICLES} | {title[:90]}")

            except Exception as error:
                print(f"[ARTICLE ERROR] {type(error).__name__}: {error}")
                traceback.print_exc(limit=2)

            await asyncio.sleep(REQUEST_DELAY_SECONDS)

    print("\n" + "=" * 70)
    print("[COLLECTION FINISHED]")
    print(f"[SAVED] {saved_count} unique articles in CSV.")
    print(f"[TARGET] {TARGET_ARTICLES}")
    print(f"[CSV] {CSV_PATH.resolve()}")


# ============================================================
# 8. MAIN APPLICATION
# ============================================================

async def main():
    print("\n" + "=" * 65)
    print("        PURE FIRECRAWL MCP SCRAPER (NO AI AGENT)")
    print("=" * 65)

    server_parameters = get_server_parameters()
    print("\n[START] Connecting to Firecrawl MCP...")

    async with stdio_client(server_parameters) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            print("[SUCCESS] Firecrawl MCP connected.")

            response = await session.list_tools()
            tools_by_name, search_name, scrape_name = discover_tools(response.tools)

            if not search_name or not scrape_name:
                raise RuntimeError("Firecrawl search and scrape tools were not found.")

            # Run collection pipeline directly
            await collect_articles(session, tools_by_name, search_name, scrape_name)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n[STOPPED] Scraper interrupted. Saved CSV records are preserved.")
    except Exception as error:
        print(f"\n[APPLICATION ERROR] {type(error).__name__}: {error}")
        traceback.print_exc()