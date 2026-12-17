
from datetime import date, timedelta

from db import get_db


# ---------------------------------------------------------
# HAPPY-PATH TESTS
# ---------------------------------------------------------

def test_home_page_loads(client):
    response = client.get("/")

    assert response.status_code == 200


def test_services_page_loads(client):
    response = client.get("/services")

    assert response.status_code == 200
    assert b"Haircut" in response.data


def test_client_can_book_appointment(client_login):
    future_date = (date.today() + timedelta(days=7)).isoformat()

    response = client_login.post(
        "/book",
        data={
            "service_id": "1",
            "date": future_date,
            "time": "10:30",
            "client_name": "Test Client"
        }
    )

    assert response.status_code == 302
    assert response.headers["Location"].endswith("/appointments")


def test_booking_is_saved_in_database(app, client_login):
    future_date = (date.today() + timedelta(days=7)).isoformat()

    client_login.post(
        "/book",
        data={
            "service_id": "1",
            "date": future_date,
            "time": "11:00",
            "client_name": "Test Client"
        }
    )

    with app.app_context():
        database = get_db()

        appointment = database.execute(
            """
            SELECT * FROM appointments
            WHERE client_name = ?
            """,
            ("Test Client",)
        ).fetchone()

        assert appointment is not None
        assert appointment["status"] == "pending"


def test_staff_can_open_calendar(staff_login):
    response = staff_login.get("/calendar")

    assert response.status_code == 200


# ---------------------------------------------------------
# EDGE CASE TESTS WRITTEN BY ME
# ---------------------------------------------------------

# EDGE CASE (mine): Spaces-only names should not be accepted.
def test_blank_client_name_rejected(client_login):

    future_date = (date.today() + timedelta(days=7)).isoformat()

    response = client_login.post(
        "/book",
        data={
            "service_id": "1",
            "date": future_date,
            "time": "10:30",
            "client_name": "   "
        }
    )

    assert response.status_code == 200
    assert b"Your name is required." in response.data


# EDGE CASE (mine): Past appointment dates must be rejected.
def test_past_appointment_date_rejected(client_login):

    past_date = (date.today() - timedelta(days=1)).isoformat()

    response = client_login.post(
        "/book",
        data={
            "service_id": "1",
            "date": past_date,
            "time": "10:30",
            "client_name": "Test Client"
        }
    )

    assert response.status_code == 200
    assert b"Appointment date cannot be in the past." in response.data


# EDGE CASE (mine): A client must not access the staff calendar.
def test_client_cannot_access_staff_calendar(client_login):

    response = client_login.get("/calendar")

    assert response.status_code == 403


# EDGE CASE (mine): A pending appointment cannot skip directly to completed.
def test_invalid_appointment_status_change(app, staff_login):

    with app.app_context():
        database = get_db()

        client = database.execute(
            "SELECT id FROM users WHERE username = ?",
            ("client1",)
        ).fetchone()

        database.execute(
            """
            INSERT INTO appointments
                (user_id, service_id, client_name, date, time, status)
            VALUES (?, 1, ?, ?, ?, 'pending')
            """,
            (
                client["id"],
                "Test Client",
                (date.today() + timedelta(days=7)).isoformat(),
                "12:00"
            )
        )

        database.commit()

        appointment = database.execute(
            "SELECT id FROM appointments WHERE client_name = ?",
            ("Test Client",)
        ).fetchone()

        appointment_id = appointment["id"]

    response = staff_login.post(
        f"/appointments/{appointment_id}/status",
        data={"new_status": "completed"}
    )

    assert response.status_code == 302

    with app.app_context():
        database = get_db()

        appointment = database.execute(
            "SELECT status FROM appointments WHERE id = ?",
            (appointment_id,)
        ).fetchone()

        assert appointment["status"] == "pending"


# EDGE CASE (mine): Logged-out visitors cannot submit bookings.
def test_logged_out_user_cannot_book(client):

    response = client.post(
        "/book",
        data={
            "service_id": "1",
            "date": (date.today() + timedelta(days=7)).isoformat(),
            "time": "10:30",
            "client_name": "Test Client"
        }
    )

    assert response.status_code == 302
    assert "/login" in response.headers["Location"]
