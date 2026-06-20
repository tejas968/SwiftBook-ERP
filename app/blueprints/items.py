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
from ..models import Item

items_bp = Blueprint("items", __name__, url_prefix="/items")


def _parse_float(value, default=0.0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _parse_int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


@items_bp.route("/")
@login_required
def list_items():
    q = request.args.get("q", "").strip()
    query = Item.query
    if q:
        like = f"%{q}%"
        query = query.filter(db.or_(Item.name.ilike(like), Item.sku.ilike(like)))
    items = query.order_by(Item.name).all()
    return render_template("items/list.html", items=items, q=q)


@items_bp.route("/new", methods=["GET", "POST"])
@login_required
def create_item():
    if request.method == "POST":
        item = Item(
            name=request.form.get("name", "").strip(),
            sku=request.form.get("sku", "").strip() or None,
            description=request.form.get("description", "").strip(),
            unit_price=_parse_float(request.form.get("unit_price")),
            cost_price=_parse_float(request.form.get("cost_price")),
            tax_rate=_parse_float(request.form.get("tax_rate")),
            stock_qty=_parse_int(request.form.get("stock_qty")),
        )
        if not item.name:
            flash("Name is required.", "danger")
            return render_template("items/form.html", item=item)
        db.session.add(item)
        db.session.commit()
        flash("Item created.", "success")
        return redirect(url_for("items.list_items"))
    return render_template("items/form.html", item=None)


@items_bp.route("/<int:item_id>/edit", methods=["GET", "POST"])
@login_required
def edit_item(item_id):
    item = Item.query.get_or_404(item_id)
    if request.method == "POST":
        item.name = request.form.get("name", "").strip()
        item.sku = request.form.get("sku", "").strip() or None
        item.description = request.form.get("description", "").strip()
        item.unit_price = _parse_float(request.form.get("unit_price"))
        item.cost_price = _parse_float(request.form.get("cost_price"))
        item.tax_rate = _parse_float(request.form.get("tax_rate"))
        item.stock_qty = _parse_int(request.form.get("stock_qty"))
        if not item.name:
            flash("Name is required.", "danger")
            return render_template("items/form.html", item=item)
        db.session.commit()
        flash("Item updated.", "success")
        return redirect(url_for("items.list_items"))
    return render_template("items/form.html", item=item)


@items_bp.route("/<int:item_id>/delete", methods=["POST"])
@login_required
def delete_item(item_id):
    item = Item.query.get_or_404(item_id)
    db.session.delete(item)
    db.session.commit()
    flash("Item deleted.", "info")
    return redirect(url_for("items.list_items"))
