# Data Engineer Technical Assessment

## Overview
Greetings, my name is Vincar and this is a project done for the completion of the test. In this repository there are 4 folders, each corresponding to a task.

## Tools Used
- The tools used on this project are PostgreSQL, Python libraries like pandas for data handling, faker for mock data generation and rapidfuzz for fuzzy matching

## Setup Instructions
For folder `1-sql-assessment`, the first step is executing the create.sql query to create the tables required. Then the python file `generate_mock_data.py` can be run to create mock datas or just use the data already generated in the mock_data subfolder. Then the other sql files can be run to see the results.

The next folder `2-etl-assignment`, the scripts should be run in order of `validate_excel_files.py`, then `cleanup_excel_data.py`, finally `join_and_format_data.py`.

The final assignment dashboard for `3-data-visual-assignment` a screenshot of the dashboard can be seen in the subfolder and the dashboard itself can be accessed through the link https://public.tableau.com/views/TestDataKoperasi/Dashboard1?:language=en-US&:sid=&:redirect=auth&:display_count=n&:origin=viz_share_link 

The optional assignment is not 100% finished so no setup instructions available but the readme in the subfolder can show the progress of the project.

## AI Utilization

1. SQL mock data generation:

'based on the sql table definitions, create a python script using faker to generate mock data for 10 rows each table. keep in mind the logic for each table, example: branch_details table last_renovation_date can be empty or must be later than operation_start_date'

'use psycopg2 to connect to postgres and populate the tables in database 'tantest' using the csv generated.'

2. SQL query optimization:

'Optimize and correct this query

SELECT 
    b.branch_name,
    SUM(CASE WHEN i.transaction_type = 'IN') AS total_incoming,
    SUM(CASE WHEN i.transaction_type = 'OUT') AS total_outgoing,
    SUM(CASE WHEN i.transaction_type = 'IN' - (WHEN i.transaction_type = 'OUT') - (WHEN i.transaction_type = 'EXP')) AS current_stock_level,
    SUM(CASE WHEN i.transaction_type = 'EXP') AS expired_items,
    total_outgoing/current_stock_level AS turnover_rate
FROM 
    branch_details b
JOIN 
    inventory_movements i ON b.branch_code = i.branch_code
WHERE 
    i.transaction_date >= CURRENT_DATE - INTERVAL '3 months'
GROUP BY 
    b.branch_code, b.branch_name
ORDER BY 
    turnover_rate DESC;'

3. ETL scripting:

'create a python script to validate the excel files. check the fields, validate data formats, verify numeric values are in acceptable range, verify referential integrity between the 2 excel files'

'clean up the data by creating a cleanup script where:
1. create a Lookup Table (or a Dictionary) that maps multiple "Dirty/Specific Names" to one "Official Record."
2. identify, extract, and input the missing values with 'UNKNOWN'
3. correct the capitalization for alamat4 so that no more orphans, the orphaned records need to have 'kabupaten' in front of the alamat4 because the master city data logs cities that way. unless the alamat4 already has the word 'xxxx, kota' to which it needs to alter so that it becomes 'kota xxxx'

'try using rapidfuzz to match the orphans remaining. after the duplicate citycode mapping process, lets add fuzzy mapping to the remaining orphans. temporarily remove kota/kabupaten, special characters, and spaces from the master data to match the orphaned alamat4 remaining'

'create another script to join the 2 cleaned excel files and create a new excel file. the columns will be:
1. internal_site_id (format: AAA-BB-CCC where AAA = citycode, BB = regional code, CCC = running counter order by funcloc, groupby city code)
2. sitename
3. address1 (alamat1)
4. address2 (alamat2)
5. address3 (alamat3)
6. city (alamat4)
7. province
8. region
9. funcloc

if there is any orphaned/invalid data, log the rows and dont include in final excel'

## Video Link
https://drive.google.com/file/d/1VJA0j6J7xEoTK30mzhJUlHU8JRLFxFR4/view?usp=sharing