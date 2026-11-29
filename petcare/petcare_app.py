#!/usr/bin/env python
# coding: utf-8
"""
PetCare demo - Veterinarian Management (Member 2) and Medical Records
(Member 4) in one Flask application.

Run:
    python petcare_app.py
    open http://127.0.0.1:5000/

Routes:
    /                                  pets and their medical records
    /veterinarians                     veterinarian list
    /veterinarians/add                 add a veterinarian
    /veterinarians/edit/<vet_id>       edit a veterinarian
    /veterinarians/delete/<vet_id>     delete a veterinarian (POST)

medical_records.py must sit in the same folder: its Flask app, page shell,
CSS and database helpers are reused, so the medical pages exist only once.
The veterinarian pages are rebuilt here on top of the same shell, which is
what makes one navigation bar and one look for both modules.

Why the original veterinarian.py cannot be imported: it was exported from a
Jupyter notebook, so it starts with get_ipython(), uses Flask before importing
it, and points at D:\\Desktop\\5003\\... - none of that works in a plain .py.
"""

import sqlite3

from flask import flash, redirect, render_template_string, request, url_for

import medical_records as mr

app = mr.app
from owners_pets import owner_pet
from appointment import appointments_bp
app.register_blueprint(owner_pet)
app.register_blueprint(appointments_bp)

@app.after_request
def shared_navigation(response):
    if response.content_type.startswith("text/html"):
        from flask import request
        links = [("/owners", "Owners"), ("/pets", "Pets"), ("/veterinarians", "Veterinarians"), ("/appointments", "Appointments"), ("/", "Medical Records")]
        path = request.path
        active = next((href for href, _ in links[:-1] if path.startswith(href)), "/")
        nav = '<nav aria-label="Main navigation" style="display:flex;flex-wrap:wrap;gap:10px;margin:24px 0">' + ''.join(f'<a href="{href}" style="padding:10px 15px;border:1px solid #e4d9d0;border-radius:8px;text-decoration:none;color:{"white" if href == active else "#55785c"};background:{"#648b72" if href == active else "transparent"}">{label}</a>' for href, label in links) + '</nav>'
        html = response.get_data(as_text=True)
        html = html.replace('</header>', '</header>' + nav, 1)
        response.set_data(html)
    return response


# ---------------------------------------------------------------------------
# Shared shell: medical pages + veterinarian pages, one navigation bar
# ---------------------------------------------------------------------------

def navigation(active: str) -> str:
    entries = [
        ("medical", url_for("record_list"), "Medical Records"),
        ("vets", url_for("veterinarian_list"), "Veterinarians"),
    ]

    links = []
    for key, href, label in entries:
        css = "active" if key == active else ""
        links.append(f'<a class="{css}" href="{href}">{label}</a>')

    return '<nav class="main-nav">' + "".join(links) + "</nav>"


_original_page = mr.page


def page(title: str, body: str, active: str = "medical", **context) -> str:
    return _original_page(
        title,
        body,
        nav="",
        section_label="Clinic",
        **context,
    )


# The medical routes call medical_records.page(...) internally, so the merged
# shell is installed there as well - one navigation bar on every page.
mr.page = page


# ---------------------------------------------------------------------------
# Veterinarian templates
# ---------------------------------------------------------------------------

VET_LIST = """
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

            <input type="text" name="name"
                   placeholder="Search by veterinarian name"
                   value="{{ name }}">

            <select name="specialty">
                <option value="">All Specialties</option>

                {% for item in specialties %}
                    <option value="{{ item }}"
                        {% if item == selected_specialty %}selected{% endif %}>
                        {{ item }}
                    </option>
                {% endfor %}
            </select>

            <button class="search-button" type="submit">Search</button>

            <a class="show-all" href="{{ url_for('veterinarian_list') }}">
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
                        <th></th>
                    </tr>
                </thead>

                <tbody>
                    {% for doctor in doctors %}
                    <tr>
                        <td>
                            <div class="diagnosis-text">
                                {{ doctor["full_name"] }}
                            </div>
                            <div class="pet-meta">
                                ID {{ "%02d"|format(doctor["vet_id"]) }}
                            </div>
                        </td>

                        <td>
                            <span class="tag">{{ doctor["specialty"] }}</span>
                        </td>

                        <td>
                            {{ doctor["phone"] }}
                            <div class="pet-meta">
                                {{ doctor["email"] or "" }}
                            </div>
                        </td>

                        <td class="actions">
                            <a class="view-link"
                               href="{{ url_for('edit_veterinarian',
                                                vet_id=doctor['vet_id']) }}">
                                Edit
                            </a>

                            <form class="inline-form" method="post"
                                  action="{{ url_for('delete_veterinarian',
                                                     vet_id=doctor['vet_id']) }}"
                                  onsubmit="return confirm(
                                      'Delete this veterinarian?');">
                                <button class="button danger-button" type="submit">
                                    Delete
                                </button>
                            </form>
                        </td>
                    </tr>
                    {% else %}
                    <tr>
                        <td colspan="4" class="muted">
                            No veterinarians found.
                        </td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>
"""

