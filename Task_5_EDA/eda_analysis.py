import sys
import csv
import re
import json
import warnings
from pathlib import Path
from urllib.parse import urlparse

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")  # Non-interactive backend for saving plots
import matplotlib.pyplot as plt

# ✅ Large CSV content handle karne ke liye
csv.field_size_limit(sys.maxsize)
warnings.filterwarnings("ignore", category=FutureWarning)

# ============================== CONFIG ==============================
INPUT_PATH = Path(r"I:\Amazon\Playwright\preprocessed_output\news_clean.csv")
OUTPUT_DIR = Path(r"I:\Amazon\Playwright\eda_output")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Plot style
plt.rcParams.update({
    "figure.dpi": 120,
    "figure.figsize": (10, 5),
    "axes.titlesize": 13,
    "axes.labelsize": 11,
})

# Canonical column mapping (aapke preprocessor ke output ke liye)
COLS = {
    "url":       "news_url_clean",
    "title":     "title_clean",
    "content":   "content_clean",
    "published": "published_at_utc",
    "author":    "author_clean",
    "domain":    "domain",
}

MIN_CONTENT_CHARS = 200
MIN_TITLE_CHARS = 8

print(f"📂 Input : {INPUT_PATH}")
print(f"📂 Output: {OUTPUT_DIR}")


# ============================== HELPERS ==============================
def safe_save_plot(fig, name):
    path = OUTPUT_DIR / name
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    print(f"  ✅ Saved plot: {path.name}")


def word_count(value):
    if not isinstance(value, str):
        return 0
    return len(re.findall(r"\b[\w'-]+\b", value, flags=re.UNICODE))


# ============================== 1. LOAD DATA ==============================
print("\n🔄 Loading data...")
if not INPUT_PATH.exists():
    print(f"❌ File not found: {INPUT_PATH}")
    print("   Please run preprocess_data.py first.")
    sys.exit(1)

df = pd.read_csv(INPUT_PATH, encoding="utf-8-sig", engine="python", on_bad_lines="skip")
print(f"✅ Loaded {len(df):,} rows × {df.shape[1]} columns")

# Verify required columns exist
missing_cols = [v for k, v in COLS.items() if v not in df.columns and k in ("url", "title", "content")]
if missing_cols:
    print(f"⚠️  Missing expected columns: {missing_cols}")
    print(f"   Available: {list(df.columns)}")


# ============================== 2. DATASET OVERVIEW ==============================
print("\n📊 Section 2: Dataset overview")
overview = pd.DataFrame({
    "dtype": df.dtypes.astype(str),
    "non_null": df.notna().sum(),
    "missing": df.isna().sum(),
    "missing_pct": (df.isna().mean() * 100).round(2),
    "unique_non_null": df.nunique(dropna=True),
}).sort_values("missing_pct", ascending=False)

overview.to_csv(OUTPUT_DIR / "01_column_profile.csv", encoding="utf-8-sig")
print(f"  Rows: {len(df):,} | Columns: {df.shape[1]:,}")
print(f"  Exact duplicate rows: {int(df.duplicated().sum()):,}")
print(f"  Memory (MB): {round(df.memory_usage(deep=True).sum() / 1024**2, 2)}")


# ============================== 3. MISSINGNESS ==============================
print("\n📊 Section 3: Missingness analysis")
missing_summary = overview[["missing", "missing_pct"]].sort_values("missing_pct", ascending=False)
missing_summary.to_csv(OUTPUT_DIR / "02_missingness_summary.csv", encoding="utf-8-sig")

fig, ax = plt.subplots(figsize=(12, 5))
top_missing = missing_summary.head(15)
ax.barh(top_missing.index[::-1], top_missing["missing_pct"][::-1], color="#4C72B0")
ax.set_xlabel("Missing (%)")
ax.set_title("Missing Values by Column")
ax.set_xlim(0, 100)
for i, (idx, val) in enumerate(zip(top_missing.index[::-1], top_missing["missing_pct"][::-1])):
    ax.text(val + 0.5, i, f"{val:.1f}%", va="center", fontsize=9)
safe_save_plot(fig, "03_missingness_bar.png")


# ============================== 4. TEXT LENGTH FEATURES ==============================
print("\n📊 Section 4: Text length distributions")
title_col = COLS.get("title")
content_col = COLS.get("content")

if title_col and title_col in df.columns:
    df["_title_chars"] = df[title_col].astype(str).str.len()
    df["_title_words"] = df[title_col].astype(str).map(word_count)

