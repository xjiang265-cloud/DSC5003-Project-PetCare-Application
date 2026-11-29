#!/usr/bin/env python
# coding: utf-8
"""
DSC5003 Pet Care Management System
Member 3 - Appointment Management (预约管理)

Run standalone:
    python appointment.py
    open http://127.0.0.1:5002/appointments
"""

import os
import sqlite3
from datetime import datetime
from pathlib import Path

from flask import (
    Blueprint,
    Flask,
    flash,
    redirect,
    render_template_string,
    request,
    url_for,
)

# ---------------------------------------------------------------------------
# 1. Database location & connection
# ---------------------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent

DB_CANDIDATES = (
    BASE_DIR / "database" / "clinic.db",
    BASE_DIR / "clinic.db",
    BASE_DIR.parent / "database" / "clinic.db",
    BASE_DIR / "pet-care-management" / "database" / "clinic.db",
    BASE_DIR / "pet-care-management" / "pet-care-management" / "database" / "clinic.db",
)

VALID_STATUSES = ("Pending", "Confirmed", "Completed", "Cancelled")


def locate_database() -> Path:
    override = os.environ.get("PETCARE_DB")
    if override:
        return Path(override).expanduser()

    for candidate in DB_CANDIDATES:
        if candidate.is_file():
            return candidate

    return DB_CANDIDATES[0]


DB_PATH = locate_database()


def get_connection() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    ensure_appointment_table(connection)
    return connection


