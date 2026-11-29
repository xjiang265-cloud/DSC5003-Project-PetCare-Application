
# Pet Care Management System — Database

## 1. Overview

This database is developed for the DSC5003 Pet Care Management System project.

Technology: Python 3 + SQLite

The database contains five tables:

- Owner
- Pet
- Veterinarian
- Appointment
- Medical_Record

## 2. Database Contents

| Table | Sample Records |
|---|---:|
| Owner | 12 |
| Pet | 24 |
| Veterinarian | 6 |
| Appointment | 50 |
| Medical_Record | 30 |

Total: 122 sample records.

All sample data is fictional.

## 3. File Structure

- clinic.db — SQLite database containing sample data
- create_basic_tables.py — Create Owner, Pet and Veterinarian tables
- create_clinic_tables.py — Create Appointment and Medical_Record tables
- insert_basic_data.py — Insert basic sample data
- insert_clinic_data.py — Insert appointment and medical record data
- clinic_queries.py — Run sample SQL queries
- check_database.py — Inspect database tables and foreign keys
- test_database.py — Test database constraints

## 4. Database Relationships

- Owner → Pet: One-to-Many
- Pet → Appointment: One-to-Many
- Veterinarian → Appointment: One-to-Many
- Appointment → Medical_Record: One-to-Zero-or-One

## 5. Running the Project

Open a terminal in the project root directory.

To inspect the database:

```bash
python3 database/check_database.py
```

To run example SQL queries:

```bash
python3 database/clinic_queries.py
```

To run database tests:

```bash
python3 database/test_database.py
```

The database already contains sample data. There is no need to run the data insertion scripts again.

## 6. Connecting to SQLite

Example Python connection:

```python
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).resolve().parent / "clinic.db"

conn = sqlite3.connect(DB_PATH)
conn.execute("PRAGMA foreign_keys = ON")

# Execute SQL queries here

conn.close()
```

Adjust DB_PATH if the Python file is located outside the database folder.

## 7. Important Notes

- Do not delete clinic.db.
- Back up clinic.db before making major changes.
- Do not rerun insertion scripts on a database containing application data.
- Use parameterized SQL queries to avoid SQL injection.
- Enable foreign key enforcement for every SQLite connection.
- Keep table and column names consistent across modules.
