# Bella Vista Salon – Appointment Booker

A web-based salon appointment booking application built using Python, Flask, SQLite, HTML, and Pico CSS.

## Live Website

https://nis7777.pythonanywhere.com

## GitHub Repository

https://github.com/nishantbhujel-7777/egn475-salon-bhujel

## Project Option

**Option B – Appointment Booker**

### Target Users
- Salon clients who want to book appointments online.
- Salon staff who manage salon services and appointments.

## Features

- Client registration and login.
- Staff login with role-based access.
- Secure password hashing.
- View available salon services.
- Book salon appointments.
- View personal appointments.
- Staff appointment calendar.
- Confirm and cancel appointments.
- Manage salon services.
- Input validation and error handling.

## Screenshots

Add these screenshots to this section:

1. Salon Services page.
2. Appointment Booking form.
3. My Appointments page.
4. Staff Calendar showing confirmed appointments.

## How to Run Locally

### 1. Clone the repository

```bash
git clone https://github.com/nishantbhujel-7777/egn475-salon-bhujel.git
cd egn475-salon-bhujel
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

### 3. Activate the environment on Windows

```powershell
.\.venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Initialize the database

```bash
flask --app app init-db
```

### 6. Run the application

```bash
flask --app app run
```

Open http://127.0.0.1:5000 in your browser.

## Demo Accounts

### Staff Account
- Username: staff
- Password: SalonStaff123!

### Client Account
Register a new client account using the registration page.

These are test credentials only.

## Use of GitHub Copilot

GitHub Copilot was used for code suggestions, debugging assistance, test development, and documentation. Suggested changes were reviewed and tested before being used.

## Known Limitations and Future Improvements

- Automatic appointment availability checking could be improved.
- Email appointment confirmations are not implemented.
- Password reset functionality could be added.
- More mobile interface improvements could be made.
- Additional automated tests and security improvements could be added.