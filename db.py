import os
import mysql.connector
from dotenv import load_dotenv

load_dotenv()


def get_db_connection():
    """Create and return a MySQL database connection from environment variables."""
    port_raw = os.getenv("DB_PORT")
    port = int(port_raw) if port_raw else 3306

    return mysql.connector.connect(
        host=os.getenv("DB_HOST", "localhost"),
        user=os.getenv("DB_USER", "root"),
        password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "event_management"),
        port=port,
    )
