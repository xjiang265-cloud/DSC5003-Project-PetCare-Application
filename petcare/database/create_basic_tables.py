#!/usr/bin/env python
# coding: utf-8

# In[1]:


import sqlite3
from pathlib import Path

# In[3]:


DB_PATH = Path(__file__).resolve().parent / "clinic.db"

conn = sqlite3.connect(DB_PATH)
cur = conn.cursor()
cur.execute("PRAGMA foreign_keys = ON;")





# In[6]:


# Owner
cur.execute("""
CREATE TABLE IF NOT EXISTS Owner (
    owner_id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    phone TEXT NOT NULL,
    email TEXT,
    address TEXT,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
)
""")


# In[7]:


# Pet
cur.execute("""
CREATE TABLE IF NOT EXISTS Pet (
    pet_id INTEGER PRIMARY KEY AUTOINCREMENT,
    owner_id INTEGER NOT NULL,
    pet_name TEXT NOT NULL,
    species TEXT NOT NULL,
    breed TEXT,
    sex TEXT,
    date_of_birth TEXT,
    weight_kg REAL,
    notes TEXT,
    FOREIGN KEY (owner_id) REFERENCES Owner(owner_id) ON DELETE CASCADE
)
""") 


# In[8]:


# Veterinarian
cur.execute("""
CREATE TABLE IF NOT EXISTS Veterinarian (
    vet_id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    specialty TEXT NOT NULL,
    phone TEXT NOT NULL,
    email TEXT
)
""") 


# In[9]:

conn.commit()

print("Owner table created successfully!")
print("Pet table created successfully!")
print("Veterinarian table created successfully!")

conn.close()