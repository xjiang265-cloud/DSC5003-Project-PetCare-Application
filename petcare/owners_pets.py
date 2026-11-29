import os
import sqlite3
from datetime import date
import math
from pathlib import Path
from contextlib import closing
from flask import Flask, Blueprint, request, render_template_string, redirect, url_for, flash

DB_PATH = Path(os.environ.get("PETCARE_DB", Path(__file__).resolve().parent / "database" / "clinic.db")).expanduser()
owner_pet = Blueprint("owner_pet", __name__)


def get_connection():
    if not DB_PATH.is_file():
        raise FileNotFoundError(f"Database not found: {DB_PATH}")
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

PAGE_START = '\n<!DOCTYPE html>\n<html lang="en">\n<head>\n    <meta charset="UTF-8">\n    <meta name="viewport" content="width=device-width, initial-scale=1.0">\n    <title>Owner &amp; Pet Management</title>\n\n    <style>\n        * {\n            box-sizing: border-box;\n        }\n\n        body {\n            margin: 0;\n            min-height: 100vh;\n            color: #403936;\n            font-family: Arial, sans-serif;\n            background: linear-gradient(\n                135deg,\n                #fff8ef 0%,\n                #f4faf4 52%,\n                #fff0f2 100%\n            );\n            overflow-x: hidden;\n        }\n\n        .pet-scenery {\n            position: fixed;\n            inset: 0;\n            overflow: hidden;\n            pointer-events: none;\n            z-index: 0;\n        }\n\n        .pet {\n            position: absolute;\n            font-size: 46px;\n            opacity: 0.22;\n            animation: floatPet 7s ease-in-out infinite;\n        }\n\n        .pet:nth-child(1) {\n            top: 10%;\n            left: 3%;\n            animation-delay: 0s;\n        }\n\n        .pet:nth-child(2) {\n            top: 30%;\n            right: 4%;\n            animation-delay: 1s;\n        }\n\n        .pet:nth-child(3) {\n            top: 62%;\n            left: 2%;\n            animation-delay: 2s;\n        }\n\n        .pet:nth-child(4) {\n            top: 81%;\n            right: 6%;\n            animation-delay: 0.5s;\n        }\n\n        .pet:nth-child(5) {\n            top: 8%;\n            right: 20%;\n            animation-delay: 1.5s;\n        }\n\n        .pet:nth-child(6) {\n            top: 48%;\n            left: 5%;\n            animation-delay: 2.5s;\n        }\n\n        .pet:nth-child(7) {\n            top: 70%;\n            right: 3%;\n            animation-delay: 1.2s;\n        }\n\n        .pet:nth-child(8) {\n            top: 90%;\n            left: 22%;\n            animation-delay: 0.8s;\n        }\n\n        @keyframes floatPet {\n            0%, 100% {\n                transform: translateY(0) rotate(-6deg);\n            }\n\n            50% {\n                transform: translateY(-16px) rotate(6deg);\n            }\n        }\n\n        .page-shell {\n            position: relative;\n            z-index: 1;\n            width: min(1180px, calc(100% - 32px));\n            margin: 30px auto;\n            padding: 28px 32px 44px;\n            background: rgba(255, 253, 249, 0.95);\n            border: 1px solid #eaded3;\n            border-radius: 20px;\n            box-shadow: 0 12px 35px rgba(104, 82, 62, 0.10);\n        }\n\n        .topbar {\n            display: flex;\n            align-items: center;\n            justify-content: space-between;\n            padding-bottom: 20px;\n            border-bottom: 1px solid #eee3da;\n        }\n\n        .brand {\n            display: flex;\n            align-items: center;\n            gap: 12px;\n            color: #455d4b;\n            font-size: 20px;\n            font-weight: bold;\n        }\n\n        .brand-icon {\n            display: grid;\n            place-items: center;\n            width: 44px;\n            height: 44px;\n            border-radius: 14px;\n            background: #e5f0e5;\n            font-size: 25px;\n        }\n\n        .clinic-label {\n            color: #958b83;\n            font-size: 13px;\n            font-weight: normal;\n        }\n\n        .user-circle {\n            display: grid;\n            place-items: center;\n            width: 42px;\n            height: 42px;\n            border-radius: 50%;\n            background: #f5e0d5;\n            color: #805948;\n            font-weight: bold;\n        }\n\n        h1 {\n            margin: 8px 0;\n            color: #4e433d;\n            font-family: Georgia, serif;\n            font-size: 36px;\n        }\n\n        h2 {\n            color: #624f45;\n        }\n\n        .heading {\n            display: flex;\n            align-items: end;\n            justify-content: space-between;\n            gap: 20px;\n            margin: 34px 0 24px;\n        }\n\n        .eyebrow {\n            color: #648a70;\n            font-size: 12px;\n            font-weight: bold;\n            letter-spacing: 1.2px;\n        }\n\n        .subtitle {\n            margin: 0;\n            color: #897f78;\n        }\n\n        .button,\n        button {\n            border: 0;\n            border-radius: 8px;\n            padding: 10px 15px;\n            font-size: 14px;\n            cursor: pointer;\n        }\n\n        .primary-button {\n            background: #648b72;\n            color: white;\n            font-weight: bold;\n        }\n\n        .primary-button:hover {\n            background: #4f735b;\n        }\n\n        .danger-button {\n            background: #fff8f6;\n            border: 1px solid #efd6d1;\n            color: #b45e56;\n        }\n\n        .danger-button:hover {\n            background: #fce8e5;\n        }\n\n        .filter-box {\n            display: flex;\n            align-items: center;\n            gap: 10px;\n            flex-wrap: wrap;\n            padding: 15px;\n            border: 1px solid #eee1d7;\n            border-radius: 12px;\n            background: #fffaf4;\n        }\n\n        input,\n        select {\n            min-height: 40px;\n            padding: 8px 11px;\n            border: 1px solid #e3d8cf;\n            border-radius: 8px;\n            background: white;\n            color: #443c38;\n            font-size: 14px;\n        }\n\n        input[type="text"] {\n            width: 280px;\n        }\n\n        input[type="email"] {\n            width: 320px;\n        }\n\n        .search-button {\n            background: #e4efe5;\n            color: #4d7457;\n            font-weight: bold;\n        }\n\n        .show-all {\n            margin-left: auto;\n            color: #5f8669;\n            font-weight: bold;\n            text-decoration: none;\n        }\n\n        .message {\n            margin: 16px 0;\n            padding: 12px 15px;\n            border-left: 4px solid #d6a85d;\n            border-radius: 7px;\n            background: #fff3dc;\n            color: #745d42;\n        }\n\n        .summary {\n            display: flex;\n            justify-content: space-between;\n            margin: 22px 3px 11px;\n        }\n\n        .summary small {\n            color: #938980;\n        }\n\n        .table-wrapper {\n            overflow-x: auto;\n            border: 1px solid #eddfd5;\n            border-radius: 12px;\n            background: rgba(255, 253, 249, 0.96);\n        }\n\n        table {\n            width: 100%;\n            min-width: 820px;\n            border-collapse: collapse;\n        }\n\n        th,\n        td {\n            padding: 13px 16px;\n            border-bottom: 1px solid #f0e6df;\n            text-align: left;\n        }\n\n        th {\n            background: #edf4eb;\n            color: #667b69;\n            font-size: 12px;\n            letter-spacing: 0.6px;\n            text-transform: uppercase;\n        }\n\n        tr:nth-child(even) {\n            background: #fcfaf6;\n        }\n\n        tr:hover {\n            background: #fff8ee;\n        }\n\n        .doctor-name {\n            color: #4b423e;\n            font-weight: bold;\n        }\n\n        .doctor-id {\n            margin-top: 3px;\n            color: #9b9088;\n            font-size: 12px;\n        }\n\n        .specialty-tag {\n            display: inline-block;\n            padding: 6px 11px;\n            border-radius: 20px;\n            background: #f3eee7;\n            color: #705d4e;\n            font-size: 13px;\n        }\n\n        .contact-email {\n            margin-top: 3px;\n            color: #948981;\n            font-size: 12px;\n        }\n\n        .actions {\n            white-space: nowrap;\n        }\n\n        .edit-link {\n            display: inline-block;\n            margin-right: 8px;\n            padding: 7px 11px;\n            border: 1px solid #e4d9d0;\n            border-radius: 7px;\n            color: #55785c;\n            font-size: 13px;\n            text-decoration: none;\n        }\n\n        .inline-form {\n            display: inline;\n        }\n\n        .form-card {\n            max-width: 620px;\n            padding: 24px;\n            border: 1px solid #eddfd5;\n            border-radius: 14px;\n            background: #fffaf4;\n        }\n\n        .form-row {\n            margin-bottom: 17px;\n        }\n\n        .form-row label {\n            display: block;\n            margin-bottom: 6px;\n            color: #665850;\n            font-weight: bold;\n        }\n\n        .form-row input {\n            width: 100%;\n        }\n\n        .form-actions {\n            margin-top: 24px;\n        }\n\n        .cancel-link {\n            margin-left: 12px;\n            color: #638568;\n            text-decoration: none;\n        }\n\n        .footer {\n            display: flex;\n            justify-content: space-between;\n            margin-top: 17px;\n            color: #988d85;\n            font-size: 12px;\n        }\n\n        @media (max-width: 700px) {\n            .page-shell {\n                width: calc(100% - 18px);\n                padding: 20px 15px 30px;\n            }\n\n            .heading {\n                align-items: start;\n                flex-direction: column;\n            }\n\n            .show-all {\n                margin-left: 0;\n            }\n\n            input[type="text"] {\n                width: 100%;\n            }\n\n            .footer {\n                flex-direction: column;\n                gap: 7px;\n            }\n\n            .pet {\n                font-size: 32px;\n            }\n        }\n\n        @media (prefers-reduced-motion: reduce) {\n            .pet {\n                animation: none;\n            }\n        }\n        .button { display:inline-block; text-decoration:none; }\n        .module-nav { display:flex; gap:10px; margin-bottom:18px; flex-wrap:wrap; }\n        .module-nav a { padding:10px 15px; border-radius:8px; text-decoration:none; color:#55785c; border:1px solid #e4d9d0; }\n        .module-nav .active { background:#e4efe5; font-weight:bold; }\n        </style>\n</head>\n\n<body>\n    <div class="pet-scenery" aria-hidden="true">\n        <span class="pet">🐱</span>\n        <span class="pet">🐶</span>\n        <span class="pet">🐈</span>\n        <span class="pet">🐕</span>\n        <span class="pet">🐾</span>\n        <span class="pet">😺</span>\n        <span class="pet">🐩</span>\n        <span class="pet">🐈\u200d⬛</span>\n    </div>\n\n    <main class="page-shell">\n        <header class="topbar">\n            <div class="brand">\n                <div class="brand-icon">🐾</div>\n                <div>\n                    PetCare\n                    <span class="clinic-label">/ Clinic dashboard</span>\n                </div>\n            </div>\n\n            <div class="user-circle">JD</div>\n        </header>\n\n        {% with messages = get_flashed_messages() %}\n            {% for message in messages %}\n                <div class="message">{{ message }}</div>\n            {% endfor %}\n        {% endwith %}\n'