if content_col and content_col in df.columns:
    df["_content_chars"] = df[content_col].astype(str).str.len()
    df["_content_words"] = df[content_col].astype(str).map(word_count)

length_cols = [c for c in ["_title_chars", "_title_words", "_content_chars", "_content_words"] if c in df.columns]
if length_cols:
    length_stats = df[length_cols].describe(percentiles=[.01, .05, .25, .5, .75, .95, .99]).T
    length_stats.to_csv(OUTPUT_DIR / "04_text_length_stats.csv", encoding="utf-8-sig")

    for col in length_cols:
        values = pd.to_numeric(df[col], errors="coerce").dropna()
        if len(values) == 0:
            continue
        fig, ax = plt.subplots(figsize=(10, 4))
        ax.hist(values, bins=50, color="#55A868", edgecolor="white")
        ax.set_title(f"Distribution of {col}")
        ax.set_xlabel(col)
        ax.set_ylabel("Number of articles")
        ax.axvline(values.median(), color="red", linestyle="--", label=f"Median: {values.median():.0f}")
        ax.legend()
        safe_save_plot(fig, f"05_hist_{col}.png")


# ============================== 5. DOMAIN DISTRIBUTION ==============================
print("\n📊 Section 5: Source/domain distribution")
domain_col = COLS.get("domain")
if domain_col and domain_col in df.columns:
    source_counts = df[domain_col].fillna("(missing domain)").value_counts()
    source_counts.rename("articles").to_csv(OUTPUT_DIR / "06_source_distribution.csv", encoding="utf-8-sig")

    # Top 25 domains bar chart
    fig, ax = plt.subplots(figsize=(12, 7))
    top25 = source_counts.head(25).sort_values()
    ax.barh(top25.index, top25.values, color="#4C72B0")
    ax.set_xlabel("Articles")
    ax.set_title("Top 25 Domains by Article Count")
    for i, (name, val) in enumerate(zip(top25.index, top25.values)):
        ax.text(val + max(top25.values) * 0.01, i, f"{val:,}", va="center", fontsize=9)
    safe_save_plot(fig, "07_top_domains.png")

    # Share %
    share_pct = (source_counts / source_counts.sum() * 100).round(2).rename("share_pct")
    share_pct.to_csv(OUTPUT_DIR / "08_domain_share_pct.csv", encoding="utf-8-sig")

    # Content length by domain
    if "_content_words" in df.columns:
        source_length = df.groupby(domain_col, dropna=False).agg(
            articles=("_content_words", "size"),
            median_content_words=("_content_words", "median"),
            mean_content_words=("_content_words", "mean"),
            p95_content_words=("_content_words", lambda s: s.quantile(.95)),
        ).query("articles >= 5").sort_values("articles", ascending=False).round(1).head(30)
        source_length.to_csv(OUTPUT_DIR / "09_domain_content_length.csv", encoding="utf-8-sig")
else:
    print("  ⚠️  No domain column found.")


# ============================== 6. PUBLICATION TIME PATTERNS ==============================
print("\n📊 Section 6: Publication-time patterns")
pub_col = COLS.get("published")
if pub_col and pub_col in df.columns:
    df["_published_dt"] = pd.to_datetime(df[pub_col], errors="coerce", utc=True)
    valid_pub = df["_published_dt"].dropna()
    print(f"  Valid timestamps: {len(valid_pub):,} / {len(df):,}")

    if len(valid_pub):
        print(f"  Earliest: {valid_pub.min()}")
        print(f"  Latest  : {valid_pub.max()}")
        print(f"  Coverage days: {round((valid_pub.max() - valid_pub.min()).total_seconds() / 86400, 2)}")

        df["_published_date"] = df["_published_dt"].dt.floor("D")
        df["_published_hour"] = df["_published_dt"].dt.hour
        df["_published_day_name"] = df["_published_dt"].dt.day_name()

        # Daily articles
        daily = df.groupby("_published_date").size()
        fig, ax = plt.subplots(figsize=(14, 4))
        ax.plot(daily.index, daily.values, color="#4C72B0", linewidth=1)
        ax.fill_between(daily.index, daily.values, alpha=0.3, color="#4C72B0")
        ax.set_title("Articles per Publication Day (UTC)")
        ax.set_xlabel("Publication date")
        ax.set_ylabel("Articles")
        safe_save_plot(fig, "10_daily_publications.png")

        # Hourly distribution
        hourly = df["_published_hour"].value_counts().sort_index().reindex(range(24), fill_value=0)
        fig, ax = plt.subplots(figsize=(11, 4))
        ax.bar(hourly.index, hourly.values, color="#55A868")
        ax.set_title("Articles by Publication Hour (UTC)")
        ax.set_xlabel("Hour (UTC)")
        ax.set_ylabel("Articles")
        ax.set_xticks(range(24))
        safe_save_plot(fig, "11_hourly_publications.png")

        # Weekday distribution
        order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        weekdays = df["_published_day_name"].value_counts().reindex(order, fill_value=0)
        weekdays.rename("articles").to_csv(OUTPUT_DIR / "12_weekday_distribution.csv", encoding="utf-8-sig")
        fig, ax = plt.subplots(figsize=(9, 4))
        weekdays.plot(kind="bar", ax=ax, color="#DD8452")
        ax.set_title("Articles by Weekday (UTC)")
        ax.set_ylabel("Articles")
        plt.xticks(rotation=30, ha="right")
        safe_save_plot(fig, "13_weekday_publications.png")
else:
    print("  ⚠️  No publication timestamp column found.")


# ============================== 7. DUPLICATES ==============================
print("\n📊 Section 7: Duplicate patterns")
duplicate_stats = {
    "exact_duplicate_rows": int(df.duplicated().sum()),
}
if COLS["url"] in df.columns:
    duplicate_stats["duplicate_url_rows"] = int(df[COLS["url"]].duplicated(keep=False).sum())
if COLS["title"] in df.columns:
    duplicate_stats["duplicate_title_rows"] = int(
        df[COLS["title"]].astype(str).str.strip().duplicated(keep=False).sum()
    )
if COLS["content"] in df.columns:
    duplicate_stats["duplicate_content_rows"] = int(
        df[COLS["content"]].astype(str).str.strip().duplicated(keep=False).sum()
    )

pd.Series(duplicate_stats, name="row_count").to_csv(
    OUTPUT_DIR / "14_duplicate_summary.csv", encoding="utf-8-sig"
)
for k, v in duplicate_stats.items():
    print(f"  {k}: {v:,}")


# ============================== 8. SUSPICIOUS PATTERNS ==============================
print("\n📊 Section 8: Suspicious extraction patterns")
suspicious = pd.Series(False, index=df.index)

if "_content_words" in df.columns:
    suspicious |= df["_content_words"].fillna(0).lt(20)  # very short
    if df["_content_words"].notna().any():
        suspicious |= df["_content_words"].gt(df["_content_words"].quantile(.99))  # very long

if COLS["title"] in df.columns:
    error_pattern = r"access denied|captcha|robot check|page not found|403 forbidden|enable javascript"
    suspicious |= df[COLS["title"]].astype(str).str.contains(error_pattern, case=False, na=False)

if COLS["content"] in df.columns:
    suspicious |= df[COLS["content"]].astype(str).str.contains(error_pattern, case=False, na=False)

suspicious_records = df.loc[suspicious].copy()
suspicious_records.to_csv(OUTPUT_DIR / "15_suspicious_candidates.csv", index=False, encoding="utf-8-sig")
print(f"  Suspicious candidates: {len(suspicious_records):,} / {len(df):,} "
      f"({len(suspicious_records)/max(len(df),1):.1%})")


# ============================== 9. TITLE vs CONTENT LENGTH ==============================
print("\n📊 Section 9: Title vs content length correlation")
if "_title_words" in df.columns and "_content_words" in df.columns:
    pair = df[["_title_words", "_content_words"]].dropna()
    if len(pair) >= 2:
        pearson = round(pair.corr(method="pearson").iloc[0, 1], 3)
        spearman = round(pair.corr(method="spearman").iloc[0, 1], 3)
        print(f"  Pearson : {pearson}")
        print(f"  Spearman: {spearman}")

        fig, ax = plt.subplots(figsize=(8, 6))
        ax.scatter(pair["_title_words"], pair["_content_words"], alpha=0.3, s=10, color="#4C72B0")
        ax.set_title(f"Title length vs Content length (r={pearson})")
        ax.set_xlabel("Title words")
        ax.set_ylabel("Content words")
        safe_save_plot(fig, "16_title_vs_content_scatter.png")


