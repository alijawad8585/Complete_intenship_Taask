import asyncio
import json
import os
import platform
from getpass import getpass
from urllib.parse import urlparse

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
# 3. TOOL DISCOVERY
# ============================================================
def discover_tools(mcp_tools):
    tools_by_name = {tool.name: tool for tool in mcp_tools}
    
    search_name = next((name for name in tools_by_name if "search" in name.lower()), None)
    scrape_name = next((name for name in tools_by_name if "scrape" in name.lower()), None)
    
    print(f"[MCP] Discovered {len(tools_by_name)} tools.")
    print(f"[MCP] Search tool: {search_name}")
    print(f"[MCP] Scrape tool: {scrape_name}")
    
    return tools_by_name, search_name, scrape_name

# ============================================================
# 4. URL FILTERING (Prevents scraping images/homepages)
# ============================================================
def is_valid_article_url(url):
    if not isinstance(url, str):
        return False
    parsed = urlparse(url)
    path = parsed.path.lower()
    
    # Skip media, PDFs, and archives
    if any(path.endswith(ext) for ext in ['.png', '.jpg', '.jpeg', '.gif', '.svg', '.webp', '.pdf', '.mp4', '.zip']):
        return False
        
    # Skip homepages, root paths, and user profiles
    if path in ['/', '/home', '/about', '/contact', ''] or '@' in path or 'author' in path or 'user' in path or 'profile' in path:
        return False
        
    return True

# ============================================================
# 5. MAIN TEST FUNCTION
# ============================================================
async def main():
    print("\n" + "=" * 60)
    print("        FIRECRAWL MCP SEARCH & SCRAPE TEST")
    print("=" * 60)

    server_parameters = get_server_parameters()
    print("\n[START] Connecting to Firecrawl MCP...")

    async with stdio_client(server_parameters) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            print("[SUCCESS] Firecrawl MCP connected.\n")

            # 1. Discover Tools
            response = await session.list_tools()
            tools_by_name, search_name, scrape_name = discover_tools(response.tools)

            if not search_name or not scrape_name:
                print("[ERROR] Could not find search or scrape tools!")
                return

            # 2. Run a Test Search
            test_query = "latest artificial intelligence research papers 2024"
            print(f"\n[SEARCH] Query: '{test_query}'")
            
            search_tool = tools_by_name[search_name]
            # Build arguments dynamically based on schema
            schema_props = (search_tool.input_schema or {}).get("properties", {})
            search_args = {"query": test_query, "limit": 5}
            if "q" in schema_props:
                search_args["q"] = test_query
                del search_args["query"]

            print(f"[SEARCH] Calling tool with: {json.dumps(search_args)}")
            search_result = await session.call_tool(search_name, arguments=search_args)
            
            # 3. Parse Search Results
            # Firecrawl usually returns content in result.content[0].text or structuredContent
            raw_data = None
            if hasattr(search_result, "structuredContent") and search_result.structuredContent:
                raw_data = search_result.structuredContent
            elif hasattr(search_result, "content") and search_result.content:
                raw_data = search_result.content[0].text

            # Try to parse as JSON if it's a string
            if isinstance(raw_data, str):
                try:
                    raw_data = json.loads(raw_data)
                except json.JSONDecodeError:
                    pass

            # Extract URLs from the nested search result
            candidate_urls = []
            def extract_urls(obj):
                if isinstance(obj, dict):
                    if "url" in obj and isinstance(obj["url"], str):
                        candidate_urls.append(obj["url"])
                    for v in obj.values():
                        extract_urls(v)
                elif isinstance(obj, list):
                    for item in obj:
                        extract_urls(item)
            
            extract_urls(raw_data)
            
            # Filter to valid article URLs only
            valid_urls = [url for url in candidate_urls if is_valid_article_url(url)]
            # Remove duplicates while preserving order
            valid_urls = list(dict.fromkeys(valid_urls))

            print(f"[SEARCH] Found {len(candidate_urls)} total results, {len(valid_urls)} valid article URLs.")

            if not valid_urls:
                print("[WARNING] No valid article URLs found to scrape.")
                return

            # 4. Scrape the First Valid URL
            target_url = valid_urls[0]
            print(f"\n[SCRAPE] Targeting first valid URL: {target_url}")

            scrape_tool = tools_by_name[scrape_name]
            scrape_schema_props = (scrape_tool.input_schema or {}).get("properties", {})
            
            scrape_args = {
                "url": target_url,
                "formats": ["markdown"],
                "onlyMainContent": True
            }
            # Adapt to schema if needed
            if "only_main_content" in scrape_schema_props:
                scrape_args["only_main_content"] = True
                del scrape_args["onlyMainContent"]

            print(f"[SCRAPE] Calling tool with: {json.dumps(scrape_args)}")
            scrape_result = await session.call_tool(scrape_name, arguments=scrape_args)

            # 5. Display Scraped Data
            scraped_text = None
            if hasattr(scrape_result, "structuredContent") and scrape_result.structuredContent:
                scraped_text = json.dumps(scrape_result.structuredContent, indent=2)
            elif hasattr(scrape_result, "content") and scrape_result.content:
                scraped_text = scrape_result.content[0].text

            print("\n" + "=" * 60)
            print("                    SCRAPE RESULT")
            print("=" * 60)
            
            if scraped_text:
                # Show first 1500 characters to verify it's real article content
                print(scraped_text[:1500])
                print("\n... [Content Truncated for Display] ...")
                print(f"[SUCCESS] Total scraped length: {len(scraped_text)} characters.")
                
                # Word count check
                word_count = len(scraped_text.split())
                print(f"[SUCCESS] Word count: {word_count} words.")
            else:
                print("[WARNING] No text content returned from scrape.")

            print("\n[COMPLETE] Firecrawl MCP test finished successfully.")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n[STOPPED] Test interrupted.")
    except Exception as error:
        print(f"\n[ERROR] {type(error).__name__}: {error}")
        import traceback
        traceback.print_exc()