PAGE_END = '\n        <footer class="footer">\n            <span>PetCare Management System</span>\n            <span>A little care goes a long way.</span>\n        </footer>\n    </main>\n</body>\n</html>\n'

NAV = ""

OWNER_LIST = """
<section class="heading"><div>
    <div class="eyebrow">CLIENT DIRECTORY</div>
    <h1>Owner &amp; Pet Management</h1>
    <p class="subtitle">Manage your clients and their beloved pets.</p>
</div><a class="button primary-button" href="{{ url_for('owner_pet.add_owner') }}">+ Add Owner</a></section>
""" + NAV + """
<form class="filter-box" method="get" action="{{ url_for('owner_pet.owner_list') }}">
    <input type="text" name="name" placeholder="Search by owner name" value="{{ name }}">
    <button class="search-button" type="submit">Search</button>
    <a class="show-all" href="{{ url_for('owner_pet.owner_list') }}">Show All</a>
</form>
<div class="summary"><strong>Pet Owners <small>{{ owners|length }} result(s)</small></strong><small>Manage your clinic clients</small></div>
<div class="table-wrapper"><table>
<thead><tr><th>Owner</th><th>Phone and Email</th><th>Address</th><th>Pets</th><th>Actions</th></tr></thead>
<tbody>{% for owner in owners %}<tr>
<td><div class="doctor-name">{{ owner.full_name }}</div><div class="doctor-id">ID {{ "%02d"|format(owner.owner_id) }}</div></td>
<td>{{ owner.phone }}<div class="contact-email">{{ owner.email or '' }}</div></td>
<td>{{ owner.address or '—' }}</td>
<td><a class="edit-link" href="{{ url_for('owner_pet.pet_list', owner_id=owner.owner_id) }}">View Pets ({{ owner.pet_count }})</a></td>
<td class="actions"><a class="edit-link" href="{{ url_for('owner_pet.edit_owner', owner_id=owner.owner_id) }}">Edit</a>
<form class="inline-form" method="post" action="{{ url_for('owner_pet.delete_owner', owner_id=owner.owner_id) }}" onsubmit="return confirm('Delete this owner?');"><button class="danger-button" type="submit">Delete</button></form></td>
</tr>{% else %}<tr><td colspan="5">No owners found.</td></tr>{% endfor %}</tbody>
</table></div>
"""

