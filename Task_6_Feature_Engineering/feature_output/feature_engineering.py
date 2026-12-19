import sys
import csv
import re
import json
import argparse
import warnings
import numpy as np
import pandas as pd
from pathlib import Path
from urllib.parse import urlparse
from scipy.sparse import save_npz, hstack

# ✅ FIX: Large CSV content handle karne ke liye
csv.field_size_limit(sys.maxsize)
warnings.filterwarnings("ignore", category=FutureWarning)
warnings.filterwarnings("ignore", category=DeprecationWarning)

# ============================== CONFIG ==============================
TECH_KEYWORDS = [
    "artificial intelligence", "ai", "machine learning", "deep learning", "generative ai",
    "smartphone", "iphone", "android", "laptop", "tablet", "gadget", "wearable",
    "software", "hardware", "firmware", "update", "patch", "app", "application",
    "cybersecurity", "hacking", "data breach", "ransomware", "malware", "phishing",
    "cloud computing", "aws", "azure", "server", "data center", "saas",
    "blockchain", "cryptocurrency", "bitcoin", "crypto", "web3", "nft",
    "startup", "funding", "ipo", "acquisition", "venture capital", "unicorn",
    "virtual reality", "vr", "augmented reality", "ar", "metaverse",
    "5g", "6g", "internet of things", "iot", "smart home",
    "robotics", "automation", "chip", "semiconductor", "gpu", "cpu", "processor",
    "tesla", "apple", "google", "microsoft", "meta", "amazon", "nvidia", "openai", "spacex",
    "algorithm", "neural network", "llm", "gpt", "chatbot", "copilot"
]

# ============================== HELPER FUNCTIONS ==============================
def resolve_column(df, candidates):
    for c in candidates:
        if c in df.columns:
            return c
    return None

def clean_text(text):
    if pd.isna(text):
        return ""
    text = str(text).replace("\x00", "")
    text = re.sub(r"\s+", " ", text)
    return text.strip()

def extract_text_features(text):
    if not text:
        return {
            "char_count": 0, "word_count": 0, "sentence_count": 0, "paragraph_count": 0,
            "avg_word_length": 0, "avg_sentence_length": 0, "digit_count": 0,
            "uppercase_count": 0, "uppercase_ratio": 0, "exclamation_count": 0,
            "question_count": 0, "comma_count": 0, "unique_word_ratio": 0, "url_count": 0
        }
    
    words = re.findall(r"\b\w+\b", text)
    word_lengths = [len(w) for w in words]
    sentences = [s for s in re.split(r"[.!?]+", text) if s.strip()]
    paragraphs = [p for p in re.split(r"\n\s*\n", text) if p.strip()]
    
    uppercase_count = sum(1 for c in text if c.isupper())
    
    return {
        "char_count": len(text),
        "word_count": len(words),
        "sentence_count": len(sentences),
        "paragraph_count": len(paragraphs),
        "avg_word_length": np.mean(word_lengths) if word_lengths else 0,
        "avg_sentence_length": len(words) / len(sentences) if sentences else 0,
        "digit_count": sum(1 for c in text if c.isdigit()),
        "uppercase_count": uppercase_count,
        "uppercase_ratio": uppercase_count / len(text) if len(text) > 0 else 0,
        "exclamation_count": text.count("!"),
        "question_count": text.count("?"),
        "comma_count": text.count(","),
        "unique_word_ratio": len(set(w.lower() for w in words)) / len(words) if words else 0,
        "url_count": len(re.findall(r"https?://\S+|www\.\S+", text))
    }

def count_keywords(text, keywords):
    if not text:
        return 0
    text_lower = text.lower()
    return sum(len(re.findall(r"\b" + re.escape(kw) + r"\b", text_lower)) for kw in keywords)

