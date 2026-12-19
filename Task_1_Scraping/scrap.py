import os
import asyncio
import csv
import logging
import re
import xml.etree.ElementTree as ET
from urllib.parse import urlparse, urljoin

import httpx
import psycopg2
from psycopg2 import errors
import psycopg2.extras
import feedparser
import dateparser
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright, TimeoutError as PlaywrightTimeout

# ==============================================================================
# CONFIGURATION
# ==============================================================================
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)

# 1. NEW DATABASE NAME
DB_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "user": "postgres",
    "password": os.environ["DB_PASSWORD"],          # <-- Confirm your password here
    "dbname": "preprocessed_tech_news_db", # NEW: Dedicated database for preprocessed data
}

MAX_CONCURRENT_PAGES = 20  # 20 tabs concurrently for maximum speed
BATCH_SIZE = 100             # Fetch 100 pending URLs from DB at a time

TARGET_SOURCES = [
    "https://techcrunch.com/", "https://www.theverge.com/", "https://arstechnica.com/", 
    "https://www.wired.com/", "https://www.zdnet.com/", "https://www.cnet.com/", 
    "https://www.engadget.com/", "https://gizmodo.com/", "https://mashable.com/", 
    "https://thenextweb.com/", "https://venturebeat.com/", "https://www.theregister.com/", 
    "https://slashdot.org/", "https://hackaday.com/", "https://www.techradar.com/", 
    "https://www.pcmag.com/", "https://www.digitaltrends.com/", "https://www.geekwire.com/", 
    "https://siliconangle.com/", "https://www.producthunt.com/",
    "https://news.ycombinator.com/", "https://dev.to/", "https://hackernoon.com/", 
    "https://www.technologyreview.com/", "https://spectrum.ieee.org/", "https://www.cio.com/", 
    "https://www.computerworld.com/", "https://www.infoworld.com/", "https://www.networkworld.com/", 
    "https://www.csoonline.com/", "https://www.darkreading.com/", "https://www.bleepingcomputer.com/", 
    "https://thehackernews.com/", "https://krebsonsecurity.com/", "https://www.securityweek.com/", 
    "https://www.cyberscoop.com/", "https://www.tomshardware.com/", "https://www.servethehome.com/", 
    "https://www.pcgamer.com/", "https://www.rockpapershotgun.com/",
    "https://www.eurogamer.net/", "https://kotaku.com/", "https://www.polygon.com/", 
    "https://www.androidauthority.com/", "https://9to5mac.com/", "https://9to5google.com/", 
    "https://www.macrumors.com/", "https://www.imore.com/", "https://appleinsider.com/", 
    "https://www.windowscentral.com/", "https://www.neowin.net/", "https://www.onmsft.com/", 
    "https://www.thurrott.com/", "https://www.startupnation.com/", "https://www.inc.com/technology", 
    "https://www.fastcompany.com/technology", "https://www.businessinsider.com/tech", 
    "https://www.forbes.com/technology/", "https://www.wsj.com/tech", "https://techinasia.com/",
    "https://www.siliconrepublic.com/", "https://www.computing.co.uk/", "https://www.v3.co.uk/", 
    "https://www.itpro.com/", "https://www.channelweb.co.uk/", "https://www.crn.com/", 
    "https://www.channelfutures.com/", "https://www.datamation.com/", "https://www.programmableweb.com/", 
    "https://www.infoq.com/", "https://thenewstack.io/", "https://devops.com/", 
    "https://www.cloudcomputing-news.net/", "https://www.datacenterdynamics.com/", "https://www.nextplatform.com/", 
    "https://www.coindesk.com/", "https://cointelegraph.com/", "https://decrypt.co/", 
    "https://www.theblock.co/", "https://www.wired.co.uk/",
    "https://www.techspot.com/", "https://www.guru3d.com/", "https://www.overclock3d.net/", 
    "https://www.bit-tech.net/", "https://www.kitguru.net/", "https://www.techpowerup.com/", 
    "https://www.hardwaretimes.com/", "https://www.notebookcheck.net/", "https://www.laptopmag.com/", 
    "https://www.techrepublic.com/", "https://www.esecurityplanet.com/", "https://www.govtech.com/", 
    "https://www.healthcareitnews.com/", "https://www.mobihealthnews.com/", "https://www.medtechdive.com/", 
    "https://www.educationdive.com/", "https://www.edsurge.com/", "https://www.iste.org/", 
    "https://www.techhive.com/", "https://www.androidpolice.com/"
]

