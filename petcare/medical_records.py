#!/usr/bin/env python
# coding: utf-8
"""
DSC5003 Pet Care Management System
Member 4 - Medical Records (诊疗记录管理)

Functions covered:
    1. Medical_Record table            -> already created by database/create_clinic_tables.py
    2. Add / view medical records      -> /add, /record/<id>
    3. Diagnosis, treatment, visit date, notes
       (visit date is taken from Appointment.appointment_datetime via JOIN)
    4. Link to Appointment             -> Medical_Record.appointment_id  (1 appointment : 0..1 record)
       Any appointment of the pet that is not cancelled and has no record
       can receive one.
    5. Status on the list is derived from the visit date:
       future -> Pending, past + completed -> Completed,
       past + not completed -> Absent, cancelled -> Cancelled.
    6. Query medical history by pet    -> /pet/<id>, and the pet filter on the list page

Run:
    python medical_records.py
    open http://127.0.0.1:5001/

The database path is found automatically, so the file works both when it sits
next to the `database` folder and when it sits next to `pet-care-management/`.
Set the environment variable PETCARE_DB to point at another clinic.db.

Style (colours / layout) is copied from Member 2's veterinarian.py on purpose,
so that the two pages look like one website.
"""

import os
import sqlite3
from datetime import datetime
from pathlib import Path

from flask import (
    Flask,
    flash,
    redirect,
    render_template_string,
    request,
    url_for,
)

# ---------------------------------------------------------------------------
# 1. Where is clinic.db ?
# ---------------------------------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent

DB_CANDIDATES = (
    BASE_DIR / "database" / "clinic.db",
    BASE_DIR / "pet-care-management" / "pet-care-management" / "database" / "clinic.db",
    BASE_DIR / "pet-care-management" / "database" / "clinic.db",
)


def locate_database() -> Path:
    """Environment variable first, then the usual places inside the project."""
    override = os.environ.get("PETCARE_DB")
    if override:
        return Path(override).expanduser()

    for candidate in DB_CANDIDATES:
        if candidate.is_file():
            return candidate

    return DB_CANDIDATES[0]


DB_PATH = locate_database()

app = Flask(__name__)
app.secret_key = "petcare-medical-records-secret-key"


def get_connection() -> sqlite3.Connection:
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    # SQLite ignores foreign keys unless they are switched on for every connection.
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def diagnosis_options(connection: sqlite3.Connection) -> dict:
    """diagnosis -> [treatments], taken from the records already stored.

    The clinic uses a fixed set of diagnosis / treatment pairs, so the add
    form offers those values instead of free text.
    """
    rows = connection.execute("""
        SELECT DISTINCT diagnosis, treatment
        FROM Medical_Record
        ORDER BY diagnosis, treatment
    """).fetchall()

    pairs = {}
    for row in rows:
        pairs.setdefault(row["diagnosis"], []).append(row["treatment"])

    return pairs


# ---------------------------------------------------------------------------
# 2. SQL
# ---------------------------------------------------------------------------

# One medical record joined with the appointment, the pet, the owner and the vet.
# appointment_datetime is used as the "visit date" of the record.
RECORD_SELECT = """
    SELECT
        m.record_id,
        m.appointment_id,
        m.diagnosis,
        m.treatment,
        m.notes,
        m.follow_up_date,
        m.created_at,
        a.appointment_datetime     AS visit_datetime,
        a.reason                   AS visit_reason,
        a.status                   AS appointment_status,
        p.pet_id,
        p.pet_name,
        p.species,
        p.breed,
        p.sex,
        p.date_of_birth,
        p.weight_kg,
        p.notes                    AS pet_notes,
        o.owner_id,
        o.full_name                AS owner_name,
        o.phone                    AS owner_phone,
        o.email                    AS owner_email,
        o.address                  AS owner_address,
        v.vet_id,
        v.full_name                AS vet_name,
        v.specialty                AS vet_specialty,
        v.phone                    AS vet_phone
    FROM Medical_Record AS m
    JOIN Appointment   AS a ON a.appointment_id = m.appointment_id
    JOIN Pet           AS p ON p.pet_id = a.pet_id
    JOIN Owner         AS o ON o.owner_id = p.owner_id
    JOIN Veterinarian  AS v ON v.vet_id = a.vet_id
"""

# Appointments of one pet that may receive a new record:
# not cancelled, and without a record yet.
OPEN_APPOINTMENTS_SQL = """
    SELECT
        a.appointment_id,
        a.appointment_datetime,
        a.reason,
        a.status,
        v.full_name  AS vet_name,
        v.specialty  AS vet_specialty
    FROM Appointment AS a
    JOIN Veterinarian AS v ON v.vet_id = a.vet_id
    LEFT JOIN Medical_Record AS m ON m.appointment_id = a.appointment_id
    WHERE a.pet_id = ?
      AND a.status <> 'Cancelled'
      AND m.record_id IS NULL
    ORDER BY a.appointment_datetime DESC
"""

