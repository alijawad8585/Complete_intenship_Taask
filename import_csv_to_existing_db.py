import csv
import psycopg2
from pathlib import Path

# ==============================
# 1. CSV FILE LOCATION
# ==============================
CSV_FILE = Path(r"I:\Amazon\Playwright\scraped_news.csv")

# ==============================
# 2. DATABASE SETTINGS
# ==============================
DB_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "user": "postgres",
    "password": "Admin",
    "dbname": "scrap_db"
}

TABLE_NAME = "scrap"


def import_csv_to_database():
    if not CSV_FILE.exists():
        print(f"CSV file not found: {CSV_FILE}")
        return

    connection = None

    try:
        # Connect to the existing database
        connection = psycopg2.connect(**DB_CONFIG)
        cursor = connection.cursor()

        inserted = 0
        skipped = 0

        # Read CSV records
        with CSV_FILE.open(
            "r", encoding="utf-8-sig", newline=""
        ) as file:
            reader = csv.DictReader(file)

            required_columns = {
                "website",
                "headline",
                "article_title",
                "link",
                "date",
                "article"
            }

            if not reader.fieldnames:
                raise ValueError("CSV file is empty or has no headers.")

            missing = required_columns - set(reader.fieldnames)

            if missing:
                raise ValueError(
                    f"Missing CSV columns: {', '.join(sorted(missing))}"
                )

            for row in reader:
                link = (row.get("link") or "").strip()

                # Avoid importing the same non-empty link twice
                if link:
                    cursor.execute(
                        f"SELECT 1 FROM {TABLE_NAME} WHERE link = %s LIMIT 1",
                        (link,)
                    )

                    if cursor.fetchone():
                        skipped += 1
                        continue

                cursor.execute(
                    f"""
                    INSERT INTO {TABLE_NAME}
                    (website, headline, article_title, link, date, article)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    """,
                    (
                        row.get("website"),
                        row.get("headline"),
                        row.get("article_title"),
                        link or None,
                        row.get("date"),
                        row.get("article")
                    )
                )

                inserted += 1

        connection.commit()

        print("\nCSV import completed!")
        print(f"Records inserted: {inserted}")
        print(f"Duplicate records skipped: {skipped}")
        print(f"Database: {DB_CONFIG['dbname']}")
        print(f"Table: {TABLE_NAME}")

    except Exception as error:
        if connection:
            connection.rollback()

        print(f"Import failed: {error}")

    finally:
        if connection:
            cursor.close()
            connection.close()


if __name__ == "__main__":
    import_csv_to_database()