
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "clinic.db"

conn = sqlite3.connect(DB_PATH)
conn.execute("PRAGMA foreign_keys = ON")

cursor = conn.cursor()

# Show all tables
cursor.execute("""
SELECT name
FROM sqlite_master
WHERE type = 'table'
AND name NOT LIKE 'sqlite_%'
ORDER BY name
""")

tables = cursor.fetchall()

print("=== DATABASE TABLES ===")

for table in tables:
    table_name = table[0]
    print("\nTable:", table_name)

    # Show columns
    cursor.execute(f'PRAGMA table_info("{table_name}")')

    for column in cursor.fetchall():
        print(column)

    # Show foreign keys
    cursor.execute(f'PRAGMA foreign_key_list("{table_name}")')

    print("Foreign Keys:", cursor.fetchall())

conn.close()