# Every pet plus how many records it has, for the home page.
# {where} is filled in with the search condition (or left empty).
PET_LIST_SQL = """
    SELECT
        p.pet_id,
        p.pet_name,
        p.species,
        p.breed,
        p.sex,
        p.date_of_birth,
        p.weight_kg,
        o.full_name AS owner_name,
        o.phone     AS owner_phone,
        COUNT(m.record_id)          AS record_count,
        MAX(a.appointment_datetime) AS latest_visit
    FROM Pet AS p
    JOIN Owner AS o ON o.owner_id = p.owner_id
    LEFT JOIN Appointment AS a ON a.pet_id = p.pet_id
    LEFT JOIN Medical_Record AS m ON m.appointment_id = a.appointment_id
    {where}
    GROUP BY p.pet_id
    ORDER BY p.pet_name COLLATE NOCASE
"""

# One pet with its owner, for the pet profile page and the add form.
ONE_PET_SQL = """
    SELECT p.pet_id, p.pet_name, p.species, p.breed, p.sex,
           p.date_of_birth, p.weight_kg, p.notes,
           o.full_name AS owner_name, o.phone AS owner_phone,
           o.email AS owner_email, o.address AS owner_address
    FROM Pet AS p
    JOIN Owner AS o ON o.owner_id = p.owner_id
    WHERE p.pet_id = ?
"""


