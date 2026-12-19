import sys
import csv
import re
import time
import asyncio
import logging
from pathlib import Path
from datetime import datetime
from urllib.parse import urlparse

import httpx
import dateparser
from bs4 import BeautifulSoup

# ✅ Large CSV content handle karne ke liye
csv.field_size_limit(sys.maxsize)

# ============================== CONFIG ==============================
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%H:%M:%S"
)
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)

INPUT_CSV = Path(r"I:\Amazon\Playwright\all_scrap_data.csv")
OUTPUT_CSV = Path(r"I:\Amazon\Playwright\all_scrap_data_with_dates.csv")

CONCURRENT_WORKERS = 20        # Parallel requests
REQUEST_TIMEOUT = 15           # Seconds
MAX_RETRIES = 2
MIN_INTERVAL_PER_DOMAIN = 0.3  # Politeness delay
USER_AGENT = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36")

# ============================== DATE EXTRACTION STRATEGIES ==============================

def extract_date_from_url(url):
    """URL se date extract karta hai (e.g., /2024/01/15/article-name)"""
    if not url or not isinstance(url, str):
        return None
    
    patterns = [
        r"/(\d{4})/(\d{1,2})/(\d{1,2})/",           # /2024/01/15/
        r"/(\d{4})/(\d{1,2})/(\d{1,2})[^/]",        # /2024/01/15-
        r"/(\d{4})-(\d{2})-(\d{2})/",               # /2024-01-15/
        r"[\?&]date=(\d{4})-?(\d{2})-?(\d{2})",     # ?date=2024-01-15
        r"/(\d{4})/(\d{2})/",                        # /2024/01/ (month only)
    ]
    
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            groups = match.groups()
            try:
                if len(groups) == 3:
                    year, month, day = int(groups[0]), int(groups[1]), int(groups[2])
                    if 1990 <= year <= 2030 and 1 <= month <= 12 and 1 <= day <= 31:
                        return f"{year:04d}-{month:02d}-{day:02d}"
                elif len(groups) == 2:
                    year, month = int(groups[0]), int(groups[1])
                    if 1990 <= year <= 2030 and 1 <= month <= 12:
                        return f"{year:04d}-{month:02d}-01"
            except (ValueError, IndexError):
                continue
    return None


def extract_date_from_meta(soup):
    """HTML meta tags se date extract karta hai"""
    # Priority order of meta tags
    selectors = [
        ('meta', {'property': 'article:published_time'}),
        ('meta', {'property': 'og:article:published_time'}),
        ('meta', {'name': 'publication_date'}),
        ('meta', {'name': 'publishdate'}),
        ('meta', {'name': 'date'}),
        ('meta', {'itemprop': 'datePublished'}),
        ('meta', {'property': 'og:published_time'}),
        ('meta', {'name': 'publish_date'}),
        ('meta', {'name': 'sailthru.date'}),
        ('time', {'itemprop': 'datePublished'}),
    ]
    
    for tag_name, attrs in selectors:
        tag = soup.find(tag_name, attrs=attrs)
        if tag:
            content = tag.get('content') or tag.get('datetime') or tag.get_text()
            if content:
                parsed = dateparser.parse(content.strip())
                if parsed:
                    return parsed.strftime("%Y-%m-%d")
    return None


def extract_date_from_json_ld(soup):
    """JSON-LD structured data se date extract karta hai"""
    scripts = soup.find_all('script', type='application/ld+json')
    for script in scripts:
        try:
            import json
            data = json.loads(script.string)
            
            # Handle both single object and list
            items = data if isinstance(data, list) else [data]
            
            for item in items:
                # NewsArticle, Article, BlogPosting, etc.
                if isinstance(item, dict):
                    date_str = (item.get('datePublished') or 
                               item.get('dateCreated') or
                               item.get('dateModified'))
                    if date_str:
                        parsed = dateparser.parse(str(date_str))
                        if parsed:
                            return parsed.strftime("%Y-%m-%d")
        except Exception:
            continue
    return None


