import os
import math
import functools
from datetime import date, datetime

import db
from flask import (
    Flask, render_template, abort, request, redirect,
    url_for, flash, session, g
)
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)

# Flask session security key
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev")

# Database location
app.config["DATABASE"] = os.path.join(
    app.instance_path, "salon.sqlite"
)

os.makedirs(app.instance_path, exist_ok=True)
db.init_app(app)


# ---------------------------------------------------------
# LOGIN AND ROLE HELPERS
# ---------------------------------------------------------

@app.before_request
def load_logged_in_user():
    user_id = session.get("user_id")

    if user_id is None:
        g.user = None
    else:
        g.user = db.get_db().execute(
            "SELECT * FROM users WHERE id = ?",
            (user_id,)
        ).fetchone()

        if g.user is None:
            session.clear()


def login_required(view):
    @functools.wraps(view)
    def wrapped_view(**kwargs):
        if g.user is None:
            flash("Please log in to access that page.")
            return redirect(url_for("login"))

        return view(**kwargs)

    return wrapped_view


def staff_required(view):
    @functools.wraps(view)
    def wrapped_view(**kwargs):
        if g.user is None:
            flash("Please log in first.")
            return redirect(url_for("login"))

        if g.user["role"] != "staff":
            abort(403)

        return view(**kwargs)

    return wrapped_view


# ---------------------------------------------------------
# REGISTRATION
# ---------------------------------------------------------

@app.route("/register", methods=["GET", "POST"])
def register():

    if g.user is not None:
        return redirect(url_for("home"))

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        error = None

        if not username:
            error = "Username is required."

        elif len(username) > 50:
            error = "Username must be 50 characters or fewer."

        elif not password:
            error = "Password is required."

        elif len(password) < 8:
            error = "Password must be at least 8 characters long."

        if error is None:

            database = db.get_db()

            existing_user = database.execute(
                "SELECT id FROM users WHERE username = ?",
                (username,)
            ).fetchone()

            if existing_user is not None:

                error = "That username is already registered."

            else:

                database.execute(
                    """
                    INSERT INTO users
                        (username, password_hash, role)
                    VALUES (?, ?, 'client')
                    """,
                    (
                        username,
                        generate_password_hash(password)
                    )
                )

                database.commit()

                flash(
                    "Registration successful. You can now log in."
                )

                return redirect(url_for("login"))

        flash(error)

    return render_template("register.html")


# ---------------------------------------------------------
# LOGIN
# ---------------------------------------------------------

@app.route("/login", methods=["GET", "POST"])
def login():

    if g.user is not None:
        return redirect(url_for("home"))

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        user = db.get_db().execute(
            "SELECT * FROM users WHERE username = ?",
            (username,)
        ).fetchone()

        error = None

        if user is None or not check_password_hash(
            user["password_hash"], password
        ):
            error = "Incorrect username or password."

        if error is None:

            session.clear()
            session["user_id"] = user["id"]

            flash("You are now logged in.")

            return redirect(url_for("home"))

        flash(error)

    return render_template("login.html")


# ---------------------------------------------------------
# LOGOUT
# ---------------------------------------------------------

@app.route("/logout")
@login_required
def logout():

    session.clear()

    flash("You have been logged out.")

    return redirect(url_for("home"))


# ---------------------------------------------------------
# SERVICE VALIDATION
# ---------------------------------------------------------

def validate_service(form, service_id=None):

    errors = []

    name = form.get("name", "").strip()
    duration = form.get("duration_minutes", type=int)
    price = form.get("price", type=float)

    if not name:
        errors.append("Service name is required.")

    elif len(name) > 100:
        errors.append("Service name cannot exceed 100 characters.")

    if name:

        existing = db.get_db().execute(
            """
            SELECT id FROM services
            WHERE LOWER(name) = LOWER(?)
            AND id != COALESCE(?, -1)
            """,
            (name, service_id)
        ).fetchone()

        if existing:
            errors.append(
                "A service with this name already exists."
            )

    if duration is None:
        errors.append("Enter a valid duration in minutes.")

    elif duration < 15 or duration > 240:
        errors.append(
            "Duration must be between 15 and 240 minutes."
        )

    if price is None or not math.isfinite(price):
        errors.append("Enter a valid service price.")

    elif price <= 0:
        errors.append("Price must be greater than $0.")

    return errors


