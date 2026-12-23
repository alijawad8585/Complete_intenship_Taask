# News Topic Discovery Tasks

The workspace is organized locally into ten ordered task folders. Source files and existing data/output files were moved into their task folders. No files were pushed to GitHub.

## Task folders

1. `Task_1_Scraping` - scraper implementations and raw scraped data
2. `Task_2_Preprocessing` - preprocessing scripts and outputs
3. `Task_3_Cleaning` - cleaning scripts
4. `Task_4_Combining` - merge scripts and combined data
5. `Task_5_EDA` - exploratory analysis scripts, reports, plots, and data
6. `Task_6_Feature_Engineering` - feature scripts and generated data
7. `Task_7_Validation` - validation scripts, reports, and data
8. `Task_8_Categorization_and_Dates` - category and publication-date work
9. `Task_9_Database` - PostgreSQL import and query scripts
10. `Task_10_Clustering` - topic discovery notebook and clustering materials

The existing scripts were moved without changing their processing logic. Some still contain their previous path assumptions and may need path updates before running from the new folders. `.git`, `.venv`, and the workspace Git ignore files remain at the root.