# ============================== 10. NUMERIC CORRELATION MATRIX ==============================
print("\n📊 Section 10: Numeric correlation matrix")
numeric = df.select_dtypes(include=np.number)
if numeric.shape[1] >= 2:
    corr = numeric.corr(numeric_only=True)
    corr.to_csv(OUTPUT_DIR / "17_numeric_correlation.csv", encoding="utf-8-sig")

    fig, ax = plt.subplots(figsize=(max(7, len(corr.columns) * 0.9),
                                    max(5, len(corr.columns) * 0.7)))
    im = ax.imshow(corr, aspect="auto", vmin=-1, vmax=1, cmap="coolwarm")
    ax.set_xticks(range(len(corr.columns)))
    ax.set_xticklabels(corr.columns, rotation=60, ha="right")
    ax.set_yticks(range(len(corr.index)))
    ax.set_yticklabels(corr.index)
    ax.set_title("Numeric Feature Correlation Matrix")
    fig.colorbar(im, ax=ax, label="Correlation")
    # Annotate cells
    for i in range(len(corr.index)):
        for j in range(len(corr.columns)):
            ax.text(j, i, f"{corr.iloc[i, j]:.2f}",
                    ha="center", va="center", fontsize=8,
                    color="white" if abs(corr.iloc[i, j]) > 0.5 else "black")
    safe_save_plot(fig, "18_correlation_heatmap.png")


# ============================== 11. DOMAIN × CONTENT LENGTH ==============================
print("\n📊 Section 11: Domain × content length boxplot (top 15 domains)")
if domain_col and domain_col in df.columns and "_content_words" in df.columns:
    top_domains = df[domain_col].value_counts().head(15).index.tolist()
    subset = df[df[domain_col].isin(top_domains)].dropna(subset=[domain_col, "_content_words"])
    if len(subset) > 0:
        # Clip extreme outliers for visualization
        clip_val = subset["_content_words"].quantile(0.95)
        subset = subset.copy()
        subset["_content_words_clipped"] = subset["_content_words"].clip(upper=clip_val)

        fig, ax = plt.subplots(figsize=(13, 6))
        subset.boxplot(column="_content_words_clipped", by=domain_col, ax=ax, rot=45)
        ax.set_title(f"Content Length (words) by Domain — top 15, clipped at {clip_val:.0f}")
        ax.set_xlabel("Domain")
        ax.set_ylabel("Content words (clipped)")
        fig.suptitle("")  # remove auto-title
        safe_save_plot(fig, "19_domain_content_boxplot.png")


# ============================== 12. FINAL SUMMARY ==============================
print("\n📊 Section 12: Writing EDA summary")
eda_summary = {
    "rows": int(len(df)),
    "columns": int(df.shape[1]),
    "exact_duplicate_rows": int(df.duplicated().sum()),
    "missing_pct_by_column": {str(k): float(v) for k, v in overview["missing_pct"].items()},
    "duplicate_stats": {k: int(v) for k, v in duplicate_stats.items()},
    "suspicious_candidates": int(len(suspicious_records)),
    "detected_fields": COLS,
    "outputs_directory": str(OUTPUT_DIR.resolve()),
}

# Add time range if available
if "_published_dt" in df.columns:
    valid_pub = df["_published_dt"].dropna()
    if len(valid_pub):
        eda_summary["earliest_publication"] = str(valid_pub.min())
        eda_summary["latest_publication"] = str(valid_pub.max())
        eda_summary["coverage_days"] = round((valid_pub.max() - valid_pub.min()).total_seconds() / 86400, 2)

with open(OUTPUT_DIR / "20_eda_summary.json", "w", encoding="utf-8") as f:
    json.dump(eda_summary, f, indent=2, ensure_ascii=False, default=str)


# ============================== DONE ==============================
print("\n" + "=" * 60)
print("✅ EDA COMPLETE")
print("=" * 60)
print(f"📁 All outputs saved to: {OUTPUT_DIR.resolve()}")
print(f"\n📄 Generated files ({len(list(OUTPUT_DIR.iterdir()))}):")
for p in sorted(OUTPUT_DIR.iterdir()):
    size = p.stat().st_size
    print(f"  • {p.name:45s} ({size:>10,} bytes)")

print("\n💡 Key findings to review:")
print(f"  • Total articles analyzed : {len(df):,}")
print(f"  • Exact duplicate rows    : {duplicate_stats['exact_duplicate_rows']:,}")
print(f"  • Suspicious candidates   : {len(suspicious_records):,}")
if "_published_dt" in df.columns:
    valid_pub = df["_published_dt"].dropna()
    if len(valid_pub):
        print(f"  • Date range              : {valid_pub.min().date()} → {valid_pub.max().date()}")