PET_LIST = """
<section class="heading"><div>
    <div class="eyebrow">CLIENT DIRECTORY</div>
    <h1>Pet Management</h1>
    <p class="subtitle">Manage pets and their owners.</p>
</div><a class="button primary-button" href="{{ url_for('owner_pet.add_pet') }}">+ Add Pet</a></section>
""" + NAV + """
<form class="filter-box" method="get" action="{{ url_for('owner_pet.pet_list') }}">
    <input type="text" name="name" placeholder="Search by pet name" value="{{ name }}">
    <select name="owner_id"><option value="">All Owners</option>
    {% for owner in owners %}<option value="{{ owner.owner_id }}" {% if owner.owner_id == selected_owner %}selected{% endif %}>{{ owner.full_name }}</option>{% endfor %}</select>
    <button class="search-button" type="submit">Search</button>
    <a class="show-all" href="{{ url_for('owner_pet.pet_list') }}">Show All</a>
</form>
<div class="summary"><strong>Pets <small>{{ pets|length }} result(s)</small></strong><small>Patient directory</small></div>
<div class="table-wrapper"><table>
<thead><tr><th>Pet</th><th>Species / Breed</th><th>Owner</th><th>Sex</th><th>Date of Birth</th><th>Weight (kg)</th><th>Actions</th></tr></thead>
<tbody>{% for pet in pets %}<tr>
<td><div class="doctor-name">{{ pet.pet_name }}</div><div class="doctor-id">ID {{ "%02d"|format(pet.pet_id) }}</div></td>
<td><span class="specialty-tag">{{ pet.species }}</span><div class="contact-email">{{ pet.breed or '' }}</div></td>
<td>{{ pet.owner_name }}</td><td>{{ pet.sex or '—' }}</td><td>{{ pet.date_of_birth or '—' }}</td><td>{{ pet.weight_kg if pet.weight_kg is not none else '—' }}</td>
<td class="actions"><a class="edit-link" href="{{ url_for('owner_pet.edit_pet', pet_id=pet.pet_id) }}">Edit</a>
<form class="inline-form" method="post" action="{{ url_for('owner_pet.delete_pet', pet_id=pet.pet_id) }}" onsubmit="return confirm('Delete this pet?');"><button class="danger-button" type="submit">Delete</button></form></td>
</tr>{% else %}<tr><td colspan="7">No pets found.</td></tr>{% endfor %}</tbody>
</table></div>
"""

