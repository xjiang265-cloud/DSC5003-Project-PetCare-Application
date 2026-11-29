
import sqlite3
from pathlib import Path

# 1. Set database file location
DB_PATH = Path(__file__).resolve().parent / "clinic.db"

# 2. Connect to SQLite database
conn = sqlite3.connect(DB_PATH)
conn.execute("PRAGMA foreign_keys = ON")

cursor = conn.cursor()

# 3. Create Appointment table
cursor.execute("""
CREATE TABLE IF NOT EXISTS Appointment (
    appointment_id INTEGER PRIMARY KEY AUTOINCREMENT,
    pet_id INTEGER NOT NULL,
    vet_id INTEGER NOT NULL,
    appointment_datetime TEXT NOT NULL,
    reason TEXT,
    status TEXT NOT NULL DEFAULT 'Pending'
        CHECK (status IN (
            'Pending', 'Confirmed', 'Completed', 'Cancelled'
        )),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (pet_id) REFERENCES Pet(pet_id)
        ON DELETE RESTRICT,
    FOREIGN KEY (vet_id) REFERENCES Veterinarian(vet_id)
        ON DELETE RESTRICT
)
""")

# 4. Create Medical_Record table
cursor.execute("""
CREATE TABLE IF NOT EXISTS Medical_Record (
    record_id INTEGER PRIMARY KEY AUTOINCREMENT,
    appointment_id INTEGER NOT NULL UNIQUE,
    diagnosis TEXT NOT NULL,
    treatment TEXT NOT NULL,
    notes TEXT,
    follow_up_date TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    FOREIGN KEY (appointment_id)
        REFERENCES Appointment(appointment_id)
        ON DELETE RESTRICT
)
""")

# 5. Save changes
conn.commit()

print("Appointment table created successfully!")
print("Medical_Record table created successfully!")

# 6. Check the tables
cursor.execute("""
SELECT name FROM sqlite_master
WHERE type = 'table'
AND name IN ('Appointment', 'Medical_Record')
ORDER BY name
""")

print("Tables found:", cursor.fetchall())

# 7. Close connection
conn.close()