# ---------------------------------------------------------------------------
# 3. Page shell (same look as the Veterinarian page)
# ---------------------------------------------------------------------------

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

        .pet:nth-child(1) {
            top: 10%;
            left: 3%;
            animation-delay: 0s;
        }

        .pet:nth-child(2) {
            top: 30%;
            right: 4%;
            animation-delay: 1s;
        }

        .pet:nth-child(3) {
            top: 62%;
            left: 2%;
            animation-delay: 2s;
        }

        .pet:nth-child(4) {
            top: 81%;
            right: 6%;
            animation-delay: 0.5s;
        }

        .pet:nth-child(5) {
            top: 8%;
            right: 20%;
            animation-delay: 1.5s;
        }

        .pet:nth-child(6) {
            top: 48%;
            left: 5%;
            animation-delay: 2.5s;
        }

        .pet:nth-child(7) {
            top: 70%;
            right: 3%;
            animation-delay: 1.2s;
        }

        .pet:nth-child(8) {
            top: 90%;
            left: 22%;
            animation-delay: 0.8s;
        }

        @keyframes floatPet {
            0%, 100% {
                transform: translateY(0) rotate(-6deg);
            }

            50% {
                transform: translateY(-16px) rotate(6deg);
            }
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

        h2 {
            color: #624f45;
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
        }

        .primary-button {
            background: #648b72;
            color: white;
            font-weight: bold;
            text-decoration: none;
            display: inline-block;
        }

        .primary-button:hover {
            background: #4f735b;
        }

        .add-link {
            padding: 8px 12px;
            font-size: 13px;
        }

        .main-nav {
            display: flex;
            gap: 8px;
            flex-wrap: wrap;
            margin: 18px 0 0;
        }

        .main-nav a {
            padding: 9px 14px;
            border: 1px solid #e4d9d0;
            border-radius: 8px;
            color: #55785c;
            font-size: 14px;
            text-decoration: none;
        }

        .main-nav a:hover {
            background: #f6f2ea;
        }

        .main-nav a.active {
            background: #648b72;
            border-color: #648b72;
            color: #ffffff;
            font-weight: bold;
        }

        .danger-button {
            background: #fff8f6;
            border: 1px solid #efd6d1;
            color: #b45e56;
        }

        .danger-button:hover {
            background: #fce8e5;
        }

        .actions {
            white-space: nowrap;
        }

        .inline-form {
            display: inline;
            margin-left: 6px;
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

        input[type="text"] {
            width: 280px;
        }

        select {
            min-width: 290px;
        }

        textarea {
            width: 100%;
            min-height: 110px;
            resize: vertical;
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
            min-width: 900px;
            border-collapse: collapse;
        }

        th,
        td {
            padding: 13px 16px;
            border-bottom: 1px solid #f0e6df;
            text-align: left;
            vertical-align: top;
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

        .pet-link {
            color: #4b423e;
            font-weight: bold;
            text-decoration: none;
            border-bottom: 1px dashed #cbbcb0;
        }

        .pet-link:hover {
            color: #55785c;
            border-bottom-color: #55785c;
        }

        .pet-meta {
            margin-top: 4px;
            color: #9b9088;
            font-size: 12px;
        }

        .visit-date {
            color: #4b423e;
            font-weight: bold;
        }

        .visit-time {
            margin-top: 3px;
            color: #9b9088;
            font-size: 12px;
        }

        .diagnosis-text {
            color: #4b423e;
            font-weight: bold;
        }

        .treatment-text {
            margin-top: 4px;
            color: #857a72;
            font-size: 13px;
        }

        .tag {
            display: inline-block;
            padding: 5px 10px;
            border-radius: 20px;
            background: #f3eee7;
            color: #705d4e;
            font-size: 12px;
        }

        .tag.follow-up {
            background: #edf4eb;
            color: #4d7457;
        }

        .tag.status-pending {
            background: #fff3dc;
            color: #8a6a3c;
        }

        .tag.status-completed {
            background: #edf4eb;
            color: #4d7457;
        }

        .tag.status-cancelled {
            background: #fdeeec;
            color: #8d4a43;
        }

        .tag.status-absent {
            background: #f3eee7;
            color: #6f5d4f;
        }

        .visit-status {
            margin-top: 6px;
        }

        .no-appointment {
            display: inline-block;
            padding: 10px 15px;
            border: 1px dashed #ddcdbf;
            border-radius: 8px;
            background: #fffdf9;
            color: #8a7f77;
            font-size: 14px;
        }

        .muted {
            color: #9b9088;
        }

        .view-link {
            display: inline-block;
            padding: 7px 11px;
            border: 1px solid #e4d9d0;
            border-radius: 7px;
            color: #55785c;
            font-size: 13px;
            text-decoration: none;
            white-space: nowrap;
        }

        .form-card {
            max-width: 680px;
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
            font-weight: normal;
        }

        .form-row input[type="text"],
        .form-row input[type="date"],
        .form-row select {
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

        .detail-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
            gap: 16px;
            margin-top: 6px;
        }

        .detail-card {
            padding: 20px;
            border: 1px solid #eddfd5;
            border-radius: 14px;
            background: #fffaf4;
        }

        .detail-card h3 {
            margin: 0 0 12px;
            color: #648a70;
            font-size: 12px;
            letter-spacing: 1px;
            text-transform: uppercase;
        }

        .detail-line {
            margin: 7px 0;
            font-size: 14px;
        }

        .detail-line .label {
            display: inline-block;
            min-width: 96px;
            color: #9b9088;
            font-size: 12px;
        }

        .detail-wide {
            grid-column: 1 / -1;
        }

        .long-text {
            margin: 0;
            color: #4b423e;
            line-height: 1.65;
            white-space: pre-wrap;
        }

        .detail-value {
            color: #4b423e;
            font-weight: bold;
        }

        .empty-box {
            margin-top: 18px;
            padding: 30px;
            border: 1px dashed #ddcdbf;
            border-radius: 14px;
            background: #fffdf9;
            color: #8a7f77;
            text-align: center;
            line-height: 1.7;
        }

        .back-link {
            display: inline-block;
            margin-bottom: 6px;
            color: #638568;
            font-size: 13px;
            text-decoration: none;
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

            .footer {
                flex-direction: column;
                gap: 7px;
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
                    <span class="clinic-label">/
                        {{ section_label|default("Medical records") }}</span>
                </div>
            </div>

            <div class="user-circle">JD</div>
        </header>

        {% with messages = get_flashed_messages(with_categories=true) %}
            {% for category, message in messages %}
                <div class="message {{ 'error' if category == 'error' }}">{{ message }}</div>
            {% endfor %}
        {% endwith %}

        {% if nav %}{{ nav|safe }}{% endif %}
"""

PAGE_END = """
        <footer class="footer">
            <span>PetCare Management System</span>
            <span>A little care goes a long way.</span>
        </footer>
    </main>
</body>
</html>
"""


# ---------------------------------------------------------------------------
# 4. Templates
# ---------------------------------------------------------------------------

UPCOMING_TABLE = """
        <div class="table-wrapper">
            <table>
                <thead>
                    <tr>
                        <th>Visit date</th>
                        <th>Veterinarian</th>
                        <th>Status</th>
                        <th></th>
                    </tr>
                </thead>

                <tbody>
                    {% for item in upcoming %}
                    <tr>
                        <td>
                            <div class="visit-date">
                                {{ item["visit_datetime"][:10] }}
                            </div>
                            <div class="visit-time">
                                {{ item["visit_datetime"][11:] }}
                            </div>
                        </td>

                        <td>
                            {{ item["vet_name"] }}
                            <div class="pet-meta">
                                {{ item["vet_specialty"] }}
                            </div>
                        </td>

                        <td>
                            <span class="tag status-{{ item['display_status']|lower }}">
                                {{ item["display_status"] }}
                            </span>
                        </td>

                        <td class="actions">
                            <a class="button primary-button add-link"
                               href="{{ url_for(
                                   'add_record',
                                   pet_id=pet['pet_id'],
                                   appointment_id=item['appointment_id']
                               ) }}">
                                + Add Medical Record
                            </a>
                        </td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
"""

RECORD_TABLE = """
        <div class="table-wrapper">
            <table>
                <thead>
                    <tr>
                        <th>Visit date</th>
                        <th>Veterinarian</th>
                        <th>Diagnosis and treatment</th>
                        <th>Status</th>
                        <th></th>
                    </tr>
                </thead>

                <tbody>
                    {% for record in records %}
                    <tr>
                        <td>
                            <div class="visit-date">
                                {{ record["visit_datetime"][:10] }}
                            </div>
                            <div class="visit-time">
                                {{ record["visit_datetime"][11:] }}
                            </div>
                        </td>

                        <td>
                            {{ record["vet_name"] }}
                            <div class="pet-meta">
                                {{ record["vet_specialty"] }}
                            </div>
                        </td>

                        <td>
                            <div class="diagnosis-text">
                                {{ record["diagnosis"] }}
                            </div>
                            <div class="treatment-text">
                                {{ record["treatment"] }}
                            </div>
                        </td>

                        <td>
                            <span class="tag status-{{ record['display_status']|lower }}">
                                {{ record["display_status"] }}
                            </span>
                        </td>

                        <td class="actions">
                            <a class="view-link"
                               href="{{ url_for(
                                   'record_detail',
                                   record_id=record['record_id']
                               ) }}">
                                View
                            </a>

                            <form class="inline-form" method="post"
                                  action="{{ url_for(
                                      'delete_record',
                                      record_id=record['record_id']
                                  ) }}"
                                  onsubmit="return confirm(
                                      'Delete this medical record?');">
                                <button class="button danger-button" type="submit">
                                    Delete
                                </button>
                            </form>
                        </td>
                    </tr>
                    {% else %}
                    <tr>
                        <td colspan="5" class="muted">
                            No medical records yet.
                        </td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
