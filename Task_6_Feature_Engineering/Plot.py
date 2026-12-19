import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

# File path
file_path = r"I:\Amazon\Playwright\all_scrap_data.csv"

# Read CSV
df = pd.read_csv(file_path)

# Calculate missing values
missing_data = pd.DataFrame({
    'explored': df.columns,
    'missing': df.isnull().sum().values,
    'missing_pct': (df.isnull().sum().values / len(df) * 100).round(1)
})

# Columns to ignore (author and publish time related)
columns_to_ignore = [
    'published_time_raw', 'author_raw', 'author', 'published_time',
    'published_at_utc', 'published_date_utc', 'author_clean',
    'publish date', 'publish_date', 'published', 'scraped_at_utc',
    'scraped_at', 'scrape_time'
]

# Filter out ignored columns
filtered_data = missing_data[~missing_data['explored'].isin(columns_to_ignore)]

# Sort by missing percentage
filtered_data = filtered_data.sort_values('missing_pct', ascending=True)

# Create horizontal bar chart
plt.figure(figsize=(14, 8))
bars = plt.barh(filtered_data['explored'], filtered_data['missing_pct'], color='steelblue')

# Add percentage labels
for bar, pct in zip(bars, filtered_data['missing_pct']):
    plt.text(bar.get_width() + 0.5, bar.get_y() + bar.get_height()/2, 
             f'{pct}%', va='center', fontsize=9)

plt.xlabel('Missing (%)', fontsize=12)
plt.ylabel('Column Name', fontsize=12)
plt.title('Missing Values by Column (Excluding Author & Publish Time)', fontsize=14)
plt.tight_layout()

# Save the plot
plt.savefig(r'I:\Amazon\Playwright\missing_values_graph.png', dpi=300, bbox_inches='tight')
print("Graph saved to: I:\\Amazon\\Playwright\\missing_values_graph.png")

# Also save the data to CSV
filtered_data.to_csv(r'I:\Amazon\Playwright\missing_values_filtered.csv', index=False)
print("Data saved to: I:\\Amazon\\Playwright\\missing_values_filtered.csv")

# Display summary
print(f"\nTotal columns: {len(df.columns)}")
print(f"Columns after filtering: {len(filtered_data)}")
print(f"Columns ignored: {len(columns_to_ignore)}")
print("\nMissing values summary:")
print(filtered_data.to_string(index=False))

plt.show()