# ---------------------------------------------------------
# HOME PAGE
# ---------------------------------------------------------

@app.route("/")
def home():

    services = db.get_db().execute(
        """
        SELECT id, name, duration_minutes, price_cents
        FROM services
        WHERE active = 1
        ORDER BY name
        """
    ).fetchall()

    return render_template(
        "index.html",
        services=services
    )


# ---------------------------------------------------------
# SERVICES LIST
# ---------------------------------------------------------

@app.route("/services")
def services():

    service_rows = db.get_db().execute(
        """
        SELECT id, name, duration_minutes, price_cents
        FROM services
        WHERE active = 1
        ORDER BY name
        """
    ).fetchall()

    return render_template(
        "services.html",
        services=service_rows
    )


# ---------------------------------------------------------
# SERVICE DETAILS
# ---------------------------------------------------------

@app.route("/services/<int:service_id>")
def service_detail(service_id):

    service = db.get_db().execute(
        """
        SELECT *
        FROM services
        WHERE id = ? AND active = 1
        """,
        (service_id,)
    ).fetchone()

    if service is None:
        abort(404)

    return render_template(
        "service-detail.html",
        service=service
    )


# ---------------------------------------------------------
# BOOK APPOINTMENT
# LOGIN REQUIRED
# ---------------------------------------------------------

@app.route("/book", methods=["GET", "POST"])
@login_required
def book():

    database = db.get_db()

    service_rows = database.execute(
        """
        SELECT id, name, duration_minutes, price_cents
        FROM services
        WHERE active = 1
        ORDER BY name
        """
    ).fetchall()

    errors = []
    service_id = ""
    appointment_date = ""
    appointment_time = ""
    client_name = g.user["username"]

    if request.method == "POST":

        service_id = request.form.get(
            "service_id", ""
        ).strip()

        appointment_date = request.form.get(
            "date", ""
        ).strip()

        appointment_time = request.form.get(
            "time", ""
        ).strip()

        client_name = request.form.get(
            "client_name", ""
        ).strip()

        service = None

        try:
            service = database.execute(
                """
                SELECT id FROM services
                WHERE id = ? AND active = 1
                """,
                (int(service_id),)
            ).fetchone()

        except (ValueError, TypeError):
            pass

        if service is None:
            errors.append("Please select a valid service.")

        try:
            selected_date = date.fromisoformat(
                appointment_date
            )

            if selected_date < date.today():
                errors.append(
                    "Appointment date cannot be in the past."
                )

        except ValueError:
            errors.append("Please enter a valid appointment date.")

        try:
            selected_time = datetime.strptime(
                appointment_time, "%H:%M"
            ).time()

            opening_time = datetime.strptime(
                "09:00", "%H:%M"
            ).time()

            closing_time = datetime.strptime(
                "17:30", "%H:%M"
            ).time()

            if not (
                opening_time <= selected_time <= closing_time
            ):
                errors.append(
                    "Appointment time must be between "
                    "09:00 AM and 05:30 PM."
                )

        except ValueError:
            errors.append("Please select a valid appointment time.")

        if not client_name:
            errors.append("Your name is required.")

        elif len(client_name) > 100:
            errors.append(
                "Your name cannot exceed 100 characters."
            )

        if not errors:

            database.execute(
                """
                INSERT INTO appointments
                    (user_id, service_id, client_name,
                     date, time, status)
                VALUES (?, ?, ?, ?, ?, 'pending')
                """,
                (
                    g.user["id"],
                    int(service_id),
                    client_name,
                    appointment_date,
                    appointment_time
                )
            )

            database.commit()

            flash(
                "Your appointment request was submitted successfully!"
            )

            return redirect(url_for("appointments"))

    return render_template(
        "book.html",
        services=service_rows,
        errors=errors,
        service_id=service_id,
        appointment_date=appointment_date,
        appointment_time=appointment_time,
        client_name=client_name
    )