VET_FORM = """
        <a class="back-link" href="{{ url_for('veterinarian_list') }}">
            ← Back to veterinarians
        </a>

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
                    <input id="full_name" type="text" name="full_name"
                           value="{{ doctor['full_name'] if doctor else '' }}"
                           required>
                </div>

                <div class="form-row">
                    <label for="specialty">Specialty *</label>
                    <input id="specialty" type="text" name="specialty"
                           value="{{ doctor['specialty'] if doctor else '' }}"
                           required>
                </div>

                <div class="form-row">
                    <label for="phone">Phone *</label>
                    <input id="phone" type="text" name="phone"
                           value="{{ doctor['phone'] if doctor else '' }}"
                           required>
                </div>

                <div class="form-row">
                    <label for="email">Email</label>
                    <input id="email" type="email" name="email"
                           value="{{ doctor['email']
                                    if doctor and doctor['email'] else '' }}">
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


# ---------------------------------------------------------------------------
# Veterinarian routes
# ---------------------------------------------------------------------------

@app.route("/veterinarians")
def veterinarian_list():
    name = request.args.get("name", "").strip()
    specialty = request.args.get("specialty", "").strip()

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

    connection = mr.get_connection()

    try:
        doctors = connection.execute(sql, parameters).fetchall()

        specialties = connection.execute("""
            SELECT DISTINCT specialty
            FROM Veterinarian
            ORDER BY specialty
        """).fetchall()
    finally:
        connection.close()

    return page(
        "Veterinarians",
        VET_LIST,
        "vets",
        doctors=doctors,
        specialties=[row["specialty"] for row in specialties],
        name=name,
        selected_specialty=specialty,
    )


@app.route("/veterinarians/add", methods=["GET", "POST"])
def add_veterinarian():
    doctor = None

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        specialty = request.form.get("specialty", "").strip()
        phone = request.form.get("phone", "").strip()
        email = request.form.get("email", "").strip() or None

        doctor = {
            "full_name": full_name,
            "specialty": specialty,
            "phone": phone,
            "email": email,
        }

        if not full_name or not specialty or not phone:
            flash("Full Name, Specialty, and Phone are required.", "error")
        else:
            connection = mr.get_connection()
            try:
                connection.execute("""
                    INSERT INTO Veterinarian
                        (full_name, specialty, phone, email)
                    VALUES (?, ?, ?, ?)
                """, (full_name, specialty, phone, email))
                connection.commit()
            finally:
                connection.close()

            flash("Veterinarian added successfully.")

            return redirect(url_for("veterinarian_list"))

    return page(
        "Add Veterinarian",
        VET_FORM,
        "vets",
        doctor=doctor,
        button_label="Add Veterinarian",
    )


@app.route("/veterinarians/edit/<int:vet_id>", methods=["GET", "POST"])
def edit_veterinarian(vet_id: int):
    connection = mr.get_connection()

    try:
        doctor = connection.execute("""
            SELECT vet_id, full_name, specialty, phone, email
            FROM Veterinarian
            WHERE vet_id = ?
        """, (vet_id,)).fetchone()

        if doctor is None:
            return page(
                "Veterinarian not found",
                """
                <div class="empty-box">
                    This veterinarian does not exist.
                    <br><a class="back-link"
                           href="{{ url_for('veterinarian_list') }}">
                        ← Back to veterinarians
                    </a>
                </div>
                """,
                "vets",
            ), 404

        if request.method == "POST":
            full_name = request.form.get("full_name", "").strip()
            specialty = request.form.get("specialty", "").strip()
            phone = request.form.get("phone", "").strip()
            email = request.form.get("email", "").strip() or None

            if not full_name or not specialty or not phone:
                flash("Full Name, Specialty, and Phone are required.", "error")
                doctor = {
                    "full_name": full_name,
                    "specialty": specialty,
                    "phone": phone,
                    "email": email,
                }
            else:
                connection.execute("""
                    UPDATE Veterinarian
                    SET full_name = ?, specialty = ?, phone = ?, email = ?
                    WHERE vet_id = ?
                """, (full_name, specialty, phone, email, vet_id))
                connection.commit()

                flash("Veterinarian updated successfully.")

                return redirect(url_for("veterinarian_list"))

    finally:
        connection.close()

    return page(
        "Edit Veterinarian",
        VET_FORM,
        "vets",
        doctor=doctor,
        button_label="Save Changes",
    )


@app.route("/veterinarians/delete/<int:vet_id>", methods=["POST"])
def delete_veterinarian(vet_id: int):
    connection = mr.get_connection()

    try:
        connection.execute(
            "DELETE FROM Veterinarian WHERE vet_id = ?", (vet_id,)
        )
        connection.commit()
        flash("Veterinarian deleted successfully.")

    except sqlite3.IntegrityError:
        connection.rollback()
        flash(
            "This veterinarian cannot be deleted because appointment "
            "records are linked to this veterinarian.",
            "error",
        )

    finally:
        connection.close()

    return redirect(url_for("veterinarian_list"))


# ---------------------------------------------------------------------------
# Start
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    print("PetCare demo — veterinarians + medical records")
    print("Database:", mr.DB_PATH, "| exists:", mr.DB_PATH.is_file())

    app.run(host="127.0.0.1", port=5000, debug=False, use_reloader=False)
