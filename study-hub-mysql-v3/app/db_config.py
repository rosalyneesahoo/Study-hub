import os

import mysql.connector
from mysql.connector import Error

# Settings come from environment variables when set, so no password has to live
# in source control. The defaults match a typical local MySQL install; for a
# quick local run you can still just replace the password string below.
DB_SETTINGS = {
    "host": os.environ.get("STUDYHUB_DB_HOST", "localhost"),
    "port": int(os.environ.get("STUDYHUB_DB_PORT", "3306")),
    "user": os.environ.get("STUDYHUB_DB_USER", "root"),
    "password": os.environ.get("STUDYHUB_DB_PASSWORD", "root"),
    "database": os.environ.get("STUDYHUB_DB_NAME", "study_hub_db"),
}


def get_db_connection():
    try:
        return mysql.connector.connect(**DB_SETTINGS)
    except Error as err:
        print(f"Database connection error: {err}")
        raise
