import pandas as pd
import re
import json
import os

# ================= CONFIGURATION =================
INPUT_FILE = "scraped_articles.jsonl"
OUTPUT_FILE_CLEAN_JSONL = "cleaned_articles.jsonl"
OUTPUT_FILE_CLEAN_CSV = "cleaned_articles.csv" # Analysis ke liye CSV behtar hota hai

# ================= DATA LOADING =================
print("📂 Raw data load ho raha hai...")
try:
    # JSONL file ko Pandas DataFrame mein convert karna
    with open(INPUT_FILE, 'r', encoding='utf-8') as f:
        data = [json.loads(line) for line in f]
    
    df = pd.DataFrame(data)
    print(f"✅ Total raw records loaded: {len(df)}")
except FileNotFoundError:
    print(f"❌ Error: {INPUT_FILE} file nahi mili. Pehle scraping run karein.")
    exit()

# ================= DATA QUALITY PIPELINE =================

def clean_text(text):
    """Text mein se HTML tags, extra spaces, aur weird characters hatata hai."""
    if not isinstance(text, str):
        return ""
    
    # 1. Residual HTML tags hatana (agar BeautifulSoup se kuch reh gaya ho)
    text = re.sub(r'<[^>]+>', ' ', text)
    
    # 2. Multiple spaces, tabs, aur newlines ko single space mein convert karna
    text = re.sub(r'\s+', ' ', text)
    
    # 3. Leading aur trailing spaces hatana
    text = text.strip()
    
    return text

print("\n🧹 Data Cleaning Pipeline Shuru...")

# 1. MISSING VALUES HANDLE KARNA
# Agar URL, Title, ya Content bilkul khali (NaN) ya None hai, toh us row ko drop kar do
initial_count = len(df)
df = df.dropna(subset=['url', 'title', 'content'])
print(f"✅ Step 1: Missing values hata diye gaye. ({initial_count} -> {len(df)} records)")

# 2. DUPLICATES HATANA
# Agar same URL do baar aa gaya hai, toh sirf pehla wala rakho
df = df.drop_duplicates(subset=['url'], keep='first')
print(f"✅ Step 2: Duplicate URLs hata diye gaye. (Ab {len(df)} records)")

# 3. TEXT CLEANING APPLY KARNA
print("⏳ Text cleaning ho rahi hai (HTML tags, extra spaces removal)...")
df['title'] = df['title'].apply(clean_text)
df['content'] = df['content'].apply(clean_text)

# 4. CONTENT LENGTH FILTER (Quality Check)
# Agar content safai ke baad bhi 150 characters se chota hai, toh woh valid article nahi hai
df['content_length'] = df['content'].apply(len)
df = df[df['content_length'] >= 150]
print(f"✅ Step 3: Boht chote/be-maani contents hata diye gaye. (Ab {len(df)} records)")

# 5. PUBLISH DATE STANDARDIZATION (Optional but recommended)
# Agar date 'Unknown' hai, toh usay 'Not Available' se replace karo taake consistent rahe
df['publish_date'] = df['publish_date'].replace(['Unknown', 'unknown', ''], 'Not Available')

# Unnecessary columns drop karna (jaise content_length jo sirf checking ke liye tha)
df = df.drop(columns=['content_length'])

# Reset index taake IDs 1 se start hon aur sequential hon
df = df.reset_index(drop=True)
df['id'] = df.index + 1

# ================= SAVE CLEANED DATA =================
print("\n💾 Cleaned data save ho raha hai...")

# 1. JSONL format mein save (Agar aapko baad mein scraping resume karni ho ya AI ko dena ho)
df.to_json(OUTPUT_FILE_CLEAN_JSONL, orient='records', lines=True, force_ascii=False)
print(f"✅ Saved to: {OUTPUT_FILE_CLEAN_JSONL}")

# 2. CSV format mein save (Excel ya Data Analysis ke liye behtareen)
df.to_csv(OUTPUT_FILE_CLEAN_CSV, index=False, encoding='utf-8-sig')
print(f"✅ Saved to: {OUTPUT_FILE_CLEAN_CSV}")

print("\n🎉 Data Preprocessing Complete!")
print(f"📊 Summary: {initial_count} Raw Records ➔ {len(df)} High-Quality Records") 