@owner_pet.route("/owners")
def owner_list():
    name = request.args.get("name", "").strip()
    with closing(get_connection()) as conn:
        owners = conn.execute("""
            SELECT o.owner_id, o.full_name, o.phone, o.email, o.address,
                   COUNT(p.pet_id) AS pet_count
            FROM Owner o LEFT JOIN Pet p ON o.owner_id = p.owner_id
            WHERE o.full_name LIKE ?
            GROUP BY o.owner_id, o.full_name, o.phone, o.email, o.address
            ORDER BY o.owner_id
        """, (f"%{name}%",)).fetchall()
    return render_template_string(PAGE_START + OWNER_LIST + PAGE_END,
                                  owners=owners, name=name, section="owners")


@owner_pet.route("/pets")
def pet_list():
    name = request.args.get("name", "").strip()
    selected_owner = request.args.get("owner_id", type=int)
    sql = """
        SELECT p.*, o.full_name AS owner_name
        FROM Pet p JOIN Owner o ON p.owner_id = o.owner_id
        WHERE p.pet_name LIKE ?
    """
    params = [f"%{name}%"]
    if selected_owner is not None:
        sql += " AND p.owner_id = ?"
        params.append(selected_owner)
    sql += " ORDER BY p.pet_id"
    with closing(get_connection()) as conn:
        pets = conn.execute(sql, params).fetchall()
        owners = conn.execute("SELECT owner_id, full_name FROM Owner ORDER BY full_name").fetchall()
    return render_template_string(PAGE_START + PET_LIST + PAGE_END,
                                  pets=pets, owners=owners, name=name,
                                  selected_owner=selected_owner, section="pets")



