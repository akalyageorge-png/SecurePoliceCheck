import pandas as pd
import numpy as np
import mysql.connector

# Step 1: Read and preprocess data
df = pd.read_csv("police.csv")

# Drop columns with all missing values
df.dropna(axis=1, how='all', inplace=True)

# Fill missing values
df['driver_age'] = df['driver_age'].fillna(df['driver_age'].median())
df['driver_age_raw'] = df['driver_age_raw'].fillna(df['driver_age_raw'].median())

df['driver_gender'] = df['driver_gender'].fillna('Unknown')
df['driver_race'] = df['driver_race'].fillna('Unknown')
df['violation_raw'] = df['violation_raw'].fillna('Unknown')
df['violation'] = df['violation'].fillna('Unknown')
df['search_type'] = df['search_type'].fillna('None')
df['stop_outcome'] = df['stop_outcome'].fillna('Unknown')
df['stop_duration'] = df['stop_duration'].fillna('Unknown')

# Boolean columns - fill NaN with False
df['search_conducted'] = df['search_conducted'].fillna(False)
df['is_arrested'] = df['is_arrested'].fillna(False)
df['drugs_related_stop'] = df['drugs_related_stop'].fillna(False)

# Save preprocessed data to a CSV (optional)
df.to_csv("fin.csv", index=False)

# Step 2: Connect to MySQL Workbench server and insert data

# Replace these placeholders with your actual MySQL Workbench connection info
config = {
    'user': 'root',        # e.g. 'root' or your MySQL user
    'password': 'Egc123',    # your MySQL password
    'host': 'localhost',                   # usually 'localhost'
    'port': 3306,                         # default MySQL port
    'database': 'securecheck',             # database you want to use
    'raise_on_warnings': True
}

try:
    # Connect to MySQL
    cnx = mysql.connector.connect(**config)
    cursor = cnx.cursor()

    # Create database if not exists (optional)
    # cursor.execute("CREATE DATABASE IF NOT EXISTS securecheck1;")
    cursor.execute("USE securecheck;")

    # Create table if not exists
    create_table_query = """
    CREATE TABLE IF NOT EXISTS traffic (
        stop_date DATE,
        stop_time TIME,
        driver_gender VARCHAR(10),
        driver_age_raw INT,
        driver_age INT,
        driver_race VARCHAR(50),
        violation_raw VARCHAR(50),
        violation VARCHAR(50),
        search_conducted BOOLEAN,
        search_type VARCHAR(255),
        stop_outcome VARCHAR(50),
        is_arrested BOOLEAN,
        stop_duration VARCHAR(20),
        drugs_related_stop BOOLEAN
    );
    """
    cursor.execute(create_table_query)

    # Insert data row by row
    insert_query = """
    INSERT INTO traffic
    (stop_date, stop_time, driver_gender, driver_age_raw, driver_age, driver_race, violation_raw, violation,
     search_conducted, search_type, stop_outcome, is_arrested, stop_duration, drugs_related_stop)
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s);
    """

    for _, row in df.iterrows():
        data_tuple = (
            row['stop_date'] if pd.notnull(row['stop_date']) else None,
            row['stop_time'] if pd.notnull(row['stop_time']) else None,
            row['driver_gender'] if pd.notnull(row['driver_gender']) else None,
            int(row['driver_age_raw']) if pd.notnull(row['driver_age_raw']) else None,
            int(row['driver_age']) if pd.notnull(row['driver_age']) else None,
            row['driver_race'] if pd.notnull(row['driver_race']) else None,
            row['violation_raw'] if pd.notnull(row['violation_raw']) else None,
            row['violation'] if pd.notnull(row['violation']) else None,
            bool(row['search_conducted']) if pd.notnull(row['search_conducted']) else False,
            row['search_type'] if pd.notnull(row['search_type']) else None,
            row['stop_outcome'] if pd.notnull(row['stop_outcome']) else None,
            bool(row['is_arrested']) if pd.notnull(row['is_arrested']) else False,
            row['stop_duration'] if pd.notnull(row['stop_duration']) else None,
            bool(row['drugs_related_stop']) if pd.notnull(row['drugs_related_stop']) else False,
        )
        cursor.execute(insert_query, data_tuple)

    cnx.commit()
    print("Data inserted successfully!")

except mysql.connector.Error as err:
    print(f"Error: {err}")

finally:
    cursor.close()
    cnx.close()
