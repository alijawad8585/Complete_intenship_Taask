import os
import psycopg2
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
import pandas as pd
from sqlalchemy import create_engine

# --- CONFIGURATION (Yahan apni details dalein) ---
DB_USER = 'postgres'             # Apna PostgreSQL username dalein
DB_PASSWORD = os.environ["DB_PASSWORD"]    # Apna PostgreSQL password dalein
DB_HOST = 'localhost'            # Agar database local hai toh 'localhost' rahega
DB_PORT = '5432'                 # Default PostgreSQL port
NEW_DB_NAME = 'amazon_scraper_db1'# Naye database ka naam
NEW_TABLE_NAME = 'scraped_data'  # Naye table ka naam
CSV_FILE_PATH = r'I:\Amazon\Playwright\all_scrap_data.csv' # Aapki CSV file ka path
# -----------------------------------------------

def create_database():
    """Ye function naya database create karega agar wo exist nahi karta"""
    print(f"Connecting to PostgreSQL to create database '{NEW_DB_NAME}'...")
    try:
        conn = psycopg2.connect(
            dbname='postgres', user=DB_USER, password=DB_PASSWORD, host=DB_HOST, port=DB_PORT
        )
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        cur = conn.cursor()
        
        cur.execute(f"SELECT 1 FROM pg_database WHERE datname = '{NEW_DB_NAME}';")
        if not cur.fetchone():
            cur.execute(f'CREATE DATABASE {NEW_DB_NAME};')
            print(f"✅ Database '{NEW_DB_NAME}' successfully create ho gaya.")
        else:
            print(f"ℹ️ Database '{NEW_DB_NAME}' pehle se exist karta hai.")
            
        cur.close()
        conn.close()
    except Exception as e:
        print(f"❌ Database create karne me error aaya: {e}")

def push_csv_to_postgres():
    """Ye function CSV read karke data table me push karega"""
    print(f"\nConnecting to database '{NEW_DB_NAME}' to push data...")
    
    db_url = f"postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{NEW_DB_NAME}"
    engine = create_engine(db_url)
    
    try:
        df = pd.read_csv(CSV_FILE_PATH, encoding='utf-8') 
        print(f"✅ CSV read ho gayi. Total rows: {len(df)}")
        
        df.to_sql(NEW_TABLE_NAME, engine, if_exists='replace', index=False)
        
        print(f"✅ Sara data successfully table '{NEW_TABLE_NAME}' me push ho gaya!")
        
    except Exception as e:
        print(f"❌ Data push karne me error aaya: {e}")

if __name__ == "__main__":
    create_database()
    push_csv_to_postgres()