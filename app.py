"""Runnable Flask demo for a role-aware construction management interface.

The in-memory records and role switcher are for UI demonstration only. Replace
them with authenticated users and a persistent, company-scoped data layer before
using this application with real project data.
"""

from datetime import date
from functools import wraps
import math
import os

from flask import Flask, Response, flash, redirect, render_template, request, session, url_for

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("FLASK_SECRET_KEY", "local-demo-key-change-before-deployment")

ROLES = {
    "company_administrator": "Company Administrator",
    "project_manager": "Project Manager",
    "site_supervisor": "Site Supervisor",
    "accountant": "Accountant",
    "store_manager": "Store Manager",
}

MATERIALS = {"Cement": {"available": 120, "unit": "Bags"}, "Steel rebar": {"available": 850, "unit": "kg"}, "Sand": {"available": 18, "unit": "m³"}}
WORKERS = [{"id": 1, "name": "Aarav Sharma", "trade": "Mason"}, {"id": 2, "name": "Meera Patel", "trade": "Electrician"}, {"id": 3, "name": "Kabir Singh", "trade": "Site engineer"}]
PROJECT = {"name": "Metro Phase II", "location": "Pune, Maharashtra", "status": "In Progress", "progress": 64, "budget": 24000000, "spent": 15600000}
PURCHASE_ROWS = [{"description": "Cement", "quantity": 20, "unit": "Bags", "rate": 380}]


def current_user():
    role = session.get("role", "company_administrator")
    return {"name": "Alex Morgan", "role": role, "role_label": ROLES.get(role, ROLES["company_administrator"])}


def page_context(**values):
    return {"current_user": current_user(), "roles": ROLES, "today": date.today().isoformat(), **values}


def role_required(*allowed_roles):
    def decorate(view):
        @wraps(view)
        def guarded(*args, **kwargs):
            if current_user()["role"] not in allowed_roles:
                flash("You do not have permission to open that page.", "error")
                return redirect(url_for("dashboard"))
            return view(*args, **kwargs)
        return guarded
    return decorate


@app.context_processor
def inject_globals():
    return {"current_user": current_user(), "roles": ROLES}


@app.get("/")
def dashboard():
    return render_template("dashboard.html", **page_context(title="Dashboard"))


@app.get("/demo/role/<role>")
def switch_role(role):
    if role not in ROLES:
        flash("That demo role is not available.", "error")
        return redirect(url_for("dashboard"))
    session["role"] = role
    return redirect(url_for("dashboard"))


