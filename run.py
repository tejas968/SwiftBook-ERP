from app import create_app
from app.extensions import db
from app.seed import seed_data

app = create_app()


@app.cli.command("init-db")
def init_db():
    """Create tables and seed initial data."""
    with app.app_context():
        db.create_all()
        seed_data()
    print("Database initialized and seeded.")


if __name__ == "__main__":
    with app.app_context():
        db.create_all()
        seed_data()
    app.run(host="0.0.0.0", port=5000, debug=True)
