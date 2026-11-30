# PetCare — Pet Care Management System

A small clinic management system built with **Python, Flask and SQLite** for the
DSC5003 group project. It covers owners and their pets, veterinarians,
appointments and the medical records written after a visit. All modules share one
SQLite database and one web interface.

The whole system starts with a single command:

```bash
python petcare_app.py
```

Then open <http://127.0.0.1:5000/>.

---

## 1. Modules

| # | Module | Code | Routes | Standalone entry |
|---|---|---|---|---|
| 1 | Owner & Pet Management | `owners_pets.py` | `/owners`, `/pets` | port 5001 |
| 2 | Veterinarian Management | `petcare_app.py` | `/veterinarians` | part of the main app |
| 3 | Appointment Management | `appointment.py` | `/appointments` | port 5002 |
| 4 | Medical Records | `medical_records.py` | `/`, `/pet/<id>`, `/record/<id>`, `/add` | port 5001 |
| — | Integration | `petcare_app.py` | all of the above | port 5000 |

Module 2 lives in `petcare_app.py` rather than in `veterinarian_original.py`.
The original file was exported from a Jupyter notebook: it calls `get_ipython()`
on the first lines, uses `Flask` before importing it and points at an absolute
`D:\Desktop\5003\...` path, so it cannot be imported or run as a normal script.
It is kept only as a reference, and the veterinarian pages were rebuilt on the
shared page shell.

## 2. Architecture

The application follows a lightweight three-layer structure:

- **Presentation layer** — HTML and CSS rendered from `render_template_string()`
  templates; every module uses the same page layout, colours and components.
- **Application layer** — Flask routes and blueprints handling routing, form
  submission, validation, CRUD operations and database access.
- **Data layer** — a single SQLite file, `database/clinic.db`, accessed with
  parameterized SQL queries.

`petcare_app.py` creates the Flask application, registers the blueprints of the
owner/pet and appointment modules, defines the veterinarian routes, and injects
one shared navigation bar into every HTML response.

## 3. Requirements

- **Python 3.10 or newer** (the code uses `str | None` type hints; tested on 3.12)
- **Flask 3.x** — the only third-party dependency
- `sqlite3`, `pathlib`, `datetime` — all from the Python standard library
- A modern browser

Dependencies are listed in `requirements.txt`:

```
Flask>=3.0,<4
```

## 4. Quick start (whole system)

### Windows

```powershell
cd petcare
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python petcare_app.py
```

### macOS / Linux

```bash
cd petcare
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python petcare_app.py
```

Open <http://127.0.0.1:5000/>. The terminal prints the database path and
`Running on http://127.0.0.1:5000`; press `Control-C` to stop the server.

Once the virtual environment exists, later sessions only need:

```bash
.venv\Scripts\activate      # Windows
source .venv/bin/activate   # macOS / Linux
python petcare_app.py
```

## 5. Running a single module (optional)

Each module can also be started on its own for development:

```bash
python medical_records.py   # http://127.0.0.1:5001/  (medical records only)
python owners_pets.py       # http://127.0.0.1:5001/  (owners and pets only)
python appointment.py       # http://127.0.0.1:5002/appointments
```

`medical_records.py` and `owners_pets.py` both use port 5001, so run at most one
of them at a time. The main entry point on port 5000 has no such conflict.

## 6. Project structure

```
petcare/
├── petcare_app.py            Entry point: one Flask app, all modules, port 5000
├── medical_records.py        Module 4: pet directory, medical history, records
├── owners_pets.py            Module 1: owners and pets (Flask blueprint)
├── appointment.py            Module 3: appointments (Flask blueprint)
├── veterinarian_original.py  Module 2, original notebook export — reference only
├── requirements.txt          Python dependencies (Flask)
├── README.md                 This file
└── database/
    ├── clinic.db             SQLite database with the sample data
    ├── create_basic_tables.py    Creates Owner, Pet and Veterinarian
    ├── insert_basic_data.py      Inserts the sample owners, pets and vets
    ├── create_clinic_tables.py   Creates Appointment and Medical_Record
    ├── insert_clinic_data.py     Inserts sample appointments and records
    ├── clinic_queries.py         Example SELECT queries for the report
    ├── check_database.py         Prints tables, columns and foreign keys
    ├── test_database.py          Tests the constraints on a copy of the database
    └── README.md                 Database-specific notes
```

## 7. Database

The database is a single file, `database/clinic.db`. It contains five tables:

| Table | Rows | Key columns |
|---|---:|---|
| `Owner` | 12 | `owner_id`, `full_name`, `phone`, `email`, `address` |
| `Pet` | 24 | `pet_id`, `owner_id`, `pet_name`, `species`, `breed`, `sex`, `date_of_birth`, `weight_kg` |
| `Veterinarian` | 6 | `vet_id`, `full_name`, `specialty`, `phone`, `email` |
| `Appointment` | 50 | `appointment_id`, `pet_id`, `vet_id`, `appointment_datetime`, `reason`, `status` |
| `Medical_Record` | 30 | `record_id`, `appointment_id`, `diagnosis`, `treatment`, `notes`, `follow_up_date` |

Relationships:

```
Owner 1 ── n Pet 1 ── n Appointment n ── 1 Veterinarian
                          │
                          1 ── 0..1 Medical_Record
```

All foreign keys use `ON DELETE RESTRICT`, so a pet, veterinarian or appointment
that is still referenced by another row cannot be deleted. Every connection
enables enforcement with `PRAGMA foreign_keys = ON`.

### Using another database file

Set the `PETCARE_DB` environment variable before starting the app:

```powershell
$env:PETCARE_DB = "C:\path\to\clinic.db"
python petcare_app.py
```

```bash
export PETCARE_DB=/path/to/clinic.db
python petcare_app.py
```

Otherwise the app looks for `database/clinic.db` next to the Python files.

### Rebuilding the sample data

Back up `clinic.db` first, then run the scripts in this order from `database/`:

```bash
python create_basic_tables.py
python insert_basic_data.py
python create_clinic_tables.py
python insert_clinic_data.py
```

## 8. URL map

| URL | Page |
|---|---|
| `/` | Pet directory with a name search; entry point of the medical records |
| `/pet/<id>` | Pet profile: details, upcoming appointments and previous records |
| `/record/<id>` | One medical record |
| `/add?pet_id=<id>` | Form for a new medical record |
| `/owners`, `/owners/add`, `/owners/<id>/edit` | Owner management |
| `/pets`, `/pets/add`, `/pets/<id>/edit` | Pet management |
| `/veterinarians`, `/veterinarians/add`, `/veterinarians/edit/<id>` | Veterinarian management |
| `/appointments`, `/appointments/add`, `/appointments/<id>/edit` | Appointment management |

Deleting uses `POST` only: `/owners/<id>/delete`, `/pets/<id>/delete`,
`/veterinarians/delete/<id>`, `/record/<id>/delete`, and the appointment cancel
and status endpoints.

## 9. Business rules worth knowing

- **Appointments** have four statuses: `Pending`, `Confirmed`, `Completed` and
  `Cancelled`. The status is stored in the database.
- **Medical records**: one appointment can hold at most one record, enforced by a
  `UNIQUE` constraint on `Medical_Record.appointment_id`.
- A record can only be added to an appointment that is **not cancelled** and has
  **no record yet**. The profile page lists those appointments separately, each
  with an *Add Medical Record* button.
- Saving a record marks its appointment `Completed`. Deleting a record of a
  future visit returns the appointment to `Confirmed`, while a past visit stays
  `Completed`.
- The status shown in the tables is **derived**, not stored: a visit that has a
  record is `Completed`, an upcoming visit without a record is `Pending`, a past
  visit without a record is `Absent`, and a cancelled visit is `Cancelled`.
- Diagnosis and treatment are chosen from the values already present in the
  database, so new records stay inside the clinic's existing vocabulary.

## 10. Troubleshooting

**`ModuleNotFoundError: No module named 'flask'`**
The virtual environment is not active, or dependencies are missing:
`python -m pip install -r requirements.txt`.

**`Address already in use`**
Another module (or an earlier run) is using the port. Stop it, or start the
module on a different port. Ports used: 5000 main app, 5001 standalone
`medical_records.py` / `owners_pets.py`, 5002 `appointment.py`.

**`Database not found: .../clinic.db`**
`database/clinic.db` is missing. Restore it from the repository, or point
`PETCARE_DB` at a valid copy. `owners_pets.py` raises this error explicitly.

**`python` opens the Microsoft Store on Windows**
The Store alias is shadowing the real interpreter. Install Python from
python.org, disable the `python.exe` / `python3.exe` app execution aliases, or
call the interpreter directly (for example `py -3 petcare_app.py`).

**A message about an invalid escape sequence in `appointment.py`**
Python may print `SyntaxWarning: invalid escape sequence '\d'`. It comes from a
date `pattern` string and does not affect behaviour; escaping it as `\\d` removes
the warning.

## 11. Notes

- The Flask development server is used for the project demo. It is not intended
  for production and serves a single user at a time.
- Changes made through the interface are written straight to `clinic.db`.
  Back up the file before a demonstration or before rebuilding the data.
- The pages share one stylesheet, so every module looks the same; the navigation
  bar is injected by `petcare_app.py`, which is why standalone modules do not
  show it.