@app.route("/auth/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        flash("Demo sign-in is ready to connect to your authentication provider.", "info")
    return render_template("auth/login.html", **page_context(title="Sign in"))


@app.route("/auth/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        flash("Your demo registration details were received.", "success")
    return render_template("auth/register.html", **page_context(title="Create your company"))


@app.get("/search")
def search():
    query = request.args.get("q", "").strip()
    matches = [PROJECT["name"], "North site", "Cement purchase"] if query else []
    return render_template("partials/search_results.html", query=query, matches=matches)


@app.get("/projects/<int:project_id>")
@role_required("company_administrator", "project_manager")
def project_detail(project_id):
    return render_template(
        "projects/detail.html",
        **page_context(title=PROJECT["name"], project=PROJECT, project_id=project_id),
    )


@app.get("/projects/<int:project_id>/tab/<tab>")
@role_required("company_administrator", "project_manager")
def project_tab(project_id, tab):
    if tab not in {"sites", "tasks", "expenses", "documents"}:
        return "Unknown project section", 404
    return render_template("partials/project_tab.html", tab=tab, project_id=project_id)


@app.route("/purchases/new", methods=["GET", "POST"])
@role_required("company_administrator", "accountant", "store_manager")
def purchase_form():
    if request.method == "POST":
        descriptions = request.form.getlist("description[]")
        quantities = request.form.getlist("quantity[]")
        rates = request.form.getlist("rate[]")
        if not request.form.get("supplier") or not descriptions or len(descriptions) != len(quantities) or len(descriptions) != len(rates):
            flash("Choose a supplier and complete at least one material line.", "error")
            return redirect(url_for("purchase_form"))
        try:
            valid_lines = all(
                description.strip()
                and math.isfinite(float(quantity))
                and math.isfinite(float(rate))
                and float(quantity) > 0
                and float(rate) >= 0
                for description, quantity, rate in zip(descriptions, quantities, rates)
            )
        except ValueError:
            valid_lines = False
        if not valid_lines:
            flash("Enter a material name, a quantity greater than zero, and a rate of zero or more.", "error")
            return redirect(url_for("purchase_form"))
        flash("Purchase saved in this demo.", "success")
        return redirect(url_for("purchase_form"))
    return render_template("inventory/purchase_form.html", **page_context(title="Record purchase", rows=PURCHASE_ROWS))


@app.get("/purchases/add-row")
def add_purchase_row():
    return render_template("partials/purchase_row.html", row_index=request.args.get("index", "new"))


@app.route("/inventory/movement", methods=["GET", "POST"])
@role_required("company_administrator", "store_manager")
def stock_movement():
    if request.method == "POST":
        material = MATERIALS.get(request.form.get("material", ""))
        movement = request.form.get("movement", "")
        try:
            quantity = float(request.form.get("quantity", "0"))
        except ValueError:
            quantity = 0
        if not material or movement not in {"Receipt", "Issue", "Return", "Transfer"} or not math.isfinite(quantity) or quantity <= 0:
            flash("Choose a material and movement type, and enter a quantity greater than zero.", "error")
            return redirect(url_for("stock_movement"))
        if movement in {"Issue", "Transfer"} and quantity > material["available"]:
            flash(f"Only {material['available']} {material['unit']} are available. Reduce the quantity before saving.", "error")
            return redirect(url_for("stock_movement"))
        flash("Stock movement recorded in this demo.", "success")
        return redirect(url_for("stock_movement"))
    return render_template("inventory/stock_movement.html", **page_context(title="Stock movement", materials=MATERIALS))


@app.get("/inventory/check-stock")
@role_required("company_administrator", "store_manager")
def check_stock():
    material_name = request.args.get("material", "")
    movement = request.args.get("movement", "")
    try:
        quantity = max(float(request.args.get("quantity", "0") or 0), 0)
    except ValueError:
        quantity = 0
    if not math.isfinite(quantity):
        quantity = 0
    material = MATERIALS.get(material_name)
    available = material["available"] if material else 0
    needs_stock = movement in {"Issue", "Transfer"} and quantity > available
    return render_template(
        "partials/stock_check.html",
        material=material,
        material_name=material_name,
        movement=movement,
        quantity=quantity,
        available=available,
        needs_stock=needs_stock,
    )


@app.route("/site/attendance", methods=["GET", "POST"])
@role_required("company_administrator", "site_supervisor")
def attendance():
    if request.method == "POST":
        flash("Attendance saved in this demo.", "success")
        return redirect(url_for("attendance"))
    return render_template("site/attendance.html", **page_context(title="Daily attendance", workers=WORKERS))


@app.post("/attendance/check-duplicate")
@role_required("company_administrator", "site_supervisor")
def check_duplicate_attendance():
    worker_id = request.form.get("worker_id", "")
    already_marked = worker_id == "3" and request.form.get("attendance_status") == "Present"
    message = "Attendance has already been recorded for this worker today." if already_marked else "Ready to save attendance."
    return render_template("partials/attendance_check.html", already_marked=already_marked, message=message)


@app.route("/site/inspections", methods=["GET", "POST"])
@role_required("company_administrator", "site_supervisor")
def inspections():
    if request.method == "POST":
        flash("Inspection saved in this demo.", "success")
        return redirect(url_for("inspections"))
    return render_template("site/inspections.html", **page_context(title="Quality & safety inspections"))


@app.get("/reports")
@role_required("company_administrator", "accountant")
def reports():
    return render_template("reports/index.html", **page_context(title="Reports"))


@app.get("/reports/filter")
@role_required("company_administrator", "accountant")
def report_filter():
    return render_template("partials/report_results.html", report_type=request.args.get("report_type", "Project summary"))


@app.get("/reports/export/<format_name>")
@role_required("company_administrator", "accountant")
def report_export(format_name):
    if format_name not in {"csv", "pdf", "excel"}:
        return "Unsupported export format", 404
    if format_name == "csv":
        return Response("Project,Status,Progress\nMetro Phase II,In Progress,64%\n", mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=project-report.csv"})
    flash(f"{format_name.upper()} export is a demo placeholder; connect your report generator to enable it.", "info")
    return redirect(url_for("reports"))


@app.get("/admin/backup")
@role_required("company_administrator")
def admin_backup():
    flash("Backup and restore need a configured database and storage provider.", "info")
    return redirect(url_for("reports"))


@app.get("/admin/company")
@role_required("company_administrator")
def company_profile():
    return render_template("admin/company.html", **page_context(title="Company profile"))


@app.get("/admin/users")
@role_required("company_administrator")
def users_roles():
    return render_template("admin/users.html", **page_context(title="Users & roles"))


if __name__ == "__main__":
    app.run(debug=True)