# ---------------------------------------------------------
# STAFF CALENDAR
# STAFF ONLY
# ---------------------------------------------------------

@app.route("/calendar")
@login_required
@staff_required
def calendar():

    appointment_rows = db.get_db().execute(
        """
        SELECT
            appointments.id,
            appointments.client_name,
            appointments.date,
            appointments.time,
            appointments.status,
            services.name AS service_name

        FROM appointments

        JOIN services
        ON appointments.service_id = services.id

        ORDER BY appointments.date, appointments.time
        """
    ).fetchall()

    return render_template(
        "calendar.html",
        appointments=appointment_rows
    )


# ---------------------------------------------------------
# CUSTOMER APPOINTMENTS
# CLIENTS SEE THEIR OWN APPOINTMENTS
# STAFF CAN SEE ALL APPOINTMENTS
# ---------------------------------------------------------

@app.route("/appointments")
@login_required
def appointments():

    database = db.get_db()

    if g.user["role"] == "staff":

        appointment_rows = database.execute(
            """
            SELECT
                appointments.id,
                appointments.client_name,
                appointments.date,
                appointments.time,
                appointments.status,
                services.name AS service

            FROM appointments

            JOIN services
            ON appointments.service_id = services.id

            ORDER BY appointments.date DESC
            """
        ).fetchall()

    else:

        appointment_rows = database.execute(
            """
            SELECT
                appointments.id,
                appointments.client_name,
                appointments.date,
                appointments.time,
                appointments.status,
                services.name AS service

            FROM appointments

            JOIN services
            ON appointments.service_id = services.id

            WHERE appointments.user_id = ?

            ORDER BY appointments.date DESC
            """,
            (g.user["id"],)
        ).fetchall()

    return render_template(
        "appointments.html",
        appointments=appointment_rows
    )


# ---------------------------------------------------------
# SERVICES ADMIN
# STAFF ONLY
# ---------------------------------------------------------

@app.route("/services-admin")
@login_required
@staff_required
def services_admin():

    service_rows = db.get_db().execute(
        """
        SELECT *
        FROM services
        ORDER BY id
        """
    ).fetchall()

    return render_template(
        "services-admin.html",
        services=service_rows
    )


# ---------------------------------------------------------
# CREATE NEW SERVICE
# STAFF ONLY
# ---------------------------------------------------------

@app.route("/admin/services/new", methods=["GET", "POST"])
@login_required
@staff_required
def new_service():

    if request.method == "POST":

        errors = validate_service(request.form)

        name = request.form.get(
            "name", ""
        ).strip()

        duration = request.form.get(
            "duration_minutes", ""
        ).strip()

        price = request.form.get(
            "price", ""
        ).strip()

        if errors:

            return render_template(
                "new-service.html",
                errors=errors,
                name=name,
                duration=duration,
                price=price
            )

        price_cents = round(float(price) * 100)

        database = db.get_db()

        database.execute(
            """
            INSERT INTO services
                (name, duration_minutes, price_cents, active)
            VALUES (?, ?, ?, 1)
            """,
            (
                name,
                int(duration),
                price_cents
            )
        )

        database.commit()

        flash("Service added successfully!")

        return redirect(url_for("services_admin"))

    return render_template(
        "new-service.html",
        errors=[],
        name="",
        duration="",
        price=""
    )


# ---------------------------------------------------------
# EDIT SERVICE
# STAFF ONLY
# ---------------------------------------------------------

