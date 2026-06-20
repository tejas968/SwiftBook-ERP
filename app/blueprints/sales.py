import json
from datetime import datetime, date

from flask import (
    Blueprint,
    render_template,
    redirect,
    url_for,
    request,
    flash,
)
from flask_login import login_required

from ..extensions import db
from ..models import Sale, SaleItem, Customer, Item

sales_bp = Blueprint("sales", __name__, url_prefix="/sales")


def generate_invoice_no():
    last = Sale.query.order_by(Sale.id.desc()).first()
    next_id = (last.id + 1) if last else 1
    return f"INV-{next_id:05d}"


def _parse_int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _parse_float(value, default=0.0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _parse_line_items(form):
    """Return list of dicts for submitted line items (item_id, qty, price, tax)."""
    item_ids = form.getlist("item_id")
    quantities = form.getlist("quantity")
    prices = form.getlist("unit_price")
    taxes = form.getlist("tax_rate")
    lines = []
    for idx, raw_item_id in enumerate(item_ids):
        item_id = _parse_int(raw_item_id)
        if not item_id:
            continue
        qty = _parse_int(quantities[idx] if idx < len(quantities) else 0)
        if qty <= 0:
            continue
        price = _parse_float(prices[idx] if idx < len(prices) else 0)
        tax = _parse_float(taxes[idx] if idx < len(taxes) else 0)
        lines.append({"item_id": item_id, "quantity": qty, "unit_price": price, "tax_rate": tax})
    return lines


@sales_bp.route("/")
@login_required
def list_sales():
    sales = Sale.query.order_by(Sale.created_at.desc()).all()
    return render_template("sales/list.html", sales=sales)


def _items_json(items):
    return json.dumps(
        [
            {
                "id": i.id,
                "name": i.name,
                "unit_price": i.unit_price,
                "tax_rate": i.tax_rate,
            }
            for i in items
        ]
    )


@sales_bp.route("/new", methods=["GET", "POST"])
@login_required
def create_sale():
    customers = Customer.query.order_by(Customer.name).all()
    items = Item.query.order_by(Item.name).all()
    ctx = {
        "customers": customers,
        "items": items,
        "items_json": _items_json(items),
        "today": date.today().isoformat(),
        "sale": None,
    }

    if request.method == "POST":
        customer_id = _parse_int(request.form.get("customer_id"))
        if not customer_id:
            flash("Please select a customer.", "danger")
            return render_template("sales/form.html", **ctx)

        lines = _parse_line_items(request.form)
        if not lines:
            flash("Add at least one line item.", "danger")
            return render_template("sales/form.html", **ctx)

        sale = Sale(
            invoice_no=generate_invoice_no(),
            customer_id=customer_id,
            date=_parse_date(request.form.get("date")),
            notes=request.form.get("notes", "").strip(),
        )
        db.session.add(sale)
        db.session.flush()

        for line in lines:
            item = db.session.get(Item, line["item_id"])
            if not item:
                continue
            sale_item = SaleItem(
                sale_id=sale.id,
                item_id=item.id,
                quantity=line["quantity"],
                unit_price=line["unit_price"],
                tax_rate=line["tax_rate"],
            )
            db.session.add(sale_item)
            item.stock_qty -= line["quantity"]

        sale.items = SaleItem.query.filter_by(sale_id=sale.id).all()
        sale.recalc_totals()
        sale.update_status()
        db.session.commit()
        flash(f"Invoice {sale.invoice_no} created.", "success")
        return redirect(url_for("sales.view_sale", sale_id=sale.id))

    return render_template("sales/form.html", **ctx)


@sales_bp.route("/<int:sale_id>")
@login_required
def view_sale(sale_id):
    sale = Sale.query.get_or_404(sale_id)
    return render_template("sales/view.html", sale=sale)


@sales_bp.route("/<int:sale_id>/delete", methods=["POST"])
@login_required
def delete_sale(sale_id):
    sale = Sale.query.get_or_404(sale_id)
    # restore stock
    for li in sale.items:
        if li.item:
            li.item.stock_qty += li.quantity
    db.session.delete(sale)
    db.session.commit()
    flash("Invoice deleted and stock restored.", "info")
    return redirect(url_for("sales.list_sales"))


def _parse_date(value):
    if not value:
        return datetime.utcnow().date()
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return datetime.utcnow().date()
