
import sqlite3
import random
from pathlib import Path
from datetime import datetime, timedelta

# 1. Connect to the existing database
DB_PATH = Path(__file__).resolve().parent / "clinic.db"

if not DB_PATH.exists():
    raise SystemExit("Error: clinic.db does not exist!")

conn = sqlite3.connect(DB_PATH)
conn.execute("PRAGMA foreign_keys = ON")
cursor = conn.cursor()

try:
    # 2. Read existing Pet and Veterinarian IDs
    cursor.execute("SELECT pet_id FROM Pet")
    pet_ids = [row[0] for row in cursor.fetchall()]

    cursor.execute("SELECT vet_id FROM Veterinarian")
    vet_ids = [row[0] for row in cursor.fetchall()]

    if not pet_ids or not vet_ids:
        raise SystemExit(
            "Error: Pet or Veterinarian table is empty."
        )

    # 3. Prevent duplicate sample data
    cursor.execute("SELECT COUNT(*) FROM Appointment")
    appointment_count = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM Medical_Record")
    record_count = cursor.fetchone()[0]

    if appointment_count > 0 or record_count > 0:
        raise SystemExit(
            "Appointment or Medical_Record already has data. "
            "No new data inserted."
        )

    random.seed(42)

    reasons = [
        "Regular Checkup",
        "Vaccination",
        "Skin Problem",
        "Dental Checkup",
        "Ear Infection",
        "Digestive Problem",
        "Injury",
        "Follow-up Visit"
    ]

    diagnoses_and_treatments = [
        ("Healthy", "Regular Health Check"),
        ("Skin Allergy", "Allergy Medication"),
        ("Ear Infection", "Ear Drops"),
        ("Dental Disease", "Dental Cleaning"),
        ("Digestive Problem", "Diet Adjustment"),
        ("Minor Injury", "Wound Cleaning"),
        ("Fever", "Medication and Rest"),
        ("Vaccination Required", "Vaccination")
    ]

    # 4. Prepare 50 appointment statuses
    statuses = (
        ["Completed"] * 30 +
        ["Confirmed"] * 10 +
        ["Pending"] * 6 +
        ["Cancelled"] * 4
    )

    random.shuffle(statuses)
    completed_appointments = []

    current_time = datetime.now().replace(
        hour=9, minute=0, second=0, microsecond=0
    )

    # 5. Insert all data as one transaction
    with conn:

        for status in statuses:

            pet_id = random.choice(pet_ids)
            vet_id = random.choice(vet_ids)
            reason = random.choice(reasons)

            if status == "Completed":
                appointment_date = current_time - timedelta(
                    days=random.randint(1, 240)
                )
            else:
                appointment_date = current_time + timedelta(
                    days=random.randint(1, 90)
                )

            appointment_date = appointment_date.replace(
                hour=random.choice([9, 10, 11, 14, 15, 16])
            )

            cursor.execute("""
                INSERT INTO Appointment (
                    pet_id,
                    vet_id,
                    appointment_datetime,
                    reason,
                    status
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                pet_id,
                vet_id,
                appointment_date.strftime("%Y-%m-%d %H:%M"),
                reason,
                status
            ))

            appointment_id = cursor.lastrowid

            if status == "Completed":
                completed_appointments.append(
                    (appointment_id, appointment_date)
                )

        # 6. Insert 30 medical records
        for appointment_id, appointment_date in completed_appointments:

            diagnosis, treatment = random.choice(
                diagnoses_and_treatments
            )

            follow_up_date = appointment_date + timedelta(
                days=random.choice([7, 14, 30])
            )

            cursor.execute("""
                INSERT INTO Medical_Record (
                    appointment_id,
                    diagnosis,
                    treatment,
                    notes,
                    follow_up_date
                )
                VALUES (?, ?, ?, ?, ?)
            """, (
                appointment_id,
                diagnosis,
                treatment,
                "Sample medical record",
                follow_up_date.strftime("%Y-%m-%d")
            ))

    # 7. Verify inserted data
    cursor.execute("SELECT COUNT(*) FROM Appointment")
    total_appointments = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM Medical_Record")
    total_records = cursor.fetchone()[0]

    print("Data inserted successfully!")
    print("Appointments:", total_appointments)
    print("Medical Records:", total_records)

    cursor.execute("PRAGMA foreign_key_check")
    problems = cursor.fetchall()

    if not problems:
        print("Foreign key check: PASSED")
    else:
        print("Foreign key problems:", problems)

finally:
    conn.close()