@app.route(
    "/services/<int:service_id>/edit",
    methods=["GET", "POST"]
)
@login_required
@staff_required
def edit_service(service_id):

    database = db.get_db()

    service = database.execute(
        """
        SELECT *
        FROM services
        WHERE id = ?
        """,
        (service_id,)
    ).fetchone()

    if service is None:
        abort(404)

    if request.method == "POST":

        errors = validate_service(
            request.form,
            service_id
        )

        name = request.form.get(
            "name", ""
        ).strip()

        duration = request.form.get(
            "duration_minutes", ""
        ).strip()

        price = request.form.get(
            "price", ""
        ).strip()

        if errors:

            return render_template(
                "edit-service.html",
                service=service,
                errors=errors,
                name=name,
                duration=duration,
                price=price
            )

        database.execute(
            """
            UPDATE services
            SET name = ?,
                duration_minutes = ?,
                price_cents = ?
            WHERE id = ?
            """,
            (
                name,
                int(duration),
                round(float(price) * 100),
                service_id
            )
        )

        database.commit()

        flash("Service updated successfully!")

        return redirect(url_for("services_admin"))

    return render_template(
        "edit-service.html",
        service=service,
        errors=[],
        name=service["name"],
        duration=service["duration_minutes"],
        price=service["price_cents"] / 100
    )


# ---------------------------------------------------------
# DELETE SERVICE
# STAFF ONLY
# POST ONLY
# ---------------------------------------------------------

@app.route(
    "/services/<int:service_id>/delete",
    methods=["POST"]
)
@login_required
@staff_required
def delete_service(service_id):

    database = db.get_db()

    service = database.execute(
        """
        SELECT id, name
        FROM services
        WHERE id = ?
        """,
        (service_id,)
    ).fetchone()

    if service is None:
        abort(404)

    appointment = database.execute(
        """
        SELECT id
        FROM appointments
        WHERE service_id = ?
        LIMIT 1
        """,
        (service_id,)
    ).fetchone()

    if appointment:

        database.execute(
            """
            UPDATE services
            SET active = 0
            WHERE id = ?
            """,
            (service_id,)
        )

        flash(
            "Service marked unavailable because it has appointment records."
        )

    else:

        database.execute(
            """
            DELETE FROM services
            WHERE id = ?
            """,
            (service_id,)
        )

        flash("Service deleted successfully!")

    database.commit()

    return redirect(url_for("services_admin"))


# ---------------------------------------------------------
# APPOINTMENT STATUS WORKFLOW
# ---------------------------------------------------------

ALLOWED_STATUS_MOVES = {
    "pending": ["confirmed", "canceled"],
    "confirmed": ["completed", "canceled"],
    "completed": [],
    "canceled": []
}


# ---------------------------------------------------------
# UPDATE APPOINTMENT STATUS
# STAFF ONLY
# ---------------------------------------------------------

@app.route(
    "/appointments/<int:appointment_id>/status",
    methods=["POST"]
)
@login_required
@staff_required
def update_appointment_status(appointment_id):

    database = db.get_db()

    appointment = database.execute(
        """
        SELECT id, status
        FROM appointments
        WHERE id = ?
        """,
        (appointment_id,)
    ).fetchone()

    if appointment is None:
        abort(404)

    new_status = request.form.get(
        "new_status", ""
    ).strip().lower()

    current_status = appointment["status"].lower()

    allowed_moves = ALLOWED_STATUS_MOVES.get(
        current_status, []
    )

    if new_status not in allowed_moves:

        flash(
            "Invalid status change. The appointment status was not changed."
        )

        return redirect(url_for("calendar"))

    database.execute(
        """
        UPDATE appointments
        SET status = ?
        WHERE id = ?
        """,
        (new_status, appointment_id)
    )

    database.commit()

    flash(
        f"Appointment status changed to {new_status} successfully!"
    )

    return redirect(url_for("calendar"))


# ---------------------------------------------------------
# ERROR PAGES
# ---------------------------------------------------------

@app.errorhandler(403)
def forbidden(error):
    return render_template("403.html"), 403


@app.errorhandler(404)
def page_not_found(error):
    return render_template("404.html"), 404


# ---------------------------------------------------------
# RUN FLASK APPLICATION
# ---------------------------------------------------------

if __name__ == "__main__":
    app.run(debug=True)