# Reuse the existing PetCare design for the add forms.
ADD_FORM = """
<section class="heading"><div>
    <div class="eyebrow">CLIENT DIRECTORY</div>
    <h1>{{ page_title }}</h1>
    <p class="subtitle">Enter the information below.</p>
</div></section>
""" + NAV + """
<div class="form-card">
<form method="post">
    {% for field, label, kind, required in fields %}
    <div class="form-row">
        <label for="{{ field }}">{{ label }}{% if required %} *{% endif %}</label>
        {% if kind == 'owner' %}
        <select id="{{ field }}" name="{{ field }}" required style="width:100%">
            <option value="">Select an owner</option>
            {% for owner in owners %}
            <option value="{{ owner.owner_id }}" {% if values.get(field, '') == owner.owner_id|string %}selected{% endif %}>{{ owner.full_name }} (ID {{ owner.owner_id }})</option>
            {% endfor %}
        </select>
        {% else %}
        <input id="{{ field }}" name="{{ field }}" type="{{ kind }}" value="{{ values.get(field, '') }}" {% if required %}required{% endif %} {% if kind == 'number' %}min="0.01" step="0.01"{% endif %} {% if kind == 'date' %}max="{{ today }}"{% endif %}>
        {% endif %}
    </div>
    {% endfor %}
    <div class="form-actions">
        <button class="primary-button" type="submit">{{ 'Save Changes' if page_title.startswith('Edit') else page_title }}</button>
        <a class="cancel-link" href="{{ url_for(cancel_endpoint) }}">Cancel</a>
    </div>
</form>
</div>
"""

OWNER_FIELDS = [
    ('full_name', 'Full Name', 'text', True),
    ('phone', 'Phone', 'tel', True),
    ('email', 'Email', 'email', False),
    ('address', 'Address', 'text', False),
]
PET_FIELDS = [
    ('owner_id', 'Owner', 'owner', True),
    ('pet_name', 'Pet Name', 'text', True),
    ('species', 'Species', 'text', True),
    ('breed', 'Breed', 'text', False),
    ('sex', 'Sex', 'text', False),
    ('date_of_birth', 'Date of Birth', 'date', False),
    ('weight_kg', 'Weight (kg)', 'number', False),
    ('notes', 'Notes', 'text', False),
]


@owner_pet.route('/owners/add', methods=['GET', 'POST'])
@owner_pet.route('/owners/<int:owner_id>/edit', methods=['GET', 'POST'], endpoint='edit_owner')
def add_owner(owner_id=None):
    values = {field: request.form.get(field, '').strip()
              for field, *_ in OWNER_FIELDS}
    if owner_id is not None:
        with closing(get_connection()) as conn:
            existing = conn.execute('SELECT * FROM Owner WHERE owner_id = ?', (owner_id,)).fetchone()
        if existing is None:
            return 'Owner not found.', 404
        if request.method == 'GET':
            values = {field: str(existing[field]) if existing[field] is not None else '' for field, *_ in OWNER_FIELDS}
    if request.method == 'POST':
        if not values['full_name'] or not values['phone']:
            flash('Full Name and Phone are required.')
        else:
            with closing(get_connection()) as conn, conn:
                params = (values['full_name'], values['phone'],
                          values['email'] or None, values['address'] or None)
                if owner_id is None:
                    conn.execute("""INSERT INTO Owner (full_name, phone, email, address)
                                    VALUES (?, ?, ?, ?)""", params)
                else:
                    conn.execute("""UPDATE Owner SET full_name=?, phone=?, email=?, address=?
                                    WHERE owner_id=?""", params + (owner_id,))
            flash('Owner added successfully.' if owner_id is None else 'Owner updated successfully.')
            return redirect(url_for('owner_pet.owner_list'))
    return render_template_string(PAGE_START + ADD_FORM + PAGE_END,
                                  page_title='Add Owner' if owner_id is None else 'Edit Owner', fields=OWNER_FIELDS,
                                  values=values, section='owners',
                                  cancel_endpoint='owner_pet.owner_list')