def extract_date_from_time_tag(soup):
    """<time> tags se date extract karta hai"""
    time_tags = soup.find_all('time')
    for tag in time_tags:
        datetime_attr = tag.get('datetime')
        if datetime_attr:
            parsed = dateparser.parse(datetime_attr)
            if parsed and parsed.year > 1990:
                return parsed.strftime("%Y-%m-%d")
        text = tag.get_text(strip=True)
        if text:
            parsed = dateparser.parse(text)
            if parsed and parsed.year > 1990:
                return parsed.strftime("%Y-%m-%d")
    return None


def extract_date_from_text(soup):
    """Article body se date patterns extract karta hai (fallback)"""
    # Remove scripts and styles
    for bad in soup(['script', 'style', 'nav', 'footer', 'header']):
        bad.decompose()
    
    text = soup.get_text(' ', strip=True)[:3000]  # First 3000 chars
    
    # Common date patterns
    patterns = [
        r'\b(\d{4}-\d{2}-\d{2})[T ]\d{2}:\d{2}:\d{2}',  # ISO format
        r'\b(\d{4}-\d{2}-\d{2})\b',                        # YYYY-MM-DD
        r'\b(\d{2}/\d{2}/\d{4})\b',                        # DD/MM/YYYY
        r'\b((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{1,2},?\s+\d{4})\b',
        r'\b(\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{4})\b',
    ]
    
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            parsed = dateparser.parse(match.group(1))
            if parsed and 1990 < parsed.year < 2030:
                return parsed.strftime("%Y-%m-%d")
    return None


# ============================== MAIN EXTRACTION PIPELINE ==============================

class DomainRateLimiter:
    """Har domain par requests ko rate limit karta hai"""
    def __init__(self):
        self.next_slot = {}
        self.lock = asyncio.Lock()
    
    async def wait(self, url):
        host = urlparse(url).netloc
        async with self.lock:
            now = time.monotonic()
            slot = max(now, self.next_slot.get(host, 0)) + MIN_INTERVAL_PER_DOMAIN
            self.next_slot[host] = slot
        delay = slot - time.monotonic()
        if delay > 0:
            await asyncio.sleep(delay)


async def fetch_and_extract_date(client, url, rate_limiter):
    """URL se publish date extract karta hai (multiple strategies)"""
    if not url or not isinstance(url, str) or not url.startswith('http'):
        return None
    
    # Strategy 1: URL se date (fastest)
    date_from_url = extract_date_from_url(url)
    if date_from_url:
        return date_from_url
    
    # Strategy 2-5: Webpage fetch karke date nikalna
    await rate_limiter.wait(url)
    
    for attempt in range(MAX_RETRIES):
        try:
            response = await client.get(url, follow_redirects=True, timeout=REQUEST_TIMEOUT)
            if response.status_code != 200:
                return None
            
            html = response.text
            soup = BeautifulSoup(html, 'html.parser')
            
            # Strategy 2: Meta tags
            date = extract_date_from_meta(soup)
            if date:
                return date
            
            # Strategy 3: JSON-LD
            date = extract_date_from_json_ld(soup)
            if date:
                return date
            
            # Strategy 4: <time> tags
            date = extract_date_from_time_tag(soup)
            if date:
                return date
            
            # Strategy 5: Text patterns (fallback)
            date = extract_date_from_text(soup)
            if date:
                return date
            
            return None
            
        except Exception as e:
            if attempt < MAX_RETRIES - 1:
                await asyncio.sleep(1 + attempt)
            else:
                logging.debug(f"Failed to fetch {url}: {str(e)[:80]}")
                return None
    
    return None


async def process_row(row_idx, row, client, rate_limiter, results, progress):
    """Ek row ko process karta hai"""
    url = row.get('url') or row.get('news_url') or row.get('news_url_clean') or ''
    existing_date = row.get('publish_date') or row.get('published_at_utc') or ''
    
    # Agar already date hai, to skip karo
    if existing_date and str(existing_date).strip() and str(existing_date).lower() not in ['nan', 'none', 'null', '']:
        results[row_idx] = existing_date
        progress['skipped'] += 1
        if progress['skipped'] % 1000 == 0:
            logging.info(f"⏭️  Skipped {progress['skipped']} rows (already have dates)")
        return
    
    # Date extract karo
    date = await fetch_and_extract_date(client, url, rate_limiter)
    results[row_idx] = date if date else ''
    
    progress['processed'] += 1
    if progress['processed'] % 100 == 0:
        total = progress['processed'] + progress['skipped']
        logging.info(f"📊 Progress: {total} rows | Extracted: {progress['processed']} | Skipped: {progress['skipped']}")