"""

PET_TABLE = """
        <div class="table-wrapper">
            <table>
                <thead>
                    <tr>
                        <th>Pet</th>
                        <th>Owner</th>
                        <th>Records</th>
                        <th>Latest visit</th>
                        <th></th>
                    </tr>
                </thead>

                <tbody>
                    {% for pet in pets %}
                    <tr>
                        <td>
                            <a class="pet-link"
                               href="{{ url_for('pet_history', pet_id=pet['pet_id']) }}">
                                {{ pet["pet_name"] }}
                            </a>
                            <div class="pet-meta">
                                {{ pet["species"] }}
                                {% if pet["breed"] %}· {{ pet["breed"] }}{% endif %}
                            </div>
                        </td>

                        <td>
                            {{ pet["owner_name"] }}
                            <div class="pet-meta">
                                {{ pet["owner_phone"] or "" }}
                            </div>
                        </td>

                        <td>
                            <span class="tag">{{ pet["record_count"] }}</span>
                        </td>

                        <td>
                            {% if pet["latest_visit"] %}
                                {{ pet["latest_visit"][:10] }}
                            {% else %}
                                <span class="muted">—</span>
                            {% endif %}
                        </td>

                        <td>
                            <a class="view-link"
                               href="{{ url_for('pet_history', pet_id=pet['pet_id']) }}">
                                View
                            </a>
                        </td>
                    </tr>
                    {% else %}
                    <tr>
                        <td colspan="5" class="muted">No pets found.</td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
"""

PET_LIST_PAGE = """
        <section class="heading">
            <div>
                <div class="eyebrow">CLINICAL HISTORY</div>
                <h1>Medical Records</h1>
                <p class="subtitle">
                    Pick a pet to see every record of that pet.
                </p>
            </div>
        </section>

        <form class="filter-box" method="get" action="{{ url_for('record_list') }}">
            <input
                type="text"
                name="q"
                placeholder="Search by pet name"
                value="{{ keyword }}"
            >

            <button class="search-button" type="submit">Search</button>

            <a class="show-all" href="{{ url_for('record_list') }}">Show All</a>
        </form>

        <div class="summary">
            <strong>
                Pets
                <small>{{ pets|length }} result(s)</small>
            </strong>

            <small>Sorted by name</small>
        </div>

        {{ table|safe }}
"""

PET_PAGE = """
        <a class="back-link" href="{{ url_for('record_list') }}">
            ← Back to all pets
        </a>

        <section class="heading">
            <div>
                <div class="eyebrow">PET PROFILE</div>
                <h1>{{ pet["pet_name"] }}</h1>
                <p class="subtitle">
                    {{ pet["species"] }}{% if pet["breed"] %} · {{ pet["breed"] }}{% endif %}
                    · owner: {{ pet["owner_name"] }}
                </p>
            </div>
        </section>

        <div class="detail-grid">
            <div class="detail-card">
                <h3>Pet</h3>
                <div class="detail-line">
                    <span class="label">Name</span>
                    <span class="detail-value">{{ pet["pet_name"] }}</span>
                </div>
                <div class="detail-line">
                    <span class="label">Species</span>
                    {{ pet["species"] }}
                    {% if pet["breed"] %} / {{ pet["breed"] }}{% endif %}
                </div>
                <div class="detail-line">
                    <span class="label">Sex</span>
                    {{ pet["sex"] or "—" }}
                </div>
                <div class="detail-line">
                    <span class="label">Born</span>
                    {{ pet["date_of_birth"] or "—" }}
                </div>
                <div class="detail-line">
                    <span class="label">Weight</span>
                    {% if pet["weight_kg"] is not none %}
                        {{ pet["weight_kg"] }} kg
                    {% else %}
                        —
                    {% endif %}
                </div>
            </div>

            <div class="detail-card">
                <h3>Owner</h3>
                <div class="detail-line">
                    <span class="label">Name</span>
                    <span class="detail-value">{{ pet["owner_name"] }}</span>
                </div>
                <div class="detail-line">
                    <span class="label">Phone</span>
                    {{ pet["owner_phone"] or "—" }}
                </div>
                <div class="detail-line">
                    <span class="label">Email</span>
                    {{ pet["owner_email"] or "—" }}
                </div>
                <div class="detail-line">
                    <span class="label">Address</span>
                    {{ pet["owner_address"] or "—" }}
                </div>
            </div>
        </div>

        <div class="summary">
            <strong>
                Upcoming appointments
                <small>{{ upcoming|length }}</small>
            </strong>

            <small>Visits that have no record yet</small>
        </div>

        {% if upcoming %}
            {{ upcoming_table|safe }}
        {% else %}
            <div class="no-appointment">
                Please make an appointment first.
            </div>
        {% endif %}

        <div class="summary">
            <strong>
                Medical records
                <small>{{ records|length }}</small>
            </strong>

            {% if records %}
            <small>
                Latest visit {{ records[0]["visit_datetime"][:10] }}
            </small>
            {% endif %}
        </div>

        {{ record_table|safe }}