# ==============================================================================
# DATABASE FUNCTIONS
# ==============================================================================
def setup_database():
    # Connect to default postgres DB to create the new DB
    conn = psycopg2.connect(dbname="postgres", user=DB_CONFIG["user"], password=DB_CONFIG["password"], host=DB_CONFIG["host"], port=DB_CONFIG["port"])
    conn.autocommit = True
    try:
        with conn.cursor() as cur:
            cur.execute(f'CREATE DATABASE "{DB_CONFIG["dbname"]}";')
            logging.info(f"✅ Database '{DB_CONFIG['dbname']}' created.")
    except errors.DuplicateDatabase:
        logging.info(f"ℹ️ Database '{DB_CONFIG['dbname']}' already exists.")
    finally:
        conn.close()

    # Connect to the NEW database to create the table
    conn = psycopg2.connect(**DB_CONFIG)
    try:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS articles (
                    url TEXT PRIMARY KEY,
                    title TEXT,
                    content TEXT,
                    publish_date TEXT,
                    status TEXT DEFAULT 'pending',
                    error_message TEXT
                );
            """)
        conn.commit()
        logging.info("✅ Table 'articles' is ready in the new database.")
    finally:
        conn.close()

def seed_pending_urls(urls):
    """Insert new URLs into DB as 'pending', ignoring duplicates."""
    if not urls:
        return
    conn = psycopg2.connect(**DB_CONFIG)
    try:
        with conn.cursor() as cur:
            args = [(url, 'pending') for url in urls]
            psycopg2.extras.execute_batch(
                cur, 
                "INSERT INTO articles (url, status) VALUES (%s, %s) ON CONFLICT (url) DO NOTHING;", 
                args
            )
        conn.commit()
        logging.info(f"💾 Seeded {len(urls)} new URLs into database as 'pending'.")
    finally:
        conn.close()

def get_pending_batch(limit):
    """Fetch a batch of URLs that are still pending."""
    conn = psycopg2.connect(**DB_CONFIG)
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT url FROM articles WHERE status = 'pending' LIMIT %s;", (limit,))
            return [row[0] for row in cur.fetchall()]
    finally:
        conn.close()

def update_article_status(url, status, title=None, content=None, publish_date=None, error_msg=None):
    """Update the article's status and data."""
    conn = psycopg2.connect(**DB_CONFIG)
    try:
        with conn.cursor() as cur:
            if status == 'success':
                cur.execute("""
                    UPDATE articles 
                    SET status = 'success', title = %s, content = %s, publish_date = %s
                    WHERE url = %s;
                """, (title, content, publish_date, url))
            else:
                # Handles 'failed', 'captcha', and the new 'filtered' status
                cur.execute("""
                    UPDATE articles 
                    SET status = %s, error_message = %s
                    WHERE url = %s;
                """, (status, error_msg, url))
        conn.commit()
    finally:
        conn.close()

# ==============================================================================
# DISCOVERY MODULE
# ==============================================================================
async def parse_sitemap(client, url, visited, discovered):
    if url in visited:
        return
    visited.add(url)
    try:
        response = await client.get(url)
        if response.status_code != 200:
            return
        root = ET.fromstring(response.text)
        namespaces = {'ns': 'http://www.sitemaps.org/schemas/sitemap/0.9'}
        
        sitemaps = root.findall('.//ns:sitemap/ns:loc', namespaces)
        if sitemaps:
            await asyncio.gather(*[parse_sitemap(client, sm.text, visited, discovered) for sm in sitemaps if sm.text])
            return
            
        urls = root.findall('.//ns:url/ns:loc', namespaces)
        for u in urls:
            if u.text:
                discovered.add(u.text)
    except Exception:
        pass