@owner_pet.route('/pets/add', methods=['GET', 'POST'])
@owner_pet.route('/pets/<int:pet_id>/edit', methods=['GET', 'POST'], endpoint='edit_pet')
def add_pet(pet_id=None):
    values = {field: request.form.get(field, '').strip()
              for field, *_ in PET_FIELDS}
    with closing(get_connection()) as conn:
        owners = conn.execute('SELECT owner_id, full_name FROM Owner ORDER BY full_name').fetchall()
        if pet_id is not None:
            existing = conn.execute('SELECT * FROM Pet WHERE pet_id = ?', (pet_id,)).fetchone()
            if existing is None:
                return 'Pet not found.', 404
            if request.method == 'GET':
                values = {field: str(existing[field]) if existing[field] is not None else '' for field, *_ in PET_FIELDS}
        if request.method == 'POST':
            try:
                owner_id = int(values['owner_id'])
                if owner_id not in {owner['owner_id'] for owner in owners}:
                    raise ValueError('Please select an existing owner.')
                if not values['pet_name'] or not values['species']:
                    raise ValueError('Pet Name and Species are required.')
                weight = float(values['weight_kg']) if values['weight_kg'] else None
                if weight is not None and (not math.isfinite(weight) or weight <= 0):
                    raise ValueError('Weight must be a positive number.')
                if values['date_of_birth'] and date.fromisoformat(values['date_of_birth']) > date.today():
                    raise ValueError('Date of birth cannot be in the future.')
                with conn:
                    params = (owner_id, values['pet_name'], values['species'],
                              values['breed'] or None, values['sex'] or None,
                              values['date_of_birth'] or None, weight, values['notes'] or None)
                    if pet_id is None:
                        conn.execute("""INSERT INTO Pet (owner_id, pet_name, species, breed,
                                         sex, date_of_birth, weight_kg, notes)
                                         VALUES (?, ?, ?, ?, ?, ?, ?, ?)""", params)
                    else:
                        conn.execute("""UPDATE Pet SET owner_id=?, pet_name=?, species=?, breed=?,
                                         sex=?, date_of_birth=?, weight_kg=?, notes=? WHERE pet_id=?""",
                                     params + (pet_id,))
            except ValueError as exc:
                flash(str(exc))
            except sqlite3.IntegrityError:
                flash('Unable to save pet. Please check the owner and other information.')
            else:
                flash('Pet added successfully.' if pet_id is None else 'Pet updated successfully.')
                return redirect(url_for('owner_pet.pet_list', owner_id=owner_id))
    return render_template_string(PAGE_START + ADD_FORM + PAGE_END,
                                  page_title='Add Pet' if pet_id is None else 'Edit Pet', fields=PET_FIELDS,
                                  values=values, owners=owners, section='pets',
                                  today=date.today().isoformat(),
                                  cancel_endpoint='owner_pet.pet_list')


# Delete operations use POST and protect related records.
@owner_pet.route('/owners/<int:owner_id>/delete', methods=['POST'])
def delete_owner(owner_id):
    with closing(get_connection()) as conn:
        try:
            with conn:
                # Lock writes before checking, because the schema uses CASCADE.
                conn.execute('BEGIN IMMEDIATE')
                linked = conn.execute('SELECT 1 FROM Pet WHERE owner_id = ? LIMIT 1', (owner_id,)).fetchone()
                if linked:
                    flash('Cannot delete this owner while pets are linked to them.')
                else:
                    result = conn.execute('DELETE FROM Owner WHERE owner_id = ?', (owner_id,))
                    flash('Owner deleted successfully.' if result.rowcount else 'Owner not found.')
        except sqlite3.IntegrityError:
            flash('Cannot delete this owner because related records exist.')
    return redirect(url_for('owner_pet.owner_list'))


@owner_pet.route('/pets/<int:pet_id>/delete', methods=['POST'])
def delete_pet(pet_id):
    with closing(get_connection()) as conn:
        try:
            with conn:
                result = conn.execute('DELETE FROM Pet WHERE pet_id = ?', (pet_id,))
            flash('Pet deleted successfully.' if result.rowcount else 'Pet not found.')
        except sqlite3.IntegrityError:
            flash('Cannot delete this pet because appointment records are linked to it.')
    return redirect(url_for('owner_pet.pet_list'))


if __name__ == "__main__":
    app = Flask(__name__)
    app.secret_key = "petcare-local-development-only"
    app.register_blueprint(owner_pet)
    app.run(host="127.0.0.1", port=5001, debug=False)