"""

DETAIL_PAGE = """
        <a class="back-link"
           href="{{ url_for('pet_history', pet_id=record['pet_id']) }}">
            ← Back to {{ record["pet_name"] }}
        </a>

        <section class="heading">
            <div>
                <div class="eyebrow">MEDICAL RECORD #{{ "%03d"|format(record["record_id"]) }}</div>
                <h1>{{ record["diagnosis"] }}</h1>
                <p class="subtitle">
                    {{ record["pet_name"] }} · visit on
                    {{ record["visit_datetime"][:10] }}
                    {{ record["visit_datetime"][11:] }}
                </p>
            </div>
        </section>

        <div class="detail-grid">
            <div class="detail-card">
                <h3>Pet</h3>
                <div class="detail-line">
                    <span class="label">Name</span>
                    <span class="detail-value">{{ record["pet_name"] }}</span>
                </div>
                <div class="detail-line">
                    <span class="label">Species</span>
                    {{ record["species"] }}
                    {% if record["breed"] %} / {{ record["breed"] }}{% endif %}
                </div>
                <div class="detail-line">
                    <span class="label">Sex</span>
                    {{ record["sex"] or "—" }}
                </div>
                <div class="detail-line">
                    <span class="label">Born</span>
                    {{ record["date_of_birth"] or "—" }}
                </div>
                <div class="detail-line">
                    <span class="label">Weight</span>
                    {% if record["weight_kg"] is not none %}
                        {{ record["weight_kg"] }} kg
                    {% else %}
                        —
                    {% endif %}
                </div>
            </div>

            <div class="detail-card">
                <h3>Owner</h3>
                <div class="detail-line">
                    <span class="label">Name</span>
                    <span class="detail-value">{{ record["owner_name"] }}</span>
                </div>
                <div class="detail-line">
                    <span class="label">Phone</span>
                    {{ record["owner_phone"] or "—" }}
                </div>
                <div class="detail-line">
                    <span class="label">Email</span>
                    {{ record["owner_email"] or "—" }}
                </div>
                <div class="detail-line">
                    <span class="label">Address</span>
                    {{ record["owner_address"] or "—" }}
                </div>
            </div>

            <div class="detail-card">
                <h3>Visit</h3>
                <div class="detail-line">
                    <span class="label">Date</span>
                    <span class="detail-value">{{ record["visit_datetime"] }}</span>
                </div>
                <div class="detail-line">
                    <span class="label">Veterinarian</span>
                    {{ record["vet_name"] }}
                </div>
                <div class="detail-line">
                    <span class="label">Specialty</span>
                    {{ record["vet_specialty"] }}
                </div>
                <div class="detail-line">
                    <span class="label">Reason</span>
                    {{ record["visit_reason"] or "—" }}
                </div>
                <div class="detail-line">
                    <span class="label">Appointment</span>
                    <span class="tag">#{{ record["appointment_id"] }}</span>
                    <span class="tag status-{{ record['display_status']|lower }}">
                        {{ record["display_status"] }}
                    </span>
                </div>
            </div>

            <div class="detail-card">
                <h3>Follow-up</h3>
                <div class="detail-line">
                    <span class="label">Next visit</span>
                    {% if record["follow_up_date"] %}
                        <span class="tag follow-up">
                            {{ record["follow_up_date"] }}
                        </span>
                    {% else %}
                        <span class="muted">Not scheduled</span>
                    {% endif %}
                </div>
                <div class="detail-line">
                    <span class="label">Recorded</span>
                    {{ record["created_at"] }}
                </div>
            </div>

            <div class="detail-card detail-wide">
                <h3>Diagnosis</h3>
                <p class="long-text">{{ record["diagnosis"] }}</p>
            </div>

            <div class="detail-card detail-wide">
                <h3>Treatment</h3>
                <p class="long-text">{{ record["treatment"] }}</p>
            </div>

            <div class="detail-card detail-wide">
                <h3>Notes</h3>
                <p class="long-text">
                    {{ record["notes"] or "No additional notes." }}
                </p>
            </div>
        </div>
