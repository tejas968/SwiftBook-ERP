from datetime import date

from .extensions import db
from .models import User, Customer, Supplier, Item


def seed_data():
    """Seed initial admin user and sample master data (idempotent)."""
    if not User.query.filter_by(username="admin").first():
        admin = User(username="admin", email="admin@swiftbook.local", role="admin")
        admin.set_password("admin123")
        db.session.add(admin)

    if Customer.query.count() == 0:
        db.session.add_all(
            [
                Customer(
                    name="Acme Retailers",
                    email="billing@acme.com",
                    phone="9000000001",
                    address="12 Market Rd, Mumbai",
                    gstin="27AABCA1234A1Z5",
                ),
                Customer(
                    name="Globex Traders",
                    email="accounts@globex.com",
                    phone="9000000002",
                    address="44 Trade Center, Pune",
                    gstin="27AABCG5678B1Z2",
                ),
            ]
        )

    if Supplier.query.count() == 0:
        db.session.add_all(
            [
                Supplier(
                    name="Prime Wholesale",
                    email="sales@prime.com",
                    phone="8000000001",
                    address="9 Industrial Estate, Surat",
                    gstin="24AAACP1111C1Z9",
                ),
            ]
        )

    if Item.query.count() == 0:
        db.session.add_all(
            [
                Item(
                    name="Wireless Mouse",
                    sku="WM-001",
                    description="2.4GHz wireless mouse",
                    unit_price=499.0,
                    cost_price=320.0,
                    tax_rate=18.0,
                    stock_qty=50,
                ),
                Item(
                    name="Mechanical Keyboard",
                    sku="KB-002",
                    description="RGB mechanical keyboard",
                    unit_price=2499.0,
                    cost_price=1800.0,
                    tax_rate=18.0,
                    stock_qty=25,
                ),
                Item(
                    name="USB-C Cable",
                    sku="CB-003",
                    description="1m USB-C charging cable",
                    unit_price=199.0,
                    cost_price=90.0,
                    tax_rate=12.0,
                    stock_qty=8,
                ),
            ]
        )

    db.session.commit()
