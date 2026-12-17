
import pytest

from app import app as flask_app
from db import init_db, get_db
from werkzeug.security import generate_password_hash


@pytest.fixture
def app(tmp_path):

    # Configure a separate temporary database
    flask_app.config.update(
        TESTING=True,
        DATABASE=str(tmp_path / "test.sqlite"),
        SECRET_KEY="test-secret-key"
    )

    # Create fresh database tables
    with flask_app.app_context():

        init_db()

        database = get_db()

        # Create a client test account
        database.execute(
            """
            INSERT INTO users (username, password_hash, role)
            VALUES (?, ?, 'client')
            """,
            (
                "client1",
                generate_password_hash("ClientPass123!")
            )
        )

        database.commit()

    yield flask_app


@pytest.fixture
def client(app):
    return app.test_client()


def login(client, username="client1", password="ClientPass123!"):

    return client.post(
        "/login",
        data={
            "username": username,
            "password": password
        },
        follow_redirects=True
    )


@pytest.fixture
def staff_login(client):

    login(
        client,
        username="staff",
        password="SalonStaff123!"
    )

    return client


@pytest.fixture
def client_login(client):

    login(client)

    return client
