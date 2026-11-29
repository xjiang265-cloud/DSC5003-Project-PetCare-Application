
import sqlite3
from pathlib import Path

# Connect to database
DB_PATH = Path(__file__).resolve().parent / "clinic.db"

conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

# Q1: Pet Medical History
print("\n=== Q1: PET MEDICAL HISTORY ===")

cursor.execute("""
SELECT
    p.pet_name,
    a.appointment_datetime,
    m.diagnosis,
    m.treatment
FROM Medical_Record m
JOIN Appointment a
    ON m.appointment_id = a.appointment_id
JOIN Pet p
    ON a.pet_id = p.pet_id
ORDER BY p.pet_name, a.appointment_datetime
LIMIT 10
""")

for row in cursor.fetchall():
    print(row)


# Q2: Veterinarian Appointments
print("\n=== Q2: VETERINARIAN APPOINTMENTS ===")

cursor.execute("""
SELECT
    v.full_name,
    p.pet_name,
    a.appointment_datetime,
    a.status
FROM Appointment a
JOIN Veterinarian v
    ON a.vet_id = v.vet_id
JOIN Pet p
    ON a.pet_id = p.pet_id
WHERE v.vet_id = 1
ORDER BY a.appointment_datetime
""")

for row in cursor.fetchall():
    print(row)


# Q3: Appointment Count by Veterinarian
print("\n=== Q3: APPOINTMENT COUNT BY VET ===")

cursor.execute("""
SELECT
    v.full_name,
    COUNT(a.appointment_id) AS total_appointments
FROM Veterinarian v
LEFT JOIN Appointment a
    ON v.vet_id = a.vet_id
GROUP BY v.vet_id, v.full_name
ORDER BY total_appointments DESC
""")

for row in cursor.fetchall():
    print(row)


# Q4: Monthly Appointment Count
print("\n=== Q4: MONTHLY APPOINTMENT COUNT ===")

cursor.execute("""
SELECT
    strftime('%Y-%m', appointment_datetime) AS month,
    COUNT(*) AS total_appointments
FROM Appointment
GROUP BY strftime('%Y-%m', appointment_datetime)
ORDER BY month
""")

for row in cursor.fetchall():
    print(row)


conn.close()

print("\nAll queries executed successfully!")
