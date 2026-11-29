#!/usr/bin/env python
# coding: utf-8

# In[1]:


get_ipython().run_line_magic('pip', 'install flask')


# In[3]:


from pathlib import Path

DB_PATH = Path(
    r"D:\Desktop\5003\project\pet-care-management\pet-care-management\database\clinic.db"
)

print("position：", DB_PATH)
print("exiting：", DB_PATH.is_file())

if not DB_PATH.is_file():
    raise FileNotFoundError("check")


# In[4]:


import sqlite3

conn = sqlite3.connect(DB_PATH)
conn.execute("PRAGMA foreign_keys = ON")

print("success")


# In[6]:


doctors = conn.execute("""
SELECT vet_id, full_name, specialty, phone, email
FROM Veterinarian
ORDER BY vet_id
""").fetchall()

for doctor in doctors:
    print(doctor)

print("doctor number：", len(doctors))


# In[7]:


conn.close()


# In[10]:


import sqlite3

app = Flask(__name__) 


# In[ ]:


from flask import (
    Flask,
    request,
    redirect,
    url_for,
    render_template_string,
    flash
)

app.secret_key = "petcare-veterinarian-secret-key"


def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


PAGE_START = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Veterinarian Management</title>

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
        }

        .primary-button:hover {
            background: #4f735b;
        }

        .danger-button {
            background: #fff8f6;
            border: 1px solid #efd6d1;
            color: #b45e56;
        }

        .danger-button:hover {
            background: #fce8e5;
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
        select {
            min-height: 40px;
            padding: 8px 11px;
            border: 1px solid #e3d8cf;
            border-radius: 8px;
            background: white;
            color: #443c38;
            font-size: 14px;
        }

        input[type="text"] {
            width: 280px;
        }

        input[type="email"] {
            width: 320px;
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
            min-width: 820px;
            border-collapse: collapse;
        }

        th,
        td {
            padding: 13px 16px;
            border-bottom: 1px solid #f0e6df;
            text-align: left;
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

        .doctor-name {
            color: #4b423e;
            font-weight: bold;
        }

        .doctor-id {
            margin-top: 3px;
            color: #9b9088;
            font-size: 12px;
        }

        .specialty-tag {
            display: inline-block;
            padding: 6px 11px;
            border-radius: 20px;
            background: #f3eee7;
            color: #705d4e;
            font-size: 13px;
        }

        .contact-email {
            margin-top: 3px;
            color: #948981;
            font-size: 12px;
        }

        .actions {
            white-space: nowrap;
        }

        .edit-link {
            display: inline-block;
            margin-right: 8px;
            padding: 7px 11px;
            border: 1px solid #e4d9d0;
            border-radius: 7px;
            color: #55785c;
            font-size: 13px;
            text-decoration: none;
        }

        .inline-form {
            display: inline;
        }

        .form-card {
            max-width: 620px;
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

        .form-row input {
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

            input[type="text"] {
                width: 100%;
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
                    <span class="clinic-label">/ Clinic dashboard</span>
                </div>
            </div>

            <div class="user-circle">JD</div>
        </header>

        {% with messages = get_flashed_messages() %}
            {% for message in messages %}
                <div class="message">{{ message }}</div>
            {% endfor %}
        {% endwith %}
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


LIST_PAGE = """
        <section class="heading">
            <div>
                <div class="eyebrow">CLINIC DIRECTORY</div>
                <h1>Veterinarian Management</h1>
                <p class="subtitle">
                    Manage your veterinary team and specialties.
                </p>
            </div>

            <a class="button primary-button"
               href="{{ url_for('add_veterinarian') }}">
                + Add Veterinarian
            </a>
        </section>

        <form class="filter-box" method="get"
              action="{{ url_for('veterinarian_list') }}">

            <input
                type="text"
                name="name"
                placeholder="Search by veterinarian name"
                value="{{ name }}"
            >

            <select name="specialty">
                <option value="">All Specialties</option>

                {% for item in specialties %}
                    <option value="{{ item }}"
                        {% if item == selected_specialty %}
                            selected
                        {% endif %}
                    >
                        {{ item }}
                    </option>
                {% endfor %}
            </select>

            <button class="search-button" type="submit">
                Search
            </button>

            <a class="show-all"
               href="{{ url_for('veterinarian_list') }}">
                Show All
            </a>
        </form>

        <div class="summary">
            <strong>
                Veterinarians
                <small>{{ doctors|length }} result(s)</small>
            </strong>

            <small>Manage your clinic team</small>
        </div>

        <div class="table-wrapper">
            <table>
                <thead>
                    <tr>
                        <th>Veterinarian</th>
                        <th>Specialty</th>
                        <th>Phone and Email</th>
                        <th>Actions</th>
                    </tr>
                </thead>

                <tbody>
                    {% for doctor in doctors %}
                    <tr>
                        <td>
                            <div class="doctor-name">
                                {{ doctor["full_name"] }}
                            </div>
                            <div class="doctor-id">
                                ID {{ "%02d"|format(doctor["vet_id"]) }}
                            </div>
                        </td>

                        <td>
                            <span class="specialty-tag">
                                {{ doctor["specialty"] }}
                            </span>
                        </td>

                        <td>
                            {{ doctor["phone"] }}
                            <div class="contact-email">
                                {{ doctor["email"] or "" }}
                            </div>
                        </td>

                        <td class="actions">
                            <a class="edit-link"
                               href="{{ url_for(
                                   'edit_veterinarian',
                                   vet_id=doctor['vet_id']
                               ) }}">
                                Edit
                            </a>

                            <form class="inline-form"
                                  method="post"
                                  action="{{ url_for(
                                      'delete_veterinarian',
                                      vet_id=doctor['vet_id']
                                  ) }}"
                                  onsubmit="return confirm(
                                      'Delete this veterinarian?'
                                  );">
                                <button class="button danger-button"
                                        type="submit">
                                    Delete
                                </button>
                            </form>
                        </td>
                    </tr>
                    {% else %}
                    <tr>
                        <td colspan="4">
                            No veterinarians found.
                        </td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
"""


FORM_PAGE = """
        <section class="heading">
            <div>
                <div class="eyebrow">CLINIC DIRECTORY</div>
                <h1>{{ page_title }}</h1>
                <p class="subtitle">
                    Enter the veterinarian information below.
                </p>
            </div>
        </section>

        <div class="form-card">
            <form method="post">
                <div class="form-row">
                    <label for="full_name">Full Name *</label>
                    <input
                        id="full_name"
                        type="text"
                        name="full_name"
                        value="{{ doctor['full_name'] if doctor else '' }}"
                        required
                    >
                </div>

                <div class="form-row">
                    <label for="specialty">Specialty *</label>
                    <input
                        id="specialty"
                        type="text"
                        name="specialty"
                        value="{{ doctor['specialty'] if doctor else '' }}"
                        required
                    >
                </div>

                <div class="form-row">
                    <label for="phone">Phone *</label>
                    <input
                        id="phone"
                        type="text"
                        name="phone"
                        value="{{ doctor['phone'] if doctor else '' }}"
                        required
                    >
                </div>

                <div class="form-row">
                    <label for="email">Email</label>
                    <input
                        id="email"
                        type="email"
                        name="email"
                        value="{{
                            doctor['email']
                            if doctor and doctor['email']
                            else ''
                        }}"
                    >
                </div>

                <div class="form-actions">
                    <button class="button primary-button" type="submit">
                        {{ button_label }}
                    </button>

                    <a class="cancel-link"
                       href="{{ url_for('veterinarian_list') }}">
                        Cancel
                    </a>
                </div>
            </form>
        </div>
"""


@app.route("/")
def veterinarian_list():
    name = request.args.get("name", "").strip()
    specialty = request.args.get("specialty", "").strip()

    connection = get_connection()

    try:
        sql = """
            SELECT vet_id, full_name, specialty, phone, email
            FROM Veterinarian
            WHERE 1 = 1
        """

        parameters = []

        if name:
            sql += " AND full_name LIKE ?"
            parameters.append(f"%{name}%")

        if specialty:
            sql += " AND specialty = ?"
            parameters.append(specialty)

        sql += " ORDER BY vet_id"

        doctors = connection.execute(sql, parameters).fetchall()

        specialties = connection.execute("""
            SELECT DISTINCT specialty
            FROM Veterinarian
            ORDER BY specialty
        """).fetchall()

    finally:
        connection.close()

    return render_template_string(
        PAGE_START + LIST_PAGE + PAGE_END,
        doctors=doctors,
        specialties=[row["specialty"] for row in specialties],
        name=name,
        selected_specialty=specialty
    )


@app.route("/add", methods=["GET", "POST"])
def add_veterinarian():
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        specialty = request.form.get("specialty", "").strip()
        phone = request.form.get("phone", "").strip()
        email = request.form.get("email", "").strip() or None

        if not full_name or not specialty or not phone:
            flash("Full Name, Specialty, and Phone are required.")

            return render_template_string(
                PAGE_START + FORM_PAGE + PAGE_END,
                page_title="Add Veterinarian",
                button_label="Add Veterinarian",
                doctor={
                    "full_name": full_name,
                    "specialty": specialty,
                    "phone": phone,
                    "email": email
                }
            )

        connection = get_connection()

        try:
            connection.execute("""
                INSERT INTO Veterinarian
                    (full_name, specialty, phone, email)
                VALUES (?, ?, ?, ?)
            """, (
                full_name,
                specialty,
                phone,
                email
            ))

            connection.commit()
            flash("Veterinarian added successfully.")

        finally:
            connection.close()

        return redirect(url_for("veterinarian_list"))

    return render_template_string(
        PAGE_START + FORM_PAGE + PAGE_END,
        page_title="Add Veterinarian",
        button_label="Add Veterinarian",
        doctor=None
    )


@app.route("/edit/<int:vet_id>", methods=["GET", "POST"])
def edit_veterinarian(vet_id):
    connection = get_connection()

    try:
        doctor = connection.execute("""
            SELECT vet_id, full_name, specialty, phone, email
            FROM Veterinarian
            WHERE vet_id = ?
        """, (vet_id,)).fetchone()

        if doctor is None:
            return "Veterinarian not found.", 404

        if request.method == "POST":
            full_name = request.form.get("full_name", "").strip()
            specialty = request.form.get("specialty", "").strip()
            phone = request.form.get("phone", "").strip()
            email = request.form.get("email", "").strip() or None

            if not full_name or not specialty or not phone:
                flash("Full Name, Specialty, and Phone are required.")

                form_doctor = {
                    "full_name": full_name,
                    "specialty": specialty,
                    "phone": phone,
                    "email": email
                }

                return render_template_string(
                    PAGE_START + FORM_PAGE + PAGE_END,
                    page_title="Edit Veterinarian",
                    button_label="Save Changes",
                    doctor=form_doctor
                )

            connection.execute("""
                UPDATE Veterinarian
                SET full_name = ?,
                    specialty = ?,
                    phone = ?,
                    email = ?
                WHERE vet_id = ?
            """, (
                full_name,
                specialty,
                phone,
                email,
                vet_id
            ))

            connection.commit()
            flash("Veterinarian updated successfully.")

            return redirect(url_for("veterinarian_list"))

    finally:
        connection.close()

    return render_template_string(
        PAGE_START + FORM_PAGE + PAGE_END,
        page_title="Edit Veterinarian",
        button_label="Save Changes",
        doctor=doctor
    )


@app.route("/delete/<int:vet_id>", methods=["POST"])
def delete_veterinarian(vet_id):
    connection = get_connection()

    try:
        connection.execute(
            "DELETE FROM Veterinarian WHERE vet_id = ?",
            (vet_id,)
        )

        connection.commit()
        flash("Veterinarian deleted successfully.")

    except sqlite3.IntegrityError:
        connection.rollback()
        flash(
            "This veterinarian cannot be deleted because "
            "appointment records are linked to this veterinarian."
        )

    finally:
        connection.close()

    return redirect(url_for("veterinarian_list"))


app.run(
    host="127.0.0.1",
    port=5000,
    debug=False,
    use_reloader=False
)


# In[ ]:




