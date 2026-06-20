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
from ..models import Purchase, PurchaseItem, Supplier, Item

purchases_bp = Blueprint("purchases", __name__, url_prefix="/purchases")


def generate_bill_no():
    last = Purchase.query.order_by(Purchase.id.desc()).first()
    next_id = (last.id + 1) if last else 1
    return f"PO-{next_id:05d}"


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


def _parse_date(value):
    if not value:
        return datetime.utcnow().date()
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return datetime.utcnow().date()


def _parse_line_items(form):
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


@purchases_bp.route("/")
@login_required
def list_purchases():
    purchases = Purchase.query.order_by(Purchase.created_at.desc()).all()
    return render_template("purchases/list.html", purchases=purchases)


def _items_json(items):
    return json.dumps(
        [
            {
                "id": i.id,
                "name": i.name,
                "unit_price": i.cost_price,
                "tax_rate": i.tax_rate,
            }
            for i in items
        ]
    )


@purchases_bp.route("/new", methods=["GET", "POST"])
@login_required
def create_purchase():
    suppliers = Supplier.query.order_by(Supplier.name).all()
    items = Item.query.order_by(Item.name).all()
    ctx = {
        "suppliers": suppliers,
        "items": items,
        "items_json": _items_json(items),
        "today": date.today().isoformat(),
    }

    if request.method == "POST":
        supplier_id = _parse_int(request.form.get("supplier_id"))
        if not supplier_id:
            flash("Please select a supplier.", "danger")
            return render_template("purchases/form.html", **ctx)
        lines = _parse_line_items(request.form)
        if not lines:
            flash("Add at least one line item.", "danger")
            return render_template("purchases/form.html", **ctx)

        purchase = Purchase(
            bill_no=generate_bill_no(),
            supplier_id=supplier_id,
            date=_parse_date(request.form.get("date")),
            notes=request.form.get("notes", "").strip(),
        )
        db.session.add(purchase)
        db.session.flush()

        for line in lines:
            item = db.session.get(Item, line["item_id"])
            if not item:
                continue
            pi = PurchaseItem(
                purchase_id=purchase.id,
                item_id=item.id,
                quantity=line["quantity"],
                unit_price=line["unit_price"],
                tax_rate=line["tax_rate"],
            )
            db.session.add(pi)
            item.stock_qty += line["quantity"]

        purchase.items = PurchaseItem.query.filter_by(purchase_id=purchase.id).all()
        purchase.recalc_totals()
        db.session.commit()
        flash(f"Purchase {purchase.bill_no} created.", "success")
        return redirect(url_for("purchases.view_purchase", purchase_id=purchase.id))

    return render_template("purchases/form.html", **ctx)


@purchases_bp.route("/<int:purchase_id>")
@login_required
def view_purchase(purchase_id):
    purchase = Purchase.query.get_or_404(purchase_id)
    return render_template("purchases/view.html", purchase=purchase)


@purchases_bp.route("/<int:purchase_id>/delete", methods=["POST"])
@login_required
def delete_purchase(purchase_id):
    purchase = Purchase.query.get_or_404(purchase_id)
    for li in purchase.items:
        if li.item:
            li.item.stock_qty -= li.quantity
    db.session.delete(purchase)
    db.session.commit()
    flash("Purchase deleted and stock adjusted.", "info")
    return redirect(url_for("purchases.list_purchases"))