"""

FORM_PAGE = """
        <a class="back-link"
           href="{{ url_for('pet_history', pet_id=pet['pet_id']) }}">
            ← Back to {{ pet["pet_name"] }}'s history
        </a>

        <section class="heading">
            <div>
                <div class="eyebrow">NEW CLINICAL NOTE</div>
                <h1>Add Medical Record</h1>
                <p class="subtitle">
                    {{ pet["pet_name"] }}{% if pet["breed"] %} · {{ pet["breed"] }}{% endif %}
                    · owner {{ pet["owner_name"] }}
                </p>
            </div>
        </section>

        {% if not appointments %}
            <div class="empty-box">
                <strong>Please make an appointment first.</strong><br>
                {{ pet["pet_name"] }} has no appointment that can receive
                a medical record.
            </div>
        {% else %}
            <div class="form-card">
                <form method="post" action="{{ url_for('add_record') }}">
                    <input type="hidden" name="pet_id" value="{{ pet['pet_id'] }}">

                    <div class="form-row">
                        <label for="appointment_id">Appointment *</label>

                        <select id="appointment_id" name="appointment_id" required>
                            <option value="">Choose an appointment</option>

                            {% for item in appointments %}
                                <option value="{{ item['appointment_id'] }}"
                                    {% if item['appointment_id'] == selected_appointment_id %}selected{% endif %}>
                                    {{ item["appointment_datetime"] }} ·
                                    {{ item["vet_name"] }}
                                    {% if item["reason"] %} · {{ item["reason"] }}{% endif %}
                                </option>
                            {% endfor %}
                        </select>

                        <span class="hint">
                            Appointments of {{ pet["pet_name"] }} that do not
                            have a record yet.
                        </span>
                    </div>

                    <div class="form-row">
                        <label for="diagnosis">Diagnosis *</label>

                        <select id="diagnosis" name="diagnosis" required>
                            <option value="">Choose a diagnosis</option>

                            {% for item in diagnoses %}
                                <option value="{{ item }}"
                                    {% if item == form['diagnosis'] %}selected{% endif %}>
                                    {{ item }}
                                </option>
                            {% endfor %}
                        </select>
                    </div>

                    <div class="form-row">
                        <label for="treatment">Treatment *</label>

                        <select id="treatment" name="treatment" required>
                            <option value="">Choose a treatment</option>

                            {% for item in treatments %}
                                <option value="{{ item }}"
                                    {% if item == form['treatment'] %}selected{% endif %}>
                                    {{ item }}
                                </option>
                            {% endfor %}
                        </select>

                        <span class="hint">
                            Treatments follow the chosen diagnosis.
                        </span>
                    </div>

                    <script>
                        (function () {
                            var pairs = {{ pairs|tojson }};
                            var diagnosis = document.getElementById("diagnosis");
                            var treatment = document.getElementById("treatment");

                            function fill(preserve) {
                                var allowed = pairs[diagnosis.value] || [];
                                var current = preserve ? treatment.value : "";

                                treatment.innerHTML = "";

                                var blank = document.createElement("option");
                                blank.value = "";
                                blank.textContent = allowed.length
                                    ? "Choose a treatment"
                                    : "Choose a diagnosis first";
                                treatment.appendChild(blank);

                                allowed.forEach(function (name) {
                                    var option = document.createElement("option");
                                    option.value = name;
                                    option.textContent = name;

                                    if (name === current) {
                                        option.selected = true;
                                    }

                                    treatment.appendChild(option);
                                });
                            }

                            diagnosis.addEventListener("change", function () {
                                fill(false);
                            });

                            fill(true);
                        })();
                    </script>

                    <div class="form-row">
                        <label for="follow_up_date">Follow-up date</label>
                        <input id="follow_up_date" type="date" name="follow_up_date"
                               value="{{ form['follow_up_date'] }}">
                        <span class="hint">Optional, format YYYY-MM-DD.</span>
                    </div>

                    <div class="form-row">
                        <label for="notes">Notes</label>
                        <textarea id="notes" name="notes">{{ form["notes"] }}</textarea>
                    </div>

                    <div class="form-actions">
                        <button class="button primary-button" type="submit">
                            Save Record
                        </button>

                        <a class="cancel-link"
                           href="{{ url_for('pet_history', pet_id=pet['pet_id']) }}">
                            Cancel
                        </a>
                    </div>
                </form>
            </div>
        {% endif %}
