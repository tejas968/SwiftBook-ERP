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
from ..models import Supplier

suppliers_bp = Blueprint("suppliers", __name__, url_prefix="/suppliers")


@suppliers_bp.route("/")
@login_required
def list_suppliers():
    q = request.args.get("q", "").strip()
    query = Supplier.query
    if q:
        like = f"%{q}%"
        query = query.filter(
            db.or_(Supplier.name.ilike(like), Supplier.email.ilike(like), Supplier.phone.ilike(like))
        )
    suppliers = query.order_by(Supplier.name).all()
    return render_template("suppliers/list.html", suppliers=suppliers, q=q)


@suppliers_bp.route("/new", methods=["GET", "POST"])
@login_required
def create_supplier():
    if request.method == "POST":
        supplier = Supplier(
            name=request.form.get("name", "").strip(),
            email=request.form.get("email", "").strip(),
            phone=request.form.get("phone", "").strip(),
            address=request.form.get("address", "").strip(),
            gstin=request.form.get("gstin", "").strip(),
        )
        if not supplier.name:
            flash("Name is required.", "danger")
            return render_template("suppliers/form.html", supplier=supplier)
        db.session.add(supplier)
        db.session.commit()
        flash("Supplier created.", "success")
        return redirect(url_for("suppliers.list_suppliers"))
    return render_template("suppliers/form.html", supplier=None)


@suppliers_bp.route("/<int:supplier_id>/edit", methods=["GET", "POST"])
@login_required
def edit_supplier(supplier_id):
    supplier = Supplier.query.get_or_404(supplier_id)
    if request.method == "POST":
        supplier.name = request.form.get("name", "").strip()
        supplier.email = request.form.get("email", "").strip()
        supplier.phone = request.form.get("phone", "").strip()
        supplier.address = request.form.get("address", "").strip()
        supplier.gstin = request.form.get("gstin", "").strip()
        if not supplier.name:
            flash("Name is required.", "danger")
            return render_template("suppliers/form.html", supplier=supplier)
        db.session.commit()
        flash("Supplier updated.", "success")
        return redirect(url_for("suppliers.list_suppliers"))
    return render_template("suppliers/form.html", supplier=supplier)


@suppliers_bp.route("/<int:supplier_id>")
@login_required
def view_supplier(supplier_id):
    supplier = Supplier.query.get_or_404(supplier_id)
    return render_template("suppliers/view.html", supplier=supplier)


@suppliers_bp.route("/<int:supplier_id>/delete", methods=["POST"])
@login_required
def delete_supplier(supplier_id):
    supplier = Supplier.query.get_or_404(supplier_id)
    if supplier.purchases:
        flash("Cannot delete a supplier with existing purchases.", "danger")
        return redirect(url_for("suppliers.list_suppliers"))
    db.session.delete(supplier)
    db.session.commit()
    flash("Supplier deleted.", "info")
    return redirect(url_for("suppliers.list_suppliers"))