async def main():
    logging.info(f"📂 Reading CSV: {INPUT_CSV}")
    
    # CSV read karo
    rows = []
    with open(INPUT_CSV, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames
        for row in reader:
            rows.append(row)
    
    logging.info(f"✅ Loaded {len(rows)} rows")
    logging.info(f"📋 Columns: {fieldnames}")
    
    # Check karo ki publish_date column hai ya nahi
    date_column = None
    for candidate in ['publish_date', 'published_date', 'published_at_utc', 'date', 'published_time']:
        if candidate in fieldnames:
            date_column = candidate
            break
    
    # Agar column nahi hai, to add karo
    if date_column is None:
        date_column = 'publish_date'
        fieldnames = list(fieldnames) + [date_column]
        for row in rows:
            row[date_column] = ''
        logging.info(f"➕ Added new column: {date_column}")
    else:
        logging.info(f"✅ Using existing column: {date_column}")
    
    # Count karo kitni rows mein date missing hai
    missing_count = sum(
        1 for row in rows 
        if not row.get(date_column) or str(row.get(date_column)).strip().lower() in ['', 'nan', 'none', 'null']
    )
    logging.info(f"🔍 Rows missing publish_date: {missing_count} / {len(rows)}")
    
    if missing_count == 0:
        logging.info("✅ All rows already have publish_date. Nothing to do!")
        return
    
    # Process shuru karo
    results = [''] * len(rows)
    progress = {'processed': 0, 'skipped': 0}
    rate_limiter = DomainRateLimiter()
    
    async with httpx.AsyncClient(
        headers={'User-Agent': USER_AGENT},
        timeout=httpx.Timeout(REQUEST_TIMEOUT),
        limits=httpx.Limits(max_connections=CONCURRENT_WORKERS + 10, max_keepalive_connections=CONCURRENT_WORKERS),
    ) as client:
        
        # Tasks create karo
        tasks = []
        for idx, row in enumerate(rows):
            tasks.append(process_row(idx, row, client, rate_limiter, results, progress))
        
        logging.info(f"🚀 Starting extraction with {CONCURRENT_WORKERS} concurrent workers...")
        start_time = time.monotonic()
        
        # Process in batches to avoid memory issues
        batch_size = 500
        for i in range(0, len(tasks), batch_size):
            batch = tasks[i:i + batch_size]
            await asyncio.gather(*batch)
            
            # Har batch ke baad save karo (resume capability)
            save_progress(rows, results, fieldnames, date_column, OUTPUT_CSV)
        
        elapsed = time.monotonic() - start_time
    
    # Final save
    save_progress(rows, results, fieldnames, date_column, OUTPUT_CSV)
    
    # Statistics
    success_count = sum(1 for r in results if r)
    logging.info(f"\n{'='*60}")
    logging.info(f"✅ EXTRACTION COMPLETE in {elapsed:.1f} seconds")
    logging.info(f"📊 Total rows: {len(rows)}")
    logging.info(f"📅 Dates extracted: {success_count}")
    logging.info(f"❌ Dates not found: {len(rows) - success_count}")
    logging.info(f"📁 Output saved to: {OUTPUT_CSV}")
    logging.info(f"{'='*60}")


def save_progress(rows, results, fieldnames, date_column, output_path):
    """Progress save karta hai CSV mein"""
    with open(output_path, 'w', newline='', encoding='utf-8-sig') as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for idx, row in enumerate(rows):
            row_copy = dict(row)
            if results[idx]:
                row_copy[date_column] = results[idx]
            writer.writerow(row_copy)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logging.info("\n⚠️ Interrupted by user. Progress has been saved.")