# SwiftBook ERP

A free, lightweight accounting / ERP web application built with **Flask**. SwiftBook
helps small businesses manage customers, suppliers, inventory, sales invoices, sales
returns, purchases, and payments from a single dashboard.

## Features

- **Dashboard** with live stats (sales, payments received, outstanding balance, returns, low stock).
- **Customers** — full CRUD with sales history.
- **Suppliers** — full CRUD with purchase history.
- **Items / Inventory** — CRUD with stock tracking and low-stock alerts.
- **Sales Invoices** — multi-line invoices with automatic tax/total calculation; stock auto-deducted.
- **Sales Returns** — return part or all of an invoice; validated against returnable quantity; stock restored automatically.
- **Purchases** — multi-line purchase bills; stock auto-incremented.
- **Payments** — record payments against invoices; invoice status auto-updated (unpaid / partial / paid).
- Authentication via Flask-Login.

## Tech stack

- Python 3 / Flask 3
- Flask-SQLAlchemy (SQLite by default)
- Flask-Login
- Bootstrap 5 (via CDN)

## Project structure

```
app/
  __init__.py          # application factory + blueprint registration
  config.py            # configuration
  extensions.py        # db, login_manager
  models.py            # SQLAlchemy models
  seed.py              # initial admin user + sample data
  blueprints/          # auth, dashboard, customers, suppliers, items,
                       # sales, sales_returns, purchases, payments
  templates/           # Jinja2 templates per module
  static/              # css + js
run.py                 # entry point + `flask init-db` command
requirements.txt
```

## Setup & run

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python run.py
```

The app creates and seeds the SQLite database (`swiftbook.db`) automatically on
first run, then serves at http://localhost:5000.

You can also initialise the database explicitly:

```bash
flask --app run.py init-db
```

## Default login

| Username | Password |
|----------|----------|
| `admin`  | `admin123` |

> Change the default credentials before deploying to production, and set a strong
> `SECRET_KEY` environment variable.

## Configuration (environment variables)

| Variable       | Default                | Description                      |
|----------------|------------------------|----------------------------------|
| `SECRET_KEY`   | dev key                | Flask session signing key        |
| `DATABASE_URL` | `sqlite:///swiftbook.db` | SQLAlchemy database URI        |
| `COMPANY_NAME` | `SwiftBook`            | Branding shown in the UI         |