def extract_url_features(url):
    """URL se structural features extract karta hai (domain alag handle hoga)."""
    if pd.isna(url) or not str(url).strip():
        return {"url_length": 0, "url_path_depth": 0, 
                "url_slug_length": 0, "url_https": 0, "url_has_query": 0, "url_has_fragment": 0}
    
    url_str = str(url).strip()
    if "://" not in url_str:
        url_str = "https://" + url_str
        
    try:
        parsed = urlparse(url_str)
        path_parts = [p for p in parsed.path.split("/") if p]
        
        return {
            "url_length": len(url_str),
            "url_path_depth": len(path_parts),
            "url_slug_length": len(path_parts[-1]) if path_parts else 0,
            "url_https": 1 if parsed.scheme.lower() == "https" else 0,
            "url_has_query": 1 if parsed.query else 0,
            "url_has_fragment": 1 if parsed.fragment else 0
        }
    except Exception:
        return {"url_length": len(url_str), "url_path_depth": 0, 
                "url_slug_length": 0, "url_https": 0, "url_has_query": 0, "url_has_fragment": 0}

# ============================== MAIN PIPELINE ==============================
def main(input_file, output_dir):
    print(f"🔄 Loading data from {input_file}...")
    df = pd.read_csv(input_file, encoding="utf-8-sig", engine="python", on_bad_lines="skip")
    print(f"✅ Loaded {len(df)} rows.")
    
    # 1. Columns ko automatically detect karna
    url_col = resolve_column(df, ["news_url_clean", "url", "article_url"])
    title_col = resolve_column(df, ["title_clean", "title", "headline"])
    content_col = resolve_column(df, ["content_clean", "content", "text", "article_content"])
    date_col = resolve_column(df, ["published_at_utc", "publish_date", "published_time", "date"])
    domain_col = resolve_column(df, ["domain", "source_domain"])
    author_col = resolve_column(df, ["author_clean", "author", "writer"])
    
    print(f"📋 Detected columns -> URL: {url_col}, Title: {title_col}, Content: {content_col}, Date: {date_col}")
    
    # 2. Text Normalization
    print("🧹 Normalizing text...")
    df["title_clean_fe"] = df[title_col].apply(clean_text) if title_col else ""
    df["text_clean_fe"] = df[content_col].apply(clean_text) if content_col else ""
    df["title_lower"] = df["title_clean_fe"].str.lower()
    df["text_lower"] = df["text_clean_fe"].str.lower()
    
    # 3. Title Features - ✅ FIX: Drop existing columns before adding to avoid duplicates
    print("📝 Extracting title features...")
    title_features = df["title_clean_fe"].apply(extract_text_features).apply(pd.Series).add_prefix("title_")
    for col in title_features.columns:
        if col in df.columns:
            df = df.drop(columns=[col])
    df = pd.concat([df, title_features], axis=1)
    
    # 4. Body/Content Features - ✅ FIX: Drop existing columns before adding
    print("📄 Extracting body features...")
    body_features = df["text_clean_fe"].apply(extract_text_features).apply(pd.Series).add_prefix("body_")
    for col in body_features.columns:
        if col in df.columns:
            df = df.drop(columns=[col])
    df = pd.concat([df, body_features], axis=1)
    
    # 5. Tech Keyword Features
    print("🔑 Counting tech keywords...")
    if "tech_keyword_count" in df.columns:
        df = df.drop(columns=["tech_keyword_count"])
    if "title_tech_keyword_count" in df.columns:
        df = df.drop(columns=["title_tech_keyword_count"])
    df["tech_keyword_count"] = df["text_clean_fe"].apply(lambda x: count_keywords(x, TECH_KEYWORDS))
    df["title_tech_keyword_count"] = df["title_clean_fe"].apply(lambda x: count_keywords(x, TECH_KEYWORDS))
    
    # 6. URL Features - ✅ FIX: Ensure no duplicate columns
    print("🌐 Extracting URL features...")
    if url_col:
        url_features = df[url_col].apply(extract_url_features).apply(pd.Series)
        for col in url_features.columns:
            if col in df.columns:
                df = df.drop(columns=[col])
        df = pd.concat([df, url_features], axis=1)
        
        # ✅ FIX: Ensure 'domain' column exists without duplicating it
        if "domain" not in df.columns:
            df["domain"] = df[url_col].apply(
                lambda x: urlparse(str(x)).netloc.lower().replace("www.", "") if pd.notna(x) and "://" in str(x) else "unknown"
            )
    else:
        if "domain" not in df.columns:
            df["domain"] = "unknown"
        for col in ["url_length", "url_path_depth", "url_slug_length", "url_https", "url_has_query", "url_has_fragment"]:
            df[col] = 0
    
    # 7. Date/Time Features
    print("📅 Extracting temporal features...")
    if date_col:
        df["published_dt"] = pd.to_datetime(df[date_col], errors="coerce", utc=True)
        
        temporal_cols = ["published_year", "published_month", "published_day", "published_hour", 
                        "published_dayofweek", "published_is_weekend", "published_hour_sin", 
                        "published_hour_cos", "published_day_sin", "published_day_cos", 
                        "article_age_hours", "article_age_days"]
        for col in temporal_cols:
            if col in df.columns:
                df = df.drop(columns=[col])
        
        df["published_year"] = df["published_dt"].dt.year
        df["published_month"] = df["published_dt"].dt.month
        df["published_day"] = df["published_dt"].dt.day
        df["published_hour"] = df["published_dt"].dt.hour
        df["published_dayofweek"] = df["published_dt"].dt.day_of_week
        df["published_is_weekend"] = df["published_dayofweek"].isin([5, 6]).astype(int)
        
        df["published_hour_sin"] = np.sin(2 * np.pi * df["published_hour"] / 24)
        df["published_hour_cos"] = np.cos(2 * np.pi * df["published_hour"] / 24)
        df["published_day_sin"] = np.sin(2 * np.pi * df["published_dayofweek"] / 7)
        df["published_day_cos"] = np.cos(2 * np.pi * df["published_dayofweek"] / 7)
        
        scraped_col = resolve_column(df, ["scraped_at_utc", "scraped_at", "scrape_time"])
        if scraped_col:
            df["scraped_dt"] = pd.to_datetime(df[scraped_col], errors="coerce", utc=True)
            df["article_age_hours"] = (df["scraped_dt"] - df["published_dt"]).dt.total_seconds() / 3600
            df["article_age_days"] = df["article_age_hours"] / 24
        else:
            df["article_age_hours"] = np.nan
            df["article_age_days"] = np.nan
    else:
        for col in ["published_year", "published_month", "published_day", "published_hour", 
                    "published_dayofweek", "published_is_weekend", "published_hour_sin", 
                    "published_hour_cos", "published_day_sin", "published_day_cos", 
                    "article_age_hours", "article_age_days"]:
            if col not in df.columns:
                df[col] = np.nan
            
    # 8. Feature Interactions
    print("🔗 Creating interaction features...")
    interaction_cols = ["title_body_length_ratio", "tech_keyword_density", "title_body_length_difference"]
    for col in interaction_cols:
        if col in df.columns:
            df = df.drop(columns=[col])
    
    df["title_body_length_ratio"] = df["title_word_count"] / df["body_word_count"].replace(0, np.nan)
    df["tech_keyword_density"] = df["tech_keyword_count"] / df["body_word_count"].replace(0, np.nan)
    df["title_body_length_difference"] = df["body_word_count"] - df["title_word_count"]
    
    # 9. Publisher-level statistics
    print("🏢 Calculating publisher-level statistics...")
    domain_stats_cols = ["domain_article_count", "domain_avg_title_words", "domain_avg_body_words", "domain_avg_title_length"]
    for col in domain_stats_cols:
        if col in df.columns:
            df = df.drop(columns=[col])
    
    domain_stats = df.groupby("domain").agg(
        domain_article_count=("title_clean_fe", "count"),
        domain_avg_title_words=("title_word_count", "mean"),
        domain_avg_body_words=("body_word_count", "mean"),
        domain_avg_title_length=("title_char_count", "mean")
    ).reset_index()
    
    df = df.merge(domain_stats, on="domain", how="left")
    
    # ✅ CRITICAL FIX: Remove any remaining duplicate columns before export
    print("🔍 Checking for duplicate columns...")
    if df.columns.duplicated().any():
        duplicates = df.columns[df.columns.duplicated()].tolist()
        print(f"  ⚠️ Found duplicate columns: {set(duplicates)}")
        df = df.loc[:, ~df.columns.duplicated()]
    
    # 10. Final Tabular Features Export
    print("💾 Selecting and exporting final tabular features...")
    
    id_cols = [c for c in [url_col, title_col, "domain", author_col, date_col] if c and c in df.columns]
    
    feature_cols = [
        "title_char_count", "title_word_count", "title_sentence_count", "title_avg_word_length",
        "title_digit_count", "title_uppercase_ratio", "title_exclamation_count", "title_question_count",
        "title_unique_word_ratio", "title_url_count",
        "body_char_count", "body_word_count", "body_sentence_count", "body_paragraph_count",
        "body_avg_word_length", "body_avg_sentence_length", "body_unique_word_ratio",
        "body_digit_count", "body_uppercase_ratio", "body_url_count",
        "tech_keyword_count", "title_tech_keyword_count",
        "url_length", "url_path_depth", "url_slug_length", "url_https", "url_has_query", "url_has_fragment",
        "published_year", "published_month", "published_day", "published_hour", "published_dayofweek",
        "published_is_weekend", "published_hour_sin", "published_hour_cos", "published_day_sin", "published_day_cos",
        "article_age_hours", "article_age_days",
        "title_body_length_ratio", "tech_keyword_density", "title_body_length_difference",
        "domain_article_count", "domain_avg_title_words", "domain_avg_body_words", "domain_avg_title_length"
    ]
    
    feature_cols = [c for c in feature_cols if c in df.columns]
    export_df = df[id_cols + feature_cols].copy()
    
    # ✅ FIX: Safe NaN filling for numeric columns
    numeric_export_cols = export_df.select_dtypes(include=[np.number]).columns.tolist()
    for col in numeric_export_cols:
        export_df[col] = export_df[col].fillna(0)
    
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    
    export_df.to_csv(out_path / "news_engineered_features.csv", index=False, encoding="utf-8-sig")
    
    # 11. TF-IDF Matrices Generation
    print("🔤 Generating TF-IDF matrices (this may take a few minutes for 92k+ rows)...")
    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        import joblib
        
        title_vectorizer = TfidfVectorizer(max_features=5000, ngram_range=(1, 2), min_df=2, stop_words='english')
        body_vectorizer = TfidfVectorizer(max_features=10000, ngram_range=(1, 2), min_df=2, max_df=0.95, stop_words='english')
        
        X_title_tfidf = title_vectorizer.fit_transform(df["title_lower"].fillna(""))
        X_body_tfidf = body_vectorizer.fit_transform(df["text_lower"].fillna(""))
        
        X_combined_tfidf = hstack([X_title_tfidf, X_body_tfidf])
        
        save_npz(out_path / "title_tfidf_matrix.npz", X_title_tfidf)
        save_npz(out_path / "body_tfidf_matrix.npz", X_body_tfidf)
        save_npz(out_path / "combined_tfidf_matrix.npz", X_combined_tfidf)
        
        joblib.dump(title_vectorizer, out_path / "title_tfidf_vectorizer.pkl")
        joblib.dump(body_vectorizer, out_path / "body_tfidf_vectorizer.pkl")
        
        print(f"  ✅ TF-IDF matrices saved:")
        print(f"     - Title: {X_title_tfidf.shape}")
        print(f"     - Body: {X_body_tfidf.shape}")
        print(f"     - Combined: {X_combined_tfidf.shape}")
        
    except ImportError:
        print("  ⚠️ scikit-learn not installed. Skipping TF-IDF generation.")
    
    # 12. Summary Export
    summary = {
        "input_rows": len(df),
        "output_rows": len(export_df),
        "total_tabular_features": len(feature_cols),
        "feature_columns": feature_cols,
        "output_csv": str((out_path / "news_engineered_features.csv").resolve()),
        "tfidf_title_shape": list(X_title_tfidf.shape) if 'X_title_tfidf' in locals() else None,
        "tfidf_body_shape": list(X_body_tfidf.shape) if 'X_body_tfidf' in locals() else None,
        "tfidf_combined_shape": list(X_combined_tfidf.shape) if 'X_combined_tfidf' in locals() else None
    }
    
    with open(out_path / "feature_engineering_summary.json", "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False, default=str)
    
    print(f"\n✅ FEATURE ENGINEERING COMPLETE!")
    print(f"📁 Saved {len(feature_cols)} tabular features for {len(export_df)} articles.")
    print(f"📂 All outputs saved to: {out_path.resolve()}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Complete Feature Engineering for Tech News Data")
    parser.add_argument("--input", default=r"I:\Amazon\Playwright\validation_output\news_accepted.csv", 
                        help="Input CSV file (accepted or clean data)")
    parser.add_argument("--output", default=r"I:\Amazon\Playwright\feature_output", 
                        help="Output directory")
    args = parser.parse_args()
    main(args.input, args.output)