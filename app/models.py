from datetime import datetime, date

from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

from .extensions import db


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), default="admin")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f"<User {self.username}>"


class Customer(db.Model):
    __tablename__ = "customers"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120))
    phone = db.Column(db.String(40))
    address = db.Column(db.String(255))
    gstin = db.Column(db.String(40))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    sales = db.relationship("Sale", backref="customer", lazy=True)

    @property
    def total_billed(self):
        return sum(s.total for s in self.sales)


class Supplier(db.Model):
    __tablename__ = "suppliers"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120))
    phone = db.Column(db.String(40))
    address = db.Column(db.String(255))
    gstin = db.Column(db.String(40))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    purchases = db.relationship("Purchase", backref="supplier", lazy=True)


class Item(db.Model):
    __tablename__ = "items"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    sku = db.Column(db.String(60), unique=True)
    description = db.Column(db.String(255))
    unit_price = db.Column(db.Float, default=0.0)
    cost_price = db.Column(db.Float, default=0.0)
    tax_rate = db.Column(db.Float, default=0.0)
    stock_qty = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    @property
    def stock_status(self):
        if self.stock_qty <= 0:
            return "Out of stock"
        if self.stock_qty < 10:
            return "Low"
        return "In stock"


class Sale(db.Model):
    __tablename__ = "sales"

    id = db.Column(db.Integer, primary_key=True)
    invoice_no = db.Column(db.String(40), unique=True, nullable=False)
    customer_id = db.Column(db.Integer, db.ForeignKey("customers.id"), nullable=False)
    date = db.Column(db.Date, default=date.today)
    notes = db.Column(db.String(255))
    status = db.Column(db.String(20), default="unpaid")  # unpaid, partial, paid
    subtotal = db.Column(db.Float, default=0.0)
    tax_total = db.Column(db.Float, default=0.0)
    total = db.Column(db.Float, default=0.0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    items = db.relationship(
        "SaleItem", backref="sale", lazy=True, cascade="all, delete-orphan"
    )
    returns = db.relationship(
        "SalesReturn", backref="sale", lazy=True, cascade="all, delete-orphan"
    )
    payments = db.relationship(
        "Payment", backref="sale", lazy=True, cascade="all, delete-orphan"
    )

    @property
    def amount_paid(self):
        return sum(p.amount for p in self.payments)

    @property
    def amount_returned(self):
        return sum(r.total for r in self.returns)

    @property
    def balance_due(self):
        return round(self.total - self.amount_paid - self.amount_returned, 2)

    def recalc_totals(self):
        self.subtotal = round(sum(li.line_subtotal for li in self.items), 2)
        self.tax_total = round(sum(li.line_tax for li in self.items), 2)
        self.total = round(self.subtotal + self.tax_total, 2)

    def update_status(self):
        paid = self.amount_paid + self.amount_returned
        if paid <= 0:
            self.status = "unpaid"
        elif paid < self.total:
            self.status = "partial"
        else:
            self.status = "paid"


class SaleItem(db.Model):
    __tablename__ = "sale_items"

    id = db.Column(db.Integer, primary_key=True)
    sale_id = db.Column(db.Integer, db.ForeignKey("sales.id"), nullable=False)
    item_id = db.Column(db.Integer, db.ForeignKey("items.id"), nullable=False)
    quantity = db.Column(db.Integer, default=1)
    unit_price = db.Column(db.Float, default=0.0)
    tax_rate = db.Column(db.Float, default=0.0)

    item = db.relationship("Item")

    @property
    def line_subtotal(self):
        return round(self.quantity * self.unit_price, 2)

    @property
    def line_tax(self):
        return round(self.line_subtotal * self.tax_rate / 100.0, 2)

    @property
    def line_total(self):
        return round(self.line_subtotal + self.line_tax, 2)

    @property
    def returned_qty(self):
        total = 0
        for ret in self.sale.returns:
            for ri in ret.items:
                if ri.sale_item_id == self.id:
                    total += ri.quantity
        return total

    @property
    def returnable_qty(self):
        return self.quantity - self.returned_qty


class SalesReturn(db.Model):
    __tablename__ = "sales_returns"

    id = db.Column(db.Integer, primary_key=True)
    return_no = db.Column(db.String(40), unique=True, nullable=False)
    sale_id = db.Column(db.Integer, db.ForeignKey("sales.id"), nullable=False)
    date = db.Column(db.Date, default=date.today)
    reason = db.Column(db.String(255))
    subtotal = db.Column(db.Float, default=0.0)
    tax_total = db.Column(db.Float, default=0.0)
    total = db.Column(db.Float, default=0.0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    items = db.relationship(
        "SalesReturnItem",
        backref="sales_return",
        lazy=True,
        cascade="all, delete-orphan",
    )

    def recalc_totals(self):
        self.subtotal = round(sum(li.line_subtotal for li in self.items), 2)
        self.tax_total = round(sum(li.line_tax for li in self.items), 2)
        self.total = round(self.subtotal + self.tax_total, 2)


class SalesReturnItem(db.Model):
    __tablename__ = "sales_return_items"

    id = db.Column(db.Integer, primary_key=True)
    sales_return_id = db.Column(
        db.Integer, db.ForeignKey("sales_returns.id"), nullable=False
    )
    sale_item_id = db.Column(db.Integer, db.ForeignKey("sale_items.id"), nullable=False)
    item_id = db.Column(db.Integer, db.ForeignKey("items.id"), nullable=False)
    quantity = db.Column(db.Integer, default=1)
    unit_price = db.Column(db.Float, default=0.0)
    tax_rate = db.Column(db.Float, default=0.0)

    item = db.relationship("Item")
    sale_item = db.relationship("SaleItem")

    @property
    def line_subtotal(self):
        return round(self.quantity * self.unit_price, 2)

    @property
    def line_tax(self):
        return round(self.line_subtotal * self.tax_rate / 100.0, 2)

    @property
    def line_total(self):
        return round(self.line_subtotal + self.line_tax, 2)


class Purchase(db.Model):
    __tablename__ = "purchases"

    id = db.Column(db.Integer, primary_key=True)
    bill_no = db.Column(db.String(40), unique=True, nullable=False)
    supplier_id = db.Column(db.Integer, db.ForeignKey("suppliers.id"), nullable=False)
    date = db.Column(db.Date, default=date.today)
    notes = db.Column(db.String(255))
    subtotal = db.Column(db.Float, default=0.0)
    tax_total = db.Column(db.Float, default=0.0)
    total = db.Column(db.Float, default=0.0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    items = db.relationship(
        "PurchaseItem", backref="purchase", lazy=True, cascade="all, delete-orphan"
    )

    def recalc_totals(self):
        self.subtotal = round(sum(li.line_subtotal for li in self.items), 2)
        self.tax_total = round(sum(li.line_tax for li in self.items), 2)
        self.total = round(self.subtotal + self.tax_total, 2)


class PurchaseItem(db.Model):
    __tablename__ = "purchase_items"

    id = db.Column(db.Integer, primary_key=True)
    purchase_id = db.Column(db.Integer, db.ForeignKey("purchases.id"), nullable=False)
    item_id = db.Column(db.Integer, db.ForeignKey("items.id"), nullable=False)
    quantity = db.Column(db.Integer, default=1)
    unit_price = db.Column(db.Float, default=0.0)
    tax_rate = db.Column(db.Float, default=0.0)

    item = db.relationship("Item")

    @property
    def line_subtotal(self):
        return round(self.quantity * self.unit_price, 2)

    @property
    def line_tax(self):
        return round(self.line_subtotal * self.tax_rate / 100.0, 2)

    @property
    def line_total(self):
        return round(self.line_subtotal + self.line_tax, 2)


class Payment(db.Model):
    __tablename__ = "payments"

    id = db.Column(db.Integer, primary_key=True)
    sale_id = db.Column(db.Integer, db.ForeignKey("sales.id"), nullable=False)
    date = db.Column(db.Date, default=date.today)
    amount = db.Column(db.Float, default=0.0)
    method = db.Column(db.String(30), default="cash")
    reference = db.Column(db.String(80))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
