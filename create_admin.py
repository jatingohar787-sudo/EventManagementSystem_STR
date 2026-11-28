from getpass import getpass
from werkzeug.security import generate_password_hash
from db import get_db_connection

username = input("Enter admin username: ").strip()
email = input("Enter admin email: ").strip().lower()
password = getpass("Enter admin password: ")

if not username or len(username) > 50:
    print("Invalid username.")
    raise SystemExit

if not email or len(email) > 100:
    print("Invalid email.")
    raise SystemExit

if len(password) < 8:
    print("Password must contain at least 8 characters.")
    raise SystemExit

connection = None
cursor = None

try:
    connection = get_db_connection()
    cursor = connection.cursor()

    hashed_password = generate_password_hash(password)

    cursor.execute("""
        INSERT INTO admins (username, email, password)
        VALUES (%s, %s, %s)
    """, (username, email, hashed_password))

    connection.commit()
    print("Admin account created successfully!")

except Exception as error:
    if connection:
        connection.rollback()

    print("Admin creation failed:", error)

finally:
    if cursor:
        cursor.close()

    if connection and connection.is_connected():
        connection.close()