# Multilingual Digital Literacy Website

End-to-end Flask website for multilingual digital literacy content, courses, modules, quizzes, certificates, dashboard progress charts, contact/about pages, and an admin panel.

## Tech Stack

- Frontend: HTML, CSS, JavaScript
- Backend: Python Flask
- Database: MySQL in production, SQLite fallback for quick local testing

## Run Locally

```bash
pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000`.

Default admin login:

- Email: `admin@example.com`
- Password: `admin123`

## MySQL Setup

Create a database:

```sql
SOURCE schema.sql;
```

Set environment variables before running:

```bash
set SECRET_KEY=change-this-secret
set DATABASE_URL=mysql+pymysql://root:password@localhost/digital_literacy
python app.py
```

On PowerShell:

```powershell
$env:SECRET_KEY="change-this-secret"
$env:DATABASE_URL="mysql+pymysql://root:password@localhost/digital_literacy"
python app.py
```
