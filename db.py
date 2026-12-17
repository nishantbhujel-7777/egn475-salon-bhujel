import sqlite3

import click
from flask import current_app, g
from werkzeug.security import generate_password_hash


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(
            current_app.config["DATABASE"]
        )

        g.db.row_factory = sqlite3.Row

        # Enable foreign key support
        g.db.execute("PRAGMA foreign_keys = ON")

    return g.db


def close_db(e=None):
    database = g.pop("db", None)

    if database is not None:
        database.close()


def init_db():
    database = get_db()

    # Create database tables
    with current_app.open_resource("schema.sql") as file:
        database.executescript(file.read().decode("utf8"))

    # Create the staff account
    database.execute(
        """
        INSERT INTO users (username, password_hash, role)
        VALUES (?, ?, 'staff')
        """,
        (
            "staff",
            generate_password_hash("SalonStaff123!")
        )
    )

    # Add sample salon services
    database.executemany(
        """
        INSERT INTO services
            (name, duration_minutes, price_cents, active)
        VALUES (?, ?, ?, 1)
        """,
        [
            ("Haircut", 30, 2500),
            ("Hair Coloring", 120, 8500),
            ("Manicure", 40, 3000),
            ("Women's Haircut", 45, 4500),
        ]
    )

    database.commit()


@click.command("init-db")
def init_db_command():
    init_db()

    click.echo("Initialized the database.")
    click.echo("Staff username: staff")
    click.echo("Staff password: SalonStaff123!")


def init_app(app):
    app.teardown_appcontext(close_db)
    app.cli.add_command(init_db_command)