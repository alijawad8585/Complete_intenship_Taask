<<<<<<< HEAD
import pandas as pd
import os

# 1. Define the directory and the specific files to combine
base_directory = r"I:\Amazon\Playwright"
files_to_combine = [
    "tech_articles_50k.csv",
    "tech_articles_100k.csv",
    "tech_articles_101k.csv"
]

# 2. Define the output file path
output_file = os.path.join(base_directory, "all_scrap_data.csv")

# 3. Read and collect the data
dataframes = []

print("🚀 Starting to combine files...\n")

for file_name in files_to_combine:
    file_path = os.path.join(base_directory, file_name)
    
    if os.path.exists(file_path):
        print(f"📖 Reading: {file_name}...")
        try:
            # Read with utf-8, fallback to latin-1 if there are weird characters
            df = pd.read_csv(file_path, encoding='utf-8')
        except UnicodeDecodeError:
            df = pd.read_csv(file_path, encoding='latin-1')
            
        dataframes.append(df)
        print(f"   ✅ Loaded {len(df)} rows and {len(df.columns)} columns.")
    else:
        print(f"   ⚠️ WARNING: File not found at {file_path}")

# 4. Combine, arrange, and clean the data
if dataframes:
    print("\n🔧 Combining and arranging data...")
    
    # Concatenate all dataframes
    combined_df = pd.concat(dataframes, ignore_index=True)
    
    # Remove any exact duplicate rows (common in web scraping)
    initial_row_count = len(combined_df)
    combined_df = combined_df.drop_duplicates().reset_index(drop=True)
    duplicates_removed = initial_row_count - len(combined_df)
    
    # Optional: Sort by a date column if one exists (uncomment and adjust column name if needed)
    # date_cols = [col for col in combined_df.columns if 'date' in col.lower() or 'time' in col.lower()]
    # if date_cols:
    #     combined_df = combined_df.sort_values(by=date_cols[0], ascending=False).reset_index(drop=True)
    
    # 5. Save to the new CSV file
    combined_df.to_csv(output_file, index=False, encoding='utf-8')
    
    print("\n" + "="*50)
    print("✅ SUCCESS! Data combined and arranged successfully.")
    print(f"📁 Saved to: {output_file}")
    print(f"📊 Total unique rows: {len(combined_df)}")
    if duplicates_removed > 0:
        print(f"🧹 Cleaned up {duplicates_removed} duplicate rows.")
    print(f"📋 Total columns: {len(combined_df.columns)}")
    print("="*50)
else:
=======
import pandas as pd
import os

# 1. Define the directory and the specific files to combine
base_directory = r"I:\Amazon\Playwright"
files_to_combine = [
    "tech_articles_50k.csv",
    "tech_articles_100k.csv",
    "tech_articles_101k.csv"
]

# 2. Define the output file path
output_file = os.path.join(base_directory, "all_scrap_data.csv")

# 3. Read and collect the data
dataframes = []

print("🚀 Starting to combine files...\n")

for file_name in files_to_combine:
    file_path = os.path.join(base_directory, file_name)
    
    if os.path.exists(file_path):
        print(f"📖 Reading: {file_name}...")
        try:
            # Read with utf-8, fallback to latin-1 if there are weird characters
            df = pd.read_csv(file_path, encoding='utf-8')
        except UnicodeDecodeError:
            df = pd.read_csv(file_path, encoding='latin-1')
            
        dataframes.append(df)
        print(f"   ✅ Loaded {len(df)} rows and {len(df.columns)} columns.")
    else:
        print(f"   ⚠️ WARNING: File not found at {file_path}")

# 4. Combine, arrange, and clean the data
if dataframes:
    print("\n🔧 Combining and arranging data...")
    
    # Concatenate all dataframes
    combined_df = pd.concat(dataframes, ignore_index=True)
    
    # Remove any exact duplicate rows (common in web scraping)
    initial_row_count = len(combined_df)
    combined_df = combined_df.drop_duplicates().reset_index(drop=True)
    duplicates_removed = initial_row_count - len(combined_df)
    
    # Optional: Sort by a date column if one exists (uncomment and adjust column name if needed)
    # date_cols = [col for col in combined_df.columns if 'date' in col.lower() or 'time' in col.lower()]
    # if date_cols:
    #     combined_df = combined_df.sort_values(by=date_cols[0], ascending=False).reset_index(drop=True)
    
    # 5. Save to the new CSV file
    combined_df.to_csv(output_file, index=False, encoding='utf-8')
    
    print("\n" + "="*50)
    print("✅ SUCCESS! Data combined and arranged successfully.")
    print(f"📁 Saved to: {output_file}")
    print(f"📊 Total unique rows: {len(combined_df)}")
    if duplicates_removed > 0:
        print(f"🧹 Cleaned up {duplicates_removed} duplicate rows.")
    print(f"📋 Total columns: {len(combined_df.columns)}")
    print("="*50)
else:
>>>>>>> origin/main
    print("❌ ERROR: No files were found to combine. Please check your file names and paths.")