# Libraries
from datetime import datetime
import requests
import pandas as pd
from bs4 import BeautifulSoup
import numpy as np
import sqlite3

# Code for ETL operations on Country-GDP data

def log_progress(message):
    ''' This function logs the mentioned message of a given 
    stage of the code execution to a log file. Function 
    returns nothing'''
    time_stamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    with open('code_log.txt', 'a') as log_file:
        log_file.write(f"{time_stamp} : {message}\n")

def extract(url, table_attribs):
    ''' This function aims to extract the required
    information from the website and save it to a data frame. The
    function returns the data frame for further processing. '''
    html_page = requests.get(url).text
    soup = BeautifulSoup(html_page, 'html.parser')

    table = soup.find('table', attrs=table_attribs)
    df = pd.read_html(str(table))[0]
    df = df[['Rank', 'Bank name', 'Market cap (US$ billion)']]
    df.columns = ['Rank', 'Bank Name', 'MC_USD_Billion']

    df['MC_USD_Billion'] = (
        df['MC_USD_Billion'].astype(str).str.rstrip('\n').astype(float)
    )
    return df

def transform(df, csv_path):
    ''' This function accesses the CSV file for exchange rate
    information, and adds three columns to the data frame, each
    containing the transformed version of Market Cap column to
    respective currencies'''
    exchange_df = pd.read_csv(csv_path)
    exchange_rate = dict(zip(exchange_df.iloc[:, 0], exchange_df.iloc[:, 1]))

    df['MC_GBP_Billion'] = [np.round(x * exchange_rate['GBP'], 2) for x in df['MC_USD_Billion']]
    df['MC_EUR_Billion'] = [np.round(x * exchange_rate['EUR'], 2) for x in df['MC_USD_Billion']]
    df['MC_INR_Billion'] = [np.round(x * exchange_rate['INR'], 2) for x in df['MC_USD_Billion']]

    return df

def load_to_csv(df, output_path):
    ''' This function saves the final data frame as a CSV file in
    the provided path. Function returns nothing.'''
    df.to_csv(output_path, index=False)

def load_to_db(df, sql_connection, table_name):
    ''' This function saves the final data frame to a database
    table with the provided name. Function returns nothing.'''
    df.to_sql(table_name, sql_connection, if_exists='replace', index=False)

def run_query(query_statement, sql_connection):
    ''' This function runs the query on the database table and
    prints the output on the terminal. Function returns nothing. '''
    print("\n" + query_statement)       # blank line before query
    cursor = sql_connection.cursor()
    cursor.execute(query_statement)
    rows = cursor.fetchall()
    for row in rows:
        print(row)
    print()        

''' Here, you define the required entities and call the relevant
functions in the correct order to complete the project. Note that this
portion is not inside any function.'''

url = "https://web.archive.org/web/20230908091635/https://en.wikipedia.org/wiki/List_of_largest_banks"
table_attribs = {'class': 'wikitable'}
csv_path = 'exchange_rate.csv'
output_path = './Largest_banks_data.csv'
db_name = 'Banks.db'
table_name = 'Largest_banks'

log_progress("Preliminaries complete. Initiating ETL process")

df = extract(url, table_attribs)
log_progress("Data extraction complete. Initiating Transformation process")

df = transform(df, csv_path)
log_progress("Data transformation complete. Initiating Loading process")

print(df)
print(df['MC_EUR_Billion'][4])

load_to_csv(df, output_path)
log_progress("Data saved to CSV file")

sql_connection = sqlite3.connect(db_name)
log_progress("SQL Connection initiated")

load_to_db(df, sql_connection, table_name)
log_progress("Data loaded to Database as a table, Executing queries")

# queries
query_1 = "SELECT * FROM Largest_banks"
run_query(query_1, sql_connection)

query_2 = "SELECT AVG(MC_GBP_Billion) FROM Largest_banks"
run_query(query_2, sql_connection)

query_3 = 'SELECT "Bank Name" FROM Largest_banks LIMIT 5'
run_query(query_3, sql_connection)

log_progress("Process Complete")

sql_connection.close()
log_progress("Server Connection closed")