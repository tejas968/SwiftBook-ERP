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
from ..models import Payment, Sale

payments_bp = Blueprint("payments", __name__, url_prefix="/payments")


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


@payments_bp.route("/")
@login_required
def list_payments():
    payments = Payment.query.order_by(Payment.created_at.desc()).all()
    return render_template("payments/list.html", payments=payments)


@payments_bp.route("/new", methods=["GET", "POST"])
@login_required
def create_payment():
    sales = Sale.query.order_by(Sale.created_at.desc()).all()
    preselect_sale_id = _parse_int(request.args.get("sale_id"))
    today = date.today().isoformat()

    if request.method == "POST":
        sale_id = _parse_int(request.form.get("sale_id"))
        sale = db.session.get(Sale, sale_id)
        amount = _parse_float(request.form.get("amount"))
        if not sale:
            flash("Please select a valid invoice.", "danger")
            return render_template(
                "payments/form.html", sales=sales, preselect_sale_id=preselect_sale_id, today=today
            )
        if amount <= 0:
            flash("Amount must be greater than zero.", "danger")
            return render_template(
                "payments/form.html", sales=sales, preselect_sale_id=sale_id, today=today
            )

        payment = Payment(
            sale_id=sale.id,
            date=_parse_date(request.form.get("date")),
            amount=amount,
            method=request.form.get("method", "cash"),
            reference=request.form.get("reference", "").strip(),
        )
        db.session.add(payment)
        db.session.flush()
        sale.update_status()
        db.session.commit()
        flash("Payment recorded.", "success")
        return redirect(url_for("sales.view_sale", sale_id=sale.id))

    return render_template(
        "payments/form.html", sales=sales, preselect_sale_id=preselect_sale_id, today=today
    )


@payments_bp.route("/<int:payment_id>/delete", methods=["POST"])
@login_required
def delete_payment(payment_id):
    payment = Payment.query.get_or_404(payment_id)
    sale = payment.sale
    db.session.delete(payment)
    db.session.flush()
    if sale:
        sale.update_status()
    db.session.commit()
    flash("Payment deleted.", "info")
    return redirect(url_for("payments.list_payments"))
