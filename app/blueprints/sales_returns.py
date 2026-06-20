from datetime import datetime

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
from ..models import Sale, SaleItem, SalesReturn, SalesReturnItem

sales_returns_bp = Blueprint("sales_returns", __name__, url_prefix="/sales-returns")


def generate_return_no():
    last = SalesReturn.query.order_by(SalesReturn.id.desc()).first()
    next_id = (last.id + 1) if last else 1
    return f"SR-{next_id:05d}"


def _parse_int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _parse_date(value):
    if not value:
        return datetime.utcnow().date()
    try:
        return datetime.strptime(value, "%Y-%m-%d").date()
    except ValueError:
        return datetime.utcnow().date()


@sales_returns_bp.route("/")
@login_required
def list_returns():
    returns = SalesReturn.query.order_by(SalesReturn.created_at.desc()).all()
    return render_template("sales_returns/list.html", returns=returns)


@sales_returns_bp.route("/new", methods=["GET", "POST"])
@login_required
def create_return():
    """Select a sale, then return some/all of its line items."""
    sale_id = _parse_int(request.values.get("sale_id"))
    sales = Sale.query.order_by(Sale.created_at.desc()).all()
    sale = db.session.get(Sale, sale_id) if sale_id else None

    if request.method == "POST":
        if not sale:
            flash("Please select a valid invoice.", "danger")
            return render_template(
                "sales_returns/form.html", sales=sales, sale=None
            )

        return_items = []
        for sale_item in sale.items:
            field = f"return_qty_{sale_item.id}"
            qty = _parse_int(request.form.get(field))
            if qty <= 0:
                continue
            if qty > sale_item.returnable_qty:
                flash(
                    f"Cannot return {qty} of {sale_item.item.name}; only "
                    f"{sale_item.returnable_qty} remaining.",
                    "danger",
                )
                return render_template(
                    "sales_returns/form.html", sales=sales, sale=sale
                )
            return_items.append((sale_item, qty))

        if not return_items:
            flash("Enter a return quantity for at least one item.", "danger")
            return render_template("sales_returns/form.html", sales=sales, sale=sale)

        sales_return = SalesReturn(
            return_no=generate_return_no(),
            sale_id=sale.id,
            date=_parse_date(request.form.get("date")),
            reason=request.form.get("reason", "").strip(),
        )
        db.session.add(sales_return)
        db.session.flush()

        for sale_item, qty in return_items:
            ret_item = SalesReturnItem(
                sales_return_id=sales_return.id,
                sale_item_id=sale_item.id,
                item_id=sale_item.item_id,
                quantity=qty,
                unit_price=sale_item.unit_price,
                tax_rate=sale_item.tax_rate,
            )
            db.session.add(ret_item)
            # return goods to stock
            if sale_item.item:
                sale_item.item.stock_qty += qty

        sales_return.items = SalesReturnItem.query.filter_by(
            sales_return_id=sales_return.id
        ).all()
        sales_return.recalc_totals()
        sale.update_status()
        db.session.commit()
        flash(f"Sales return {sales_return.return_no} created.", "success")
        return redirect(
            url_for("sales_returns.view_return", return_id=sales_return.id)
        )

    return render_template("sales_returns/form.html", sales=sales, sale=sale)


@sales_returns_bp.route("/<int:return_id>")
@login_required
def view_return(return_id):
    sales_return = SalesReturn.query.get_or_404(return_id)
    return render_template("sales_returns/view.html", sales_return=sales_return)


@sales_returns_bp.route("/<int:return_id>/delete", methods=["POST"])
@login_required
def delete_return(return_id):
    sales_return = SalesReturn.query.get_or_404(return_id)
    sale = sales_return.sale
    # remove returned goods from stock again
    for ri in sales_return.items:
        if ri.item:
            ri.item.stock_qty -= ri.quantity
    db.session.delete(sales_return)
    db.session.flush()
    if sale:
        sale.update_status()
    db.session.commit()
    flash("Sales return deleted.", "info")
    return redirect(url_for("sales_returns.list_returns"))