async def discover_from_site(client, base_url, all_discovered):
    domain = urlparse(base_url).netloc
    logging.info(f"🔍 Scanning: {domain}")

    sitemap_candidates = [
        urljoin(base_url, "sitemap.xml"), urljoin(base_url, "sitemap_index.xml"),
        urljoin(base_url, "post-sitemap.xml"), urljoin(base_url, "news-sitemap.xml"),
    ]
    
    visited = set()
    found = False
    for sitemap_url in sitemap_candidates:
        initial_count = len(all_discovered)
        await parse_sitemap(client, sitemap_url, visited, all_discovered)
        if len(all_discovered) > initial_count:
            logging.info(f"🗺️ Found {len(all_discovered) - initial_count} URLs via Sitemap: {sitemap_url}")
            found = True
            break

    if not found:
        rss_candidates = [urljoin(base_url, "feed/"), urljoin(base_url, "feed.xml"), urljoin(base_url, "rss.xml")]
        for rss_url in rss_candidates:
            try:
                feed = await asyncio.to_thread(feedparser.parse, rss_url)
                if feed.entries:
                    for entry in feed.entries:
                        if entry.link:
                            all_discovered.add(entry.link)
                    logging.info(f"📰 Found URLs via RSS at {rss_url}")
                    break 
            except Exception:
                continue

async def run_discovery():
    logging.info("Phase 1: Discovering URLs via Sitemaps & RSS...")
    all_discovered = set()
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    limits = httpx.Limits(max_connections=100, max_keepalive_connections=20)
    
    async with httpx.AsyncClient(timeout=15.0, follow_redirects=True, headers=headers, limits=limits) as client:
        tasks = [discover_from_site(client, url, all_discovered) for url in TARGET_SOURCES]
        await asyncio.gather(*tasks)
    
    logging.info(f"✅ Discovery Complete: Found {len(all_discovered)} total candidate URLs.")
    seed_pending_urls(list(all_discovered))

# ==============================================================================
# SCRAPER MODULE
# ==============================================================================
def extract_article_data(html, url):
    soup = BeautifulSoup(html, "html.parser")
    title = ""
    og_title = soup.select_one('meta[property="og:title"]')
    if og_title:
        title = og_title.get("content", "").strip()
    if not title:
        h1 = soup.find("h1")
        title = h1.get_text(" ", strip=True) if h1 else (soup.title.string.strip() if soup.title else "")

    date_str = ""
    time_tag = soup.find("time")
    if time_tag and time_tag.get("datetime"):
        date_str = time_tag["datetime"]
    else:
        text = soup.get_text(" ", strip=True)[:500]
        match = re.search(r"\b\d{4}-\d{2}-\d{2}\b|\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]* \d{1,2},? \d{4}\b", text, re.IGNORECASE)
        if match:
            date_str = match.group(0)
    
    if date_str:
        parsed_date = dateparser.parse(date_str)
        if parsed_date:
            date_str = parsed_date.strftime("%Y-%m-%d")

    content = ""
    candidates = soup.select('[itemprop="articleBody"], article, main, .post-content, .entry-content')
    if candidates:
        best_candidate = max(candidates, key=lambda el: len(el.get_text(" ", strip=True)))
        for unwanted in best_candidate.select("script, style, nav, footer, header, aside, form, button, iframe"):
            unwanted.decompose()
        paragraphs = [p.get_text(" ", strip=True) for p in best_candidate.find_all("p")]
        paragraphs = [p for p in paragraphs if len(p) > 30]
        content = "\n\n".join(paragraphs)

    if not content and soup.body:
        content = soup.body.get_text(" ", strip=True)

    return title, date_str, content

def is_captcha(html):
    indicators = ["checking your browser", "cloudflare", "access denied", "captcha", "incapsula"]
    text = html.lower()
    return any(ind in text for ind in indicators)

