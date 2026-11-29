
import sqlite3
import tempfile
import shutil
from pathlib import Path

# Locate the existing database
DB_PATH = Path(__file__).resolve().parent / "clinic.db"

if not DB_PATH.exists():
    raise SystemExit("Database file not found!")

# Create a temporary database copy for testing
with tempfile.TemporaryDirectory() as temp_dir:
    test_db = Path(temp_dir) / "clinic_test.db"

    # Copy the database safely
    with sqlite3.connect(DB_PATH) as source:
        with sqlite3.connect(test_db) as target:
            source.backup(target)

    conn = sqlite3.connect(test_db)
    conn.execute("PRAGMA foreign_keys = ON")
    cursor = conn.cursor()

    # TEST 1: Foreign Key Integrity
    print("\nTEST 1: Foreign Key Integrity")

    cursor.execute("PRAGMA foreign_key_check")
    errors = cursor.fetchall()

    if not errors:
        print("PASS: No foreign key errors")
    else:
        print("FAIL:", errors)

    # TEST 2: Invalid Pet ID
    print("\nTEST 2: Invalid Pet ID")

    try:
        cursor.execute("""
            INSERT INTO Appointment
            (pet_id, vet_id, appointment_datetime, status)
            VALUES (999999, 1, '2026-12-01 10:00', 'Pending')
        """)
        print("FAIL: Invalid pet ID was accepted")
    except sqlite3.IntegrityError:
        print("PASS: Invalid pet ID was rejected")

    conn.rollback()

    # TEST 3: Invalid Appointment Status
    print("\nTEST 3: Invalid Appointment Status")

    try:
        cursor.execute("""
            INSERT INTO Appointment
            (pet_id, vet_id, appointment_datetime, status)
            VALUES (1, 1, '2026-12-01 11:00', 'Unknown')
        """)
        print("FAIL: Invalid status was accepted")
    except sqlite3.IntegrityError:
        print("PASS: Invalid status was rejected")

    conn.rollback()

    # TEST 4: Duplicate Medical Record
    print("\nTEST 4: Duplicate Medical Record")

    cursor.execute("""
        SELECT appointment_id
        FROM Medical_Record
        LIMIT 1
    """)
    result = cursor.fetchone()

    if result:
        try:
            cursor.execute("""
                INSERT INTO Medical_Record
                (appointment_id, diagnosis, treatment)
                VALUES (?, 'Test Diagnosis', 'Test Treatment')
            """, (result[0],))
            print("FAIL: Duplicate medical record accepted")
        except sqlite3.IntegrityError:
            print("PASS: Duplicate medical record rejected")
    else:
        print("SKIP: No existing medical records")

    conn.rollback()
    conn.close()

print("\nDatabase testing completed!")