def ensure_appointment_table(connection: sqlite3.Connection) -> None:
    connection.execute("""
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
    connection.commit()


def normalize_datetime_input(raw_value: str) -> str | None:
    """Accept 'YYYY-MM-DD HH:MM' or HTML datetime-local 'YYYY-MM-DDTHH:MM'."""
    text = (raw_value or "").strip()
    if not text:
        return None
    normalized = text.replace("T", " ")
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S"):
        try:
            dt = datetime.strptime(normalized, fmt)
            return dt.strftime("%Y-%m-%d %H:%M")
        except ValueError:
            continue
    return None


def validate_date_filter(raw_date: str) -> str:
    text = (raw_date or "").strip()
    if not text:
        return ""
    try:
        datetime.strptime(text, "%Y-%m-%d")
        return text
    except ValueError:
        return ""


# ---------------------------------------------------------------------------
# 2. Blueprint & shared page shell (matches PetCare style)
# ---------------------------------------------------------------------------

appointments_bp = Blueprint("appointments", __name__)

PAGE_START = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{{ page_title }} | PetCare</title>

    <style>
        * {
            box-sizing: border-box;
        }

        body {
            margin: 0;
            min-height: 100vh;
            color: #403936;
            font-family: Arial, sans-serif;
            background: linear-gradient(
                135deg,
                #fff8ef 0%,
                #f4faf4 52%,
                #fff0f2 100%
            );
            overflow-x: hidden;
        }

        .pet-scenery {
            position: fixed;
            inset: 0;
            overflow: hidden;
            pointer-events: none;
            z-index: 0;
        }

        .pet {
            position: absolute;
            font-size: 46px;
            opacity: 0.22;
            animation: floatPet 7s ease-in-out infinite;
        }

        .pet:nth-child(1) { top: 10%; left: 3%; animation-delay: 0s; }
        .pet:nth-child(2) { top: 30%; right: 4%; animation-delay: 1s; }
        .pet:nth-child(3) { top: 62%; left: 2%; animation-delay: 2s; }
        .pet:nth-child(4) { top: 81%; right: 6%; animation-delay: 0.5s; }
        .pet:nth-child(5) { top: 8%; right: 20%; animation-delay: 1.5s; }
        .pet:nth-child(6) { top: 48%; left: 5%; animation-delay: 2.5s; }
        .pet:nth-child(7) { top: 70%; right: 3%; animation-delay: 1.2s; }
        .pet:nth-child(8) { top: 90%; left: 22%; animation-delay: 0.8s; }

        @keyframes floatPet {
            0%, 100% { transform: translateY(0) rotate(-6deg); }
            50% { transform: translateY(-16px) rotate(6deg); }
        }

        .page-shell {
            position: relative;
            z-index: 1;
            width: min(1180px, calc(100% - 32px));
            margin: 30px auto;
            padding: 28px 32px 44px;
            background: rgba(255, 253, 249, 0.95);
            border: 1px solid #eaded3;
            border-radius: 20px;
            box-shadow: 0 12px 35px rgba(104, 82, 62, 0.10);
        }

        .topbar {
            display: flex;
            align-items: center;
            justify-content: space-between;
            padding-bottom: 20px;
            border-bottom: 1px solid #eee3da;
        }

        .brand {
            display: flex;
            align-items: center;
            gap: 12px;
            color: #455d4b;
            font-size: 20px;
            font-weight: bold;
        }

        .brand-icon {
            display: grid;
            place-items: center;
            width: 44px;
            height: 44px;
            border-radius: 14px;
            background: #e5f0e5;
            font-size: 25px;
        }

        .clinic-label {
            color: #958b83;
            font-size: 13px;
            font-weight: normal;
        }

        .user-circle {
            display: grid;
            place-items: center;
            width: 42px;
            height: 42px;
            border-radius: 50%;
            background: #f5e0d5;
            color: #805948;
            font-weight: bold;
        }

        h1 {
            margin: 8px 0;
            color: #4e433d;
            font-family: Georgia, serif;
            font-size: 36px;
        }

        .heading {
            display: flex;
            align-items: end;
            justify-content: space-between;
            gap: 20px;
            margin: 34px 0 24px;
        }

        .eyebrow {
            color: #648a70;
            font-size: 12px;
            font-weight: bold;
            letter-spacing: 1.2px;
        }

        .subtitle {
            margin: 0;
            color: #897f78;
        }

        .button,
        button {
            border: 0;
            border-radius: 8px;
            padding: 10px 15px;
            font-size: 14px;
            cursor: pointer;
            text-decoration: none;
            display: inline-block;
        }

        .primary-button {
            background: #648b72;
            color: white;
            font-weight: bold;
        }

        .primary-button:hover {
            background: #4f735b;
        }

        .danger-button {
            background: #fff8f6;
            border: 1px solid #efd6d1;
            color: #b45e56;
            padding: 7px 11px;
            font-size: 13px;
        }

        .danger-button:hover {
            background: #fce8e5;
        }

        .secondary-button {
            background: #f3eee7;
            color: #624f45;
            padding: 7px 11px;
            font-size: 13px;
        }

        .secondary-button:hover {
            background: #e9e0d4;
        }

        .filter-box {
            display: flex;
            align-items: center;
            gap: 10px;
            flex-wrap: wrap;
            padding: 15px;
            border: 1px solid #eee1d7;
            border-radius: 12px;
            background: #fffaf4;
        }

        input,
        select,
        textarea {
            min-height: 40px;
            padding: 8px 11px;
            border: 1px solid #e3d8cf;
            border-radius: 8px;
            background: white;
            color: #443c38;
            font-size: 14px;
            font-family: inherit;
        }

        .search-button {
            background: #e4efe5;
            color: #4d7457;
            font-weight: bold;
        }

        .show-all {
            margin-left: auto;
            color: #5f8669;
            font-weight: bold;
            text-decoration: none;
        }

        .message {
            margin: 16px 0;
            padding: 12px 15px;
            border-left: 4px solid #d6a85d;
            border-radius: 7px;
            background: #fff3dc;
            color: #745d42;
        }

        .message.error {
            border-left-color: #d98a80;
            background: #fdeeec;
            color: #8d4a43;
        }

        .summary {
            display: flex;
            justify-content: space-between;
            margin: 22px 3px 11px;
        }

        .summary small {
            color: #938980;
        }

        .table-wrapper {
            overflow-x: auto;
            border: 1px solid #eddfd5;
            border-radius: 12px;
            background: rgba(255, 253, 249, 0.96);
        }

        table {
            width: 100%;
            min-width: 920px;
            border-collapse: collapse;
        }

        th,
        td {
            padding: 13px 16px;
            border-bottom: 1px solid #f0e6df;
            text-align: left;
            vertical-align: middle;
        }

        th {
            background: #edf4eb;
            color: #667b69;
            font-size: 12px;
            letter-spacing: 0.6px;
            text-transform: uppercase;
        }

        tr:nth-child(even) {
            background: #fcfaf6;
        }

        tr:hover {
            background: #fff8ee;
        }

        .main-text {
            color: #4b423e;
            font-weight: bold;
        }

        .sub-text {
            margin-top: 3px;
            color: #9b9088;
            font-size: 12px;
        }

        .tag {
            display: inline-block;
            padding: 5px 10px;
            border-radius: 20px;
            font-size: 12px;
            font-weight: bold;
        }

        .status-pending {
            background: #fff3dc;
            color: #8a6a3c;
        }

        .status-confirmed {
            background: #e5eff8;
            color: #3f668a;
        }

        .status-completed {
            background: #edf4eb;
            color: #4d7457;
        }

        .status-cancelled {
            background: #fdeeec;
            color: #8d4a43;
        }

        .actions {
            white-space: nowrap;
        }

        .edit-link {
            display: inline-block;
            margin-right: 6px;
            padding: 7px 11px;
            border: 1px solid #e4d9d0;
            border-radius: 7px;
            color: #55785c;
            font-size: 13px;
            text-decoration: none;
        }

        .inline-form {
            display: inline;
            margin-left: 4px;
        }

        .inline-select {
            min-height: 32px;
            padding: 4px 8px;
            font-size: 12px;
        }

        .form-card {
            max-width: 660px;
            padding: 24px;
            border: 1px solid #eddfd5;
            border-radius: 14px;
            background: #fffaf4;
        }

        .form-row {
            margin-bottom: 17px;
        }

        .form-row label {
            display: block;
            margin-bottom: 6px;
            color: #665850;
            font-weight: bold;
        }

        .form-row .hint {
            display: block;
            margin-top: 5px;
            color: #9b9088;
            font-size: 12px;
        }

        .form-row input,
        .form-row select,
        .form-row textarea {
            width: 100%;
        }

        .form-actions {
            margin-top: 24px;
        }

        .cancel-link {
            margin-left: 12px;
            color: #638568;
            text-decoration: none;
        }

        .back-link {
            display: inline-block;
            margin-bottom: 6px;
            color: #638568;
            font-size: 13px;
            text-decoration: none;
        }

        .muted {
            color: #9b9088;
        }

        .footer {
            display: flex;
            justify-content: space-between;
            margin-top: 17px;
            color: #988d85;
            font-size: 12px;
        }

        @media (max-width: 700px) {
            .page-shell {
                width: calc(100% - 18px);
                padding: 20px 15px 30px;
            }

            .heading {
                align-items: start;
                flex-direction: column;
            }

            .show-all {
                margin-left: 0;
            }

            h1 {
                font-size: 28px;
            }

            .pet {
                font-size: 32px;
            }
        }

        @media (prefers-reduced-motion: reduce) {
            .pet {
                animation: none;
            }
        }
    </style>
</head>

<body>
    <div class="pet-scenery" aria-hidden="true">
        <span class="pet">🐱</span>
        <span class="pet">🐶</span>
        <span class="pet">🐈</span>
        <span class="pet">🐕</span>
        <span class="pet">🐾</span>
        <span class="pet">😺</span>
        <span class="pet">🐩</span>
        <span class="pet">🐈‍⬛</span>
    </div>

    <main class="page-shell">
        <header class="topbar">
            <div class="brand">
                <div class="brand-icon">🐾</div>
                <div>
                    PetCare
                    <span class="clinic-label">/ {{ section_label|default("Appointments") }}</span>
                </div>
            </div>

        </header>

        {% with messages = get_flashed_messages(with_categories=true) %}
            {% for category, message in messages %}
                <div class="message {{ 'error' if category == 'error' }}">{{ message }}</div>
            {% endfor %}
        {% endwith %}
"""

PAGE_END = """
        <footer class="footer">
            <span>PetCare Management System</span>
            <span>Appointment Management Module</span>
        </footer>
    </main>
</body>
</html>
"""

LIST_PAGE = """
        <section class="heading">
            <div>
                <div class="eyebrow">CLINIC SCHEDULE</div>
                <h1>Appointment Management</h1>
                <p class="subtitle">
                    Create, filter, update, and cancel clinic appointments.
                </p>
            </div>

            <a class="button primary-button" href="{{ url_for('appointments.add_appointment') }}">
                + New Appointment
            </a>
        </section>

        <form class="filter-box" method="get" action="{{ url_for('appointments.appointment_list') }}" style="gap: 8px;">
            <input type="text" name="appointment_id" placeholder="ID"
                   value="{{ selected_appointment_id or '' }}" inputmode="numeric"
                   style="width: 90px;" aria-label="Filter by appointment ID">

            <select name="pet_id" style="width: 190px;">
                <option value="">All Pets</option>
                {% for pet in pets %}
                    <option value="{{ pet['pet_id'] }}"
                        {% if selected_pet_id == pet['pet_id'] %}selected{% endif %}>
                        {{ pet['pet_name'] }} ({{ pet['owner_name'] }})
                    </option>
                {% endfor %}
            </select>

            <select name="vet_id" style="width: 260px;">
                <option value="">All Veterinarians</option>
                {% for vet in vets %}
                    <option value="{{ vet['vet_id'] }}"
                        {% if selected_vet_id == vet['vet_id'] %}selected{% endif %}>
                        {{ vet['full_name'] }} · {{ vet['specialty'] }}
                    </option>
                {% endfor %}
            </select>

            <input type="text" name="date" value="{{ selected_date }}"
                   placeholder="YYYY-MM-DD" pattern="\d{4}-\d{2}-\d{2}"
                   title="Format: YYYY-MM-DD" style="width: 130px;"
                   aria-label="Filter by date (YYYY-MM-DD)">

            <select name="status" style="width: 140px;">
                <option value="">All Statuses</option>
                {% for st in valid_statuses %}
                    <option value="{{ st }}"
                        {% if selected_status == st %}selected{% endif %}>
                        {{ st }}
                    </option>
                {% endfor %}
            </select>

            <button class="search-button" type="submit">Filter</button>
            <a class="show-all" href="{{ url_for('appointments.appointment_list') }}"
               style="margin-left: auto; white-space: nowrap;">Show All</a>
        </form>

        <div class="summary">
            <strong>
                Appointments
                <small>{{ appointments|length }} result(s)</small>
            </strong>
            <small>Sorted by appointment time</small>
        </div>

        <div class="table-wrapper">
            <table>
                <thead>
                    <tr>
                        <th>ID</th>
                        <th>Date &amp; Time</th>
                        <th>Pet &amp; Owner</th>
                        <th>Veterinarian</th>
                        <th>Reason</th>
                        <th>Status</th>
                        <th>Actions</th>
                    </tr>
                </thead>
                <tbody>
                    {% for item in appointments %}
                    <tr>
                        <td>{{ item['appointment_id'] }}</td>

                        <td>
                            <div class="main-text">{{ item['appointment_datetime'][:10] }}</div>
                            <div class="sub-text">{{ item['appointment_datetime'][11:] }}</div>
                        </td>

                        <td>
                            <div class="main-text">{{ item['pet_name'] }}</div>
                            <div class="sub-text">{{ item['species'] }} · Owner: {{ item['owner_name'] }}</div>
                        </td>

                        <td>
                            <div class="main-text">{{ item['vet_name'] }}</div>
                            <div class="sub-text">{{ item['vet_specialty'] }}</div>
                        </td>

                        <td>{{ item['reason'] or '—' }}</td>

                        <td>
                            <span class="tag status-{{ item['status']|lower }}">
                                {{ item['status'] }}
                            </span>
                        </td>

                        <td class="actions">
                            <a class="edit-link"
                               href="{{ url_for('appointments.edit_appointment', appointment_id=item['appointment_id']) }}">
                                Edit
                            </a>

                            <form class="inline-form" method="post"
                                  action="{{ url_for('appointments.update_status', appointment_id=item['appointment_id']) }}">
                                <select class="inline-select" name="status" aria-label="Change status">
                                    {% for st in valid_statuses %}
                                        <option value="{{ st }}" {% if item['status'] == st %}selected{% endif %}>
                                            {{ st }}
                                        </option>
                                    {% endfor %}
                                </select>
                                <button class="secondary-button" type="submit">Update</button>
                            </form>

                            {% if item['status'] != 'Cancelled' and item['status'] != 'Completed' %}
                            <form class="inline-form" method="post"
                                  action="{{ url_for('appointments.cancel_appointment', appointment_id=item['appointment_id']) }}"
                                  onsubmit="return confirm('Cancel appointment #{{ item['appointment_id'] }}?');">
                                <button class="danger-button" type="submit">Cancel</button>
                            </form>
                            {% endif %}
                        </td>
                    </tr>
                    {% else %}
                    <tr>
                        <td colspan="7" class="muted">No appointments match the current filter.</td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
"""

FORM_PAGE = """
        <a class="back-link" href="{{ url_for('appointments.appointment_list') }}">
            ← Back to appointments
        </a>

        <section class="heading">
            <div>
                <div class="eyebrow">CLINIC SCHEDULE</div>
                <h1>{{ page_title }}</h1>
                <p class="subtitle">Link a pet and a veterinarian with date, time, and status.</p>
            </div>
        </section>

        <div class="form-card">
            <form method="post">
                <div class="form-row">
                    <label for="pet_id">Pet *</label>
                    <select id="pet_id" name="pet_id" required>
                        <option value="">Choose a pet</option>
                        {% for pet in pets %}
                            <option value="{{ pet['pet_id'] }}"
                                {% if form['pet_id']|string == pet['pet_id']|string %}selected{% endif %}>
                                {{ pet['pet_name'] }} ({{ pet['species'] }} · Owner: {{ pet['owner_name'] }})
                            </option>
                        {% endfor %}
                    </select>
                </div>

                <div class="form-row">
                    <label for="vet_id">Veterinarian *</label>
                    <select id="vet_id" name="vet_id" required>
                        <option value="">Choose a veterinarian</option>
                        {% for vet in vets %}
                            <option value="{{ vet['vet_id'] }}"
                                {% if form['vet_id']|string == vet['vet_id']|string %}selected{% endif %}>
                                {{ vet['full_name'] }} · {{ vet['specialty'] }}
                            </option>
                        {% endfor %}
                    </select>
                </div>

                <div class="form-row">
                    <label for="appointment_datetime">Appointment Date &amp; Time *</label>
                    <input id="appointment_datetime" type="text" name="appointment_datetime"
                           placeholder="2026-11-26 14:30"
                           value="{{ form['appointment_datetime'] }}" required>
                    <span class="hint">Format: YYYY-MM-DD HH:MM (for example, 2026-11-26 14:30).</span>
                </div>

                <div class="form-row">
                    <label for="status">Status *</label>
                    <select id="status" name="status" required>
                        {% for st in valid_statuses %}
                            <option value="{{ st }}"
                                {% if form['status'] == st %}selected{% endif %}>
                                {{ st }}
                            </option>
                        {% endfor %}
                    </select>
                </div>

                <div class="form-row">
                    <label for="reason">Reason</label>
                    <input id="reason" type="text" name="reason"
                           placeholder="e.g. Regular Checkup, Vaccination"
                           value="{{ form['reason'] }}">
                </div>

                <div class="form-actions">
                    <button class="button primary-button" type="submit">{{ submit_label }}</button>
                    <a class="cancel-link" href="{{ url_for('appointments.appointment_list') }}">Cancel</a>
                </div>
            </form>
        </div>
"""


def render_page(title: str, body: str, **context) -> str:
    return render_template_string(
        PAGE_START + body + PAGE_END,
        page_title=title,
        **context,
    )


def fetch_form_choices(connection: sqlite3.Connection):
    pets = connection.execute("""
        SELECT p.pet_id, p.pet_name, p.species, o.full_name AS owner_name
        FROM Pet AS p
        JOIN Owner AS o ON o.owner_id = p.owner_id
        ORDER BY p.pet_name COLLATE NOCASE, p.pet_id
    """).fetchall()

    vets = connection.execute("""
        SELECT vet_id, full_name, specialty
        FROM Veterinarian
        ORDER BY vet_id
    """).fetchall()

    return pets, vets


# ---------------------------------------------------------------------------
# 3. Routes
# ---------------------------------------------------------------------------

@appointments_bp.route("/appointments")
def appointment_list():
    raw_appointment_id = request.args.get("appointment_id", "").strip().lstrip("#")
    raw_pet_id = request.args.get("pet_id", "").strip()
    raw_vet_id = request.args.get("vet_id", "").strip()
    selected_date = validate_date_filter(request.args.get("date", ""))
    selected_status = request.args.get("status", "").strip()

    if selected_status not in VALID_STATUSES:
        selected_status = ""

    selected_appointment_id = None
    if raw_appointment_id:
        if raw_appointment_id.isdigit():
            selected_appointment_id = int(raw_appointment_id)
        else:
            flash("Appointment ID must be a number.", "error")

    selected_pet_id = int(raw_pet_id) if raw_pet_id.isdigit() else None
    selected_vet_id = int(raw_vet_id) if raw_vet_id.isdigit() else None

    sql = """
        SELECT
            a.appointment_id,
            a.pet_id,
            a.vet_id,
            a.appointment_datetime,
            a.reason,
            a.status,
            a.created_at,
            p.pet_name,
            p.species,
            o.full_name AS owner_name,
            v.full_name AS vet_name,
            v.specialty AS vet_specialty
        FROM Appointment AS a
        JOIN Pet AS p ON p.pet_id = a.pet_id
        JOIN Owner AS o ON o.owner_id = p.owner_id
        JOIN Veterinarian AS v ON v.vet_id = a.vet_id
        WHERE 1 = 1
    """
    params = []

    if selected_appointment_id is not None:
        sql += " AND a.appointment_id = ?"
        params.append(selected_appointment_id)

    if selected_pet_id is not None:
        sql += " AND a.pet_id = ?"
        params.append(selected_pet_id)

    if selected_vet_id is not None:
        sql += " AND a.vet_id = ?"
        params.append(selected_vet_id)

    if selected_date:
        sql += " AND substr(a.appointment_datetime, 1, 10) = ?"
        params.append(selected_date)

    if selected_status:
        sql += " AND a.status = ?"
        params.append(selected_status)

    sql += " ORDER BY a.appointment_datetime DESC, a.appointment_id DESC"

    connection = get_connection()
    try:
        appointments = connection.execute(sql, params).fetchall()
        pets, vets = fetch_form_choices(connection)
    finally:
        connection.close()

    return render_page(
        "Appointment Management",
        LIST_PAGE,
        appointments=appointments,
        pets=pets,
        vets=vets,
        selected_appointment_id=selected_appointment_id,
        selected_pet_id=selected_pet_id,
        selected_vet_id=selected_vet_id,
        selected_date=selected_date,
        selected_status=selected_status,
        valid_statuses=VALID_STATUSES,
    )


@appointments_bp.route("/appointments/add", methods=["GET", "POST"])
def add_appointment():
    connection = get_connection()
    try:
        pets, vets = fetch_form_choices(connection)
        valid_pet_ids = {row["pet_id"] for row in pets}
        valid_vet_ids = {row["vet_id"] for row in vets}

        form_data = {
            "pet_id": request.args.get("pet_id", "").strip(),
            "vet_id": request.args.get("vet_id", "").strip(),
            "appointment_datetime": "",
            "status": "Pending",
            "reason": "",
        }

        if request.method == "POST":
            form_data = {
                "pet_id": request.form.get("pet_id", "").strip(),
                "vet_id": request.form.get("vet_id", "").strip(),
                "appointment_datetime": request.form.get("appointment_datetime", "").strip(),
                "status": request.form.get("status", "Pending").strip(),
                "reason": request.form.get("reason", "").strip(),
            }

            formatted_dt = normalize_datetime_input(form_data["appointment_datetime"])

            if not form_data["pet_id"].isdigit() or int(form_data["pet_id"]) not in valid_pet_ids:
                flash("Please select a valid pet.", "error")
            elif not form_data["vet_id"].isdigit() or int(form_data["vet_id"]) not in valid_vet_ids:
                flash("Please select a valid veterinarian.", "error")
            elif formatted_dt is None:
                flash("Please enter a valid date and time (YYYY-MM-DD HH:MM).", "error")
            elif form_data["status"] not in VALID_STATUSES:
                flash("Invalid appointment status.", "error")
            else:
                try:
                    with connection:
                        connection.execute("""
                            INSERT INTO Appointment
                                (pet_id, vet_id, appointment_datetime, reason, status)
                            VALUES (?, ?, ?, ?, ?)
                        """, (
                            int(form_data["pet_id"]),
                            int(form_data["vet_id"]),
                            formatted_dt,
                            form_data["reason"] or None,
                            form_data["status"],
                        ))
                    flash("Appointment created successfully.")
                    return redirect(url_for("appointments.appointment_list"))
                except sqlite3.IntegrityError:
                    connection.rollback()
                    flash("Failed to save appointment due to database constraint.", "error")

        return render_page(
            "New Appointment",
            FORM_PAGE,
            pets=pets,
            vets=vets,
            form=form_data,
            valid_statuses=VALID_STATUSES,
            submit_label="Save Appointment",
        )
    finally:
        connection.close()


@appointments_bp.route("/appointments/<int:appointment_id>/edit", methods=["GET", "POST"])
def edit_appointment(appointment_id: int):
    connection = get_connection()
    try:
        existing = connection.execute("""
            SELECT * FROM Appointment WHERE appointment_id = ?
        """, (appointment_id,)).fetchone()

        if existing is None:
            flash("Appointment not found.", "error")
            return redirect(url_for("appointments.appointment_list"))

        pets, vets = fetch_form_choices(connection)
        valid_pet_ids = {row["pet_id"] for row in pets}
        valid_vet_ids = {row["vet_id"] for row in vets}

        form_data = {
            "pet_id": str(existing["pet_id"]),
            "vet_id": str(existing["vet_id"]),
            "appointment_datetime": existing["appointment_datetime"],
            "status": existing["status"],
            "reason": existing["reason"] or "",
        }

        if request.method == "POST":
            form_data = {
                "pet_id": request.form.get("pet_id", "").strip(),
                "vet_id": request.form.get("vet_id", "").strip(),
                "appointment_datetime": request.form.get("appointment_datetime", "").strip(),
                "status": request.form.get("status", "Pending").strip(),
                "reason": request.form.get("reason", "").strip(),
            }

            formatted_dt = normalize_datetime_input(form_data["appointment_datetime"])

            if not form_data["pet_id"].isdigit() or int(form_data["pet_id"]) not in valid_pet_ids:
                flash("Please select a valid pet.", "error")
            elif not form_data["vet_id"].isdigit() or int(form_data["vet_id"]) not in valid_vet_ids:
                flash("Please select a valid veterinarian.", "error")
            elif formatted_dt is None:
                flash("Please enter a valid date and time (YYYY-MM-DD HH:MM).", "error")
            elif form_data["status"] not in VALID_STATUSES:
                flash("Invalid appointment status.", "error")
            elif connection.execute("SELECT 1 FROM Medical_Record WHERE appointment_id = ?", (appointment_id,)).fetchone() and (int(form_data["pet_id"]) != existing["pet_id"] or int(form_data["vet_id"]) != existing["vet_id"] or form_data["status"] != "Completed"):
                flash("This appointment has a medical record; its pet, veterinarian and completed status cannot be changed. Delete the record first if correction is needed.", "error")
            else:
                try:
                    with connection:
                        connection.execute("""
                            UPDATE Appointment
                            SET pet_id = ?,
                                vet_id = ?,
                                appointment_datetime = ?,
                                reason = ?,
                                status = ?
                            WHERE appointment_id = ?
                        """, (
                            int(form_data["pet_id"]),
                            int(form_data["vet_id"]),
                            formatted_dt,
                            form_data["reason"] or None,
                            form_data["status"],
                            appointment_id,
                        ))
                    flash("Appointment updated successfully.")
                    return redirect(url_for("appointments.appointment_list"))
                except sqlite3.IntegrityError:
                    connection.rollback()
                    flash("Failed to update appointment due to database constraint.", "error")

        return render_page(
            f"Edit Appointment #{appointment_id}",
            FORM_PAGE,
            pets=pets,
            vets=vets,
            form=form_data,
            valid_statuses=VALID_STATUSES,
            submit_label="Save Changes",
        )
    finally:
        connection.close()


@appointments_bp.route("/appointments/<int:appointment_id>/status", methods=["POST"])
def update_status(appointment_id: int):
    new_status = request.form.get("status", "").strip()
    if new_status not in VALID_STATUSES:
        flash("Invalid status selected.", "error")
        return redirect(url_for("appointments.appointment_list"))

    connection = get_connection()
    try:
        row = connection.execute("""
            SELECT appointment_id FROM Appointment WHERE appointment_id = ?
        """, (appointment_id,)).fetchone()

        if row is None:
            flash("Appointment not found.", "error")
        elif new_status != "Completed" and connection.execute("SELECT 1 FROM Medical_Record WHERE appointment_id = ?", (appointment_id,)).fetchone():
            flash("This appointment has a medical record and must remain completed.", "error")
        else:
            with connection:
                connection.execute("""
                    UPDATE Appointment SET status = ? WHERE appointment_id = ?
                """, (new_status, appointment_id))
            flash(f"Appointment #{appointment_id} status updated to {new_status}.")
    finally:
        connection.close()

    return redirect(url_for("appointments.appointment_list"))


@appointments_bp.route("/appointments/<int:appointment_id>/cancel", methods=["POST"])
def cancel_appointment(appointment_id: int):
    connection = get_connection()
    try:
        row = connection.execute("""
            SELECT appointment_id, status FROM Appointment WHERE appointment_id = ?
        """, (appointment_id,)).fetchone()

        if row is None:
            flash("Appointment not found.", "error")
        elif row["status"] == "Completed" or connection.execute("SELECT 1 FROM Medical_Record WHERE appointment_id = ?", (appointment_id,)).fetchone():
            flash("Appointments with completed visits or medical records cannot be cancelled.", "error")
        else:
            with connection:
                connection.execute("""
                    UPDATE Appointment SET status = 'Cancelled' WHERE appointment_id = ?
                """, (appointment_id,))
            flash(f"Appointment #{appointment_id} has been cancelled.")
    finally:
        connection.close()

    return redirect(url_for("appointments.appointment_list"))


# ---------------------------------------------------------------------------
# 4. Standalone run entry
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    app = Flask(__name__)
    app.secret_key = "petcare-appointments-secret-key"
    app.register_blueprint(appointments_bp)

    print("Appointment Management module — Member 3")
    print("Database:", DB_PATH, "| exists:", DB_PATH.is_file())
    app.run(host="127.0.0.1", port=5002, debug=False, use_reloader=False)