async def process_single_url(url, page_semaphore, context, httpx_client):
    html = None
    try:
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        response = await httpx_client.get(url, headers=headers)
        response.raise_for_status()
        if response.status_code in (401, 403, 429):
            raise Exception(f"HTTP {response.status_code}")
        html = response.text
        if is_captcha(html):
            raise Exception("CAPTCHA detected")
        if len(html) < 3000: 
            raise Exception("Content too short")
    except Exception as e:
        async with page_semaphore:
            page = await context.new_page()
            try:
                resp = await page.goto(url, wait_until="domcontentloaded", timeout=15000)
                if resp and resp.status in (401, 403, 429):
                    raise Exception(f"HTTP {resp.status}")
                await page.wait_for_timeout(1000)
                html = await page.content()
                if is_captcha(html):
                    raise Exception("CAPTCHA detected")
            finally:
                await page.close()

    try:
        title, date, content = extract_article_data(html, url)
        
        # ======================================================================
        # 2. PREPROCESSING RULES APPLIED HERE
        # ======================================================================
        title_len = len(title) if title else 0
        content_len = len(content) if content else 0
        
        if title_len == 0:
            raise Exception("No title found")
        if title_len > 65:
            raise Exception(f"FILTERED: Title too long ({title_len} chars > 65)")
        if content_len < 200:
            raise Exception(f"FILTERED: Content too short ({content_len} chars < 200)")
        # ======================================================================
        
        # Directly save to DB if it passes all checks
        update_article_status(url, 'success', title, content, date)
        logging.info(f"✅ Success: {title[:50]}...")
        
    except Exception as e:
        error = str(e)
        # Distinguish between actual failures and preprocessing filters
        if 'FILTERED' in error:
            status = 'filtered'
            logging.debug(f"⚠️ Filtered: {url} | Reason: {error}")
        else:
            status = 'captcha' if 'CAPTCHA' in error else 'failed'
            logging.debug(f"❌ Failed ({status}): {url} | Reason: {error}")
            
        update_article_status(url, status, error_msg=error)

# ==============================================================================
# MAIN ORCHESTRATION
# ==============================================================================
async def run_scraping_loop():
    logging.info("Phase 2: Starting Database-Driven Scraping Loop...")
    
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
        
        limits = httpx.Limits(max_connections=100, max_keepalive_connections=20)
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True, limits=limits) as httpx_client:
            page_semaphore = asyncio.Semaphore(MAX_CONCURRENT_PAGES)
            
            while True:
                pending_urls = get_pending_batch(BATCH_SIZE)
                if not pending_urls:
                    logging.info("🎉 No more pending URLs. Scraping is 100% complete!")
                    break
                
                logging.info(f"🚀 Fetching & scraping batch of {len(pending_urls)} articles...")
                
                tasks = [
                    process_single_url(url, page_semaphore, context, httpx_client)
                    for url in pending_urls
                ]
                await asyncio.gather(*tasks, return_exceptions=True)
                
        await browser.close()

def export_to_csv():
    logging.info("Phase 3: Exporting successful (preprocessed) articles to CSV...")
    conn = psycopg2.connect(**DB_CONFIG)
    try:
        with conn.cursor() as cur:
            # Only exports rows that passed the preprocessing and are marked 'success'
            cur.execute("SELECT url, title, publish_date, content FROM articles WHERE status = 'success';")
            rows = cur.fetchall()
            cols = [desc[0] for desc in cur.description]
        
        with open("preprocessed_scraped_news.csv", "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=cols)
            writer.writeheader()
            for row in rows:
                writer.writerow(dict(zip(cols, row)))
        logging.info(f"✅ Exported {len(rows)} preprocessed articles to preprocessed_scraped_news.csv")
    finally:
        conn.close()

async def main():
    setup_database()
    await run_discovery()
    await run_scraping_loop()
    export_to_csv()
    logging.info("🏁 Entire pipeline finished successfully.")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logging.info("⏸️ Scraping interrupted. Progress is safely saved in the database.") 