"""


# ---------------------------------------------------------------------------
# 5. Routes
# ---------------------------------------------------------------------------

def derive_status(status: str, visit_datetime: str) -> str:
    """Status shown on the page.

    A record is only written when the visit is finished, so the appointment is
    marked Completed at the same moment (see add_record). The clock is used
    for the appointments that do not have a record yet:
      - cancelled                         -> Cancelled
      - completed                         -> Completed
      - still in the future, no record    -> Pending
      - already happened, no record       -> Absent
    """
    if status == "Cancelled":
        return "Cancelled"

    if status == "Completed":
        return "Completed"

    try:
        visit = datetime.strptime(visit_datetime, "%Y-%m-%d %H:%M")
    except (TypeError, ValueError):
        return status

    return "Pending" if visit >= datetime.now() else "Absent"


def pet_timeline(connection, pet_id: int) -> list:
    """Everything that belongs in a pet's table.

    Written records plus the appointments still waiting for one, so that an
    upcoming visit can be written up straight from the table.
    """
    items = []

    record_rows = connection.execute(
        RECORD_SELECT + " WHERE p.pet_id = ?", (pet_id,)
    ).fetchall()

    for row in record_rows:
        item = dict(row)
        item["kind"] = "record"
        item["display_status"] = derive_status(
            row["appointment_status"], row["visit_datetime"]
        )
        items.append(item)

    appointment_rows = connection.execute(
        OPEN_APPOINTMENTS_SQL, (pet_id,)
    ).fetchall()

    for row in appointment_rows:
        items.append({
            "kind": "appointment",
            "record_id": None,
            "appointment_id": row["appointment_id"],
            "visit_datetime": row["appointment_datetime"],
            "vet_name": row["vet_name"],
            "vet_specialty": row["vet_specialty"],
            "display_status": derive_status(
                "Confirmed", row["appointment_datetime"]
            ),
        })

    items.sort(key=lambda item: item["visit_datetime"], reverse=True)

    return items


def page(title: str, body: str, **context) -> str:
    return render_template_string(
        PAGE_START + body + PAGE_END,
        page_title=title,
        **context,
    )


@app.route("/")
def record_list():
    keyword = request.args.get("q", "").strip()

    where = ""
    parameters = []

    if keyword:
        where = "WHERE p.pet_name LIKE ?"
        parameters.append(f"%{keyword}%")

    connection = get_connection()
    try:
        pets = connection.execute(
            PET_LIST_SQL.format(where=where), parameters
        ).fetchall()
    finally:
        connection.close()

    table = render_template_string(PET_TABLE, pets=pets)

    return page(
        "Medical Records",
        PET_LIST_PAGE,
        pets=pets,
        keyword=keyword,
        table=table,
    )


@app.route("/pet/<int:pet_id>")
def pet_history(pet_id: int):
    connection = get_connection()
    try:
        pet = connection.execute(ONE_PET_SQL, (pet_id,)).fetchone()

        if pet is None:
            return page(
                "Pet not found",
                """
                <div class="empty-box">
                    This pet does not exist.
                    <br><a class="back-link" href="{{ url_for('record_list') }}">
                        ← Back to all pets
                    </a>
                </div>
                """,
            ), 404

        items = pet_timeline(connection, pet_id)

        records = sorted(
            (item for item in items if item["kind"] == "record"),
            key=lambda item: item["visit_datetime"],
            reverse=True,
        )
        upcoming = sorted(
            (item for item in items if item["kind"] == "appointment"),
            key=lambda item: item["visit_datetime"],
        )
    finally:
        connection.close()

    return page(
        "Pet Profile",
        PET_PAGE,
        pet=pet,
        records=records,
        upcoming=upcoming,
        upcoming_table=render_template_string(
            UPCOMING_TABLE, upcoming=upcoming, pet=pet
        ),
        record_table=render_template_string(
            RECORD_TABLE, records=records
        ),
    )


@app.route("/record/<int:record_id>")
def record_detail(record_id: int):
    connection = get_connection()
    try:
        record = connection.execute(
            RECORD_SELECT + " WHERE m.record_id = ?",
            (record_id,),
        ).fetchone()
    finally:
        connection.close()

    if record is None:
        return page(
            "Record not found",
            """
            <div class="empty-box">
                This medical record does not exist.
                <br><a class="back-link" href="{{ url_for('record_list') }}">
                    ← Back to all pets
                </a>
            </div>
            """,
        ), 404

    record = dict(record)
    record["display_status"] = derive_status(
        record["appointment_status"], record["visit_datetime"]
    )

    return page("Medical Record", DETAIL_PAGE, record=record)


@app.route("/record/<int:record_id>/delete", methods=["POST"])
def delete_record(record_id: int):
    connection = get_connection()

    try:
        row = connection.execute("""
            SELECT a.pet_id, a.appointment_id, a.appointment_datetime
            FROM Medical_Record AS m
            JOIN Appointment AS a ON a.appointment_id = m.appointment_id
            WHERE m.record_id = ?
        """, (record_id,)).fetchone()

        if row is None:
            flash("That medical record does not exist.", "error")
            return redirect(url_for("record_list"))

        connection.execute(
            "DELETE FROM Medical_Record WHERE record_id = ?",
            (record_id,),
        )

        # Deleting the record re-opens the visit, so the appointment goes back
        # to the status it had before the record was written: a visit that has
        # not happened yet returns to Confirmed, a past one stays Completed.
        try:
            visit = datetime.strptime(
                row["appointment_datetime"], "%Y-%m-%d %H:%M"
            )
        except (TypeError, ValueError):
            visit = None

        if visit is not None and visit >= datetime.now():
            connection.execute("""
                UPDATE Appointment
                SET status = 'Confirmed'
                WHERE appointment_id = ?
            """, (row["appointment_id"],))

        connection.commit()

        pet_id = row["pet_id"]

    except sqlite3.Error:
        connection.rollback()
        flash("This medical record could not be deleted.", "error")
        return redirect(url_for("record_list"))

    finally:
        connection.close()

    flash("Medical record deleted.")

    return redirect(url_for("pet_history", pet_id=pet_id))


@app.route("/add", methods=["GET", "POST"])
def add_record():
    raw_pet_id = request.values.get("pet_id", "").strip()

    if not raw_pet_id.isdigit():
        flash("Choose a pet first, then use the Add button.", "error")
        return redirect(url_for("record_list"))

    pet_id = int(raw_pet_id)

    connection = get_connection()

    try:
        pet = connection.execute(ONE_PET_SQL, (pet_id,)).fetchone()

        if pet is None:
            return page(
                "Pet not found",
                """
                <div class="empty-box">
                    This pet does not exist.
                    <br><a class="back-link" href="{{ url_for('record_list') }}">
                        ← Back to all pets
                    </a>
                </div>
                """,
            ), 404

        appointments = connection.execute(
            OPEN_APPOINTMENTS_SQL, (pet_id,)
        ).fetchall()

        # The diagnosis / treatment drop-downs list what is already in use,
        # so the new record stays inside the clinic's vocabulary.
        pairs = diagnosis_options(connection)
        diagnoses = sorted(pairs)
        treatments = sorted({name for names in pairs.values() for name in names})

        if request.method == "GET":
            raw_id = request.args.get("appointment_id", "").strip()
            selected = int(raw_id) if raw_id.isdigit() else None

            return page(
                "Add Medical Record",
                FORM_PAGE,
                pet=pet,
                appointments=appointments,
                diagnoses=diagnoses,
                treatments=treatments,
                pairs=pairs,
                selected_appointment_id=selected,
                form={"diagnosis": "", "treatment": "",
                      "follow_up_date": "", "notes": ""},
            )

        # ---- POST -------------------------------------------------------
        raw_appointment_id = request.form.get("appointment_id", "").strip()
        diagnosis = request.form.get("diagnosis", "").strip()
        treatment = request.form.get("treatment", "").strip()
        follow_up_date = request.form.get("follow_up_date", "").strip()
        notes = request.form.get("notes", "").strip() or None

        form = {
            "diagnosis": diagnosis,
            "treatment": treatment,
            "follow_up_date": follow_up_date,
            "notes": notes or "",
        }

        def show_form(message: str):
            flash(message, "error")
            return page(
                "Add Medical Record",
                FORM_PAGE,
                pet=pet,
                appointments=appointments,
                diagnoses=diagnoses,
                treatments=treatments,
                pairs=pairs,
                selected_appointment_id=(
                    int(raw_appointment_id)
                    if raw_appointment_id.isdigit() else None
                ),
                form=form,
            )

        if not raw_appointment_id.isdigit():
            return show_form("Please choose an appointment.")

        appointment_id = int(raw_appointment_id)

        if not diagnosis or not treatment:
            return show_form("Diagnosis and treatment are required.")

        if treatment not in pairs.get(diagnosis, []):
            return show_form(
                "Choose a diagnosis, then the treatment that belongs to it."
            )

        if follow_up_date:
            try:
                datetime.strptime(follow_up_date, "%Y-%m-%d")
            except ValueError:
                return show_form("Follow-up date must look like 2026-11-30.")

        # Re-checked on the server: the appointment must belong to this pet,
        # must not be cancelled, and must not have a record yet.
        usable_ids = {row["appointment_id"] for row in appointments}
        if appointment_id not in usable_ids:
            return show_form(
                "That appointment already has a medical record, "
                "or it was cancelled."
            )

        try:
            cursor = connection.execute("""
                INSERT INTO Medical_Record
                    (appointment_id, diagnosis, treatment, notes, follow_up_date)
                VALUES (?, ?, ?, ?, ?)
            """, (
                appointment_id,
                diagnosis,
                treatment,
                notes,
                follow_up_date or None,
            ))

            # A record means the visit happened, so the appointment is closed.
            connection.execute("""
                UPDATE Appointment
                SET status = 'Completed'
                WHERE appointment_id = ?
            """, (appointment_id,))

            connection.commit()

        except sqlite3.IntegrityError:
            connection.rollback()
            return show_form(
                "This appointment already has a medical record."
            )

        record_id = cursor.lastrowid

    finally:
        connection.close()

    flash("Medical record created successfully.")

    return redirect(url_for("record_detail", record_id=record_id))


# ---------------------------------------------------------------------------
# 6. Start
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print("Medical Records module — Member 4")
    print("Database:", DB_PATH, "| exists:", DB_PATH.is_file())

    if not DB_PATH.is_file():
        print("clinic.db was not found. Set PETCARE_DB to its full path.")

    app.run(host="127.0.0.1", port=5001, debug=False, use_reloader=False)
