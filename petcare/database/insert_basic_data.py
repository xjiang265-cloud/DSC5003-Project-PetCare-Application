#!/usr/bin/env python
# coding: utf-8

# In[2]:


import sqlite3
import random
from pathlib import Path 
from datetime import date, datetime, timedelta


# In[3]:


conn = sqlite3.connect(
    Path(__file__).resolve().parent / "clinic.db"
)

tables = conn.execute("""
SELECT name
FROM sqlite_master
WHERE type = 'table'
  AND name NOT LIKE 'sqlite_%'
ORDER BY name
""").fetchall()

print(tables)

conn.close()


# In[14]:


def main():
    db_path = Path(__file__).resolve().parent / "clinic.db"
    rng = random.Random(2026)
    conn = sqlite3.connect(db_path)

    try:
        cur = conn.cursor()
        cur.execute("PRAGMA foreign_keys = ON")

        counts = [
            cur.execute("SELECT COUNT(*) FROM Owner").fetchone()[0],
            cur.execute("SELECT COUNT(*) FROM Pet").fetchone()[0],
            cur.execute("SELECT COUNT(*) FROM Veterinarian").fetchone()[0]
        ]

        if any(counts):
            print("existing basic data, no repetition")
            print("Owner number：", counts[0])
            print("Pet number：", counts[1])
            print("Veterinarian number：", counts[2])
            return


        first_names = [
            "Emily", "David", "Sarah", "Michael", "Olivia",
            "Daniel", "Grace", "James", "Sophia", "William",
            "Chloe", "Ethan", "Emma", "Lucas", "Mia"
        ]

        last_names = [
            "Chen", "Wong", "Lee", "Tan", "Lim",
            "Ng", "Ho", "Koh", "Teo", "Goh"
        ]

        name_pool = [
            f"{first} {last}"
            for first in first_names
            for last in last_names
        ]

        selected_names = rng.sample(name_pool, 18)

        streets = [
            "Example Road",
            "Sample Avenue",
            "Demo Street",
            "Test Lane"
        ]

        pet_names = [
            "Coco", "Milo", "Lucky", "Mochi",
            "Luna", "Oreo", "Max", "Nala",
            "Bella", "Simba", "Rocky", "Daisy",
            "Teddy", "Mimi", "Bruno", "Pepper",
            "Ruby", "Snowy", "Jack", "Kitty",
            "Bobby", "Willow", "Zeus", "Poppy"
        ]

        rng.shuffle(pet_names)

        pet_types = [
            ("Dog", "Poodle", 3.0, 7.0),
            ("Dog", "Golden Retriever", 23.0, 34.0),
            ("Dog", "Corgi", 9.0, 14.0),
            ("Dog", "Beagle", 8.0, 14.0),
            ("Cat", "British Shorthair", 3.5, 7.0),
            ("Cat", "Ragdoll", 4.0, 8.0),
            ("Cat", "Siamese", 2.5, 5.0),
            ("Rabbit", "Holland Lop", 1.2, 2.0)
        ]

        specialties = [
            "Surgery",
            "Dermatology",
            "General Practice",
            "Dentistry",
            "Cardiology",
            "General Practice"
        ]

        owner_ids = []
        created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        with conn:

            # 12 owners 

            for index, full_name in enumerate(selected_names[:12], start=1):
                phone = str(rng.randint(80000000, 99999999))
                email = f"owner{index}@example.com"
                address = (
                    f"{rng.randint(1, 100)} {rng.choice(streets)}"
                )

                cur.execute("""
                    INSERT INTO Owner (
                        full_name, phone, email, address, created_at
                    )
                    VALUES (?, ?, ?, ?, ?)
                """, (
                    full_name, phone, email, address, created_at
                ))

                owner_ids.append(cur.lastrowid)

            # 24 pets 

            pet_index = 0

            for owner_id in owner_ids:
                # each owner has two pets 
                for _ in range(2):
                    species, breed, min_weight, max_weight = (
                        rng.choice(pet_types)
                    )

                    pet_name = pet_names[pet_index]
                    sex = rng.choice(["Male", "Female"])

                    birth_date = (
                        date.today()
                        - timedelta(days=rng.randint(365, 5 * 365))
                    )

                    weight_kg = round(
                        rng.uniform(min_weight, max_weight), 2
                    )

                    notes = rng.choice([
                        None,
                        None,
                        "Friendly",
                        "Nervous during examination"
                    ])

                    cur.execute("""
                        INSERT INTO Pet (
                            owner_id,
                            pet_name,
                            species,
                            breed,
                            sex,
                            date_of_birth,
                            weight_kg,
                            notes
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        owner_id,
                        pet_name,
                        species,
                        breed,
                        sex,
                        birth_date.isoformat(),
                        weight_kg,
                        notes
                    ))

                    pet_index += 1

            # 6 veterinarians

            for index, full_name in enumerate(selected_names[12:], start=1):
                phone = str(rng.randint(80000000, 99999999))
                email = f"vet{index}@example.com"
                specialty = specialties[index - 1]
 

                cur.execute("""
                    INSERT INTO Veterinarian (
                        full_name,
                        phone,
                        email,
                        specialty
                    )
                    VALUES (?, ?, ?, ?)
                """, (
                    f"Dr. {full_name}",
                    phone,
                    email,
                    specialty
                ))

        print("data has been saved")
        print("Owner：12")
        print("Pet：24")
        print("Veterinarian：6")
        print("position", db_path)

    finally:
        conn.close()


# In[15]:


if __name__ == "__main__":
    main() 


# In[ ]:




