import psycopg2

# Apna password yahan update karein agar 'Admin' nahi hai
conn = psycopg2.connect(
    host="localhost",
    port=5432,
    user="postgres",
    password="Admin", 
    dbname="tech_news_db"
)

cur = conn.cursor()
cur.execute("SELECT COUNT(*) FROM articles;")
count = cur.fetchone()[0]

print(f"✅ Total successfully scraped articles: {count}")

conn.close()