from datetime import date

from flask import Blueprint, render_template
from flask_login import login_required
from sqlalchemy import func

from ..extensions import db
from ..models import (
    Customer,
    Supplier,
    Item,
    Sale,
    SalesReturn,
    Purchase,
    Payment,
)

dashboard_bp = Blueprint("dashboard", __name__)


@dashboard_bp.route("/")
@login_required
def index():
    total_customers = Customer.query.count()
    total_suppliers = Supplier.query.count()
    total_items = Item.query.count()
    total_sales = db.session.query(func.coalesce(func.sum(Sale.total), 0.0)).scalar()
    total_purchases = db.session.query(
        func.coalesce(func.sum(Purchase.total), 0.0)
    ).scalar()
    total_returns = db.session.query(
        func.coalesce(func.sum(SalesReturn.total), 0.0)
    ).scalar()
    total_received = db.session.query(
        func.coalesce(func.sum(Payment.amount), 0.0)
    ).scalar()

    recent_sales = Sale.query.order_by(Sale.created_at.desc()).limit(5).all()
    recent_returns = (
        SalesReturn.query.order_by(SalesReturn.created_at.desc()).limit(5).all()
    )
    low_stock = Item.query.filter(Item.stock_qty < 10).order_by(Item.stock_qty).limit(5).all()

    outstanding = sum(s.balance_due for s in Sale.query.all())

    stats = {
        "total_customers": total_customers,
        "total_suppliers": total_suppliers,
        "total_items": total_items,
        "total_sales": round(total_sales, 2),
        "total_purchases": round(total_purchases, 2),
        "total_returns": round(total_returns, 2),
        "total_received": round(total_received, 2),
        "outstanding": round(outstanding, 2),
    }

    return render_template(
        "dashboard/index.html",
        stats=stats,
        recent_sales=recent_sales,
        recent_returns=recent_returns,
        low_stock=low_stock,
        today=date.today(),
    )
