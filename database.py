import os
import MySQLdb
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Connect to MySQL database
def get_db_connection():
    connection = MySQLdb.connect(
        host=os.getenv("DB_HOST"),
        user=os.getenv("DB_USER"),
        passwd=os.getenv("DB_PASSWORD"),
        db=os.getenv("DB_NAME")
    )

    return connection