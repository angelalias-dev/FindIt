
import os
import secrets
import sqlite3
import uuid

from functools import wraps
from datetime import date
from pathlib import Path

from flask import (
    Flask, render_template, request,
    redirect, url_for, flash, session
)

from flask_wtf.csrf import CSRFProtect
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from werkzeug.utils import secure_filename

from database import get_db_connection, init_db


# --------------------------------------------------
# APP CONFIGURATION
# --------------------------------------------------

app = Flask(__name__)

app.config["SECRET_KEY"] = (
    os.environ.get("FINDIT_SECRET_KEY")
    or secrets.token_hex(32)
)

app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

app.config["UPLOAD_FOLDER"] = os.path.join(
    app.root_path, "static", "uploads"
)

ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}

os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

csrf = CSRFProtect(app)

limiter = Limiter(
    key_func=get_remote_address,
    app=app,
    default_limits=["200 per day", "50 per hour"],
    storage_uri="memory://"
)

init_db()


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


def clean_text(value, max_length):
    return (value or "").strip()[:max_length]


def admin_required(function):
    @wraps(function)
    def decorated_function(*args, **kwargs):
        if not session.get("admin_logged_in"):
            flash("Please log in to access the admin area.", "warning")
            return redirect(url_for("admin_login"))

        return function(*args, **kwargs)

    return decorated_function


def save_uploaded_image(file):
    if not file or not file.filename:
        return None

    if not allowed_file(file.filename):
        raise ValueError("Only PNG, JPG, JPEG and WEBP images are allowed.")

    original_name = secure_filename(file.filename)

    if not original_name:
        raise ValueError("Invalid image filename.")

    extension = original_name.rsplit(".", 1)[1].lower()
    unique_name = f"{uuid.uuid4().hex}.{extension}"

    file.save(
        os.path.join(app.config["UPLOAD_FOLDER"], unique_name)
    )

    return unique_name


# --------------------------------------------------
# HOME PAGE
# --------------------------------------------------

@app.route("/")
def home():
    connection = get_db_connection()

    lost_count = connection.execute("""
        SELECT COUNT(*) FROM items
        WHERE item_type = 'lost' AND status = 'approved'
    """).fetchone()[0]

    found_count = connection.execute("""
        SELECT COUNT(*) FROM items
        WHERE item_type = 'found' AND status = 'approved'
    """).fetchone()[0]

    recent_items = connection.execute("""
        SELECT id, item_type, title, category,
               location, item_date, image_filename
        FROM items
        WHERE status = 'approved'
        ORDER BY created_at DESC
        LIMIT 6
    """).fetchall()

    connection.close()

    return render_template(
        "index.html",
        lost_count=lost_count,
        found_count=found_count,
        recent_items=recent_items
    )


# --------------------------------------------------
# REPORT LOST / FOUND ITEM
# --------------------------------------------------

@app.route("/report/<item_type>", methods=["GET", "POST"])
@limiter.limit("10 per hour")
def report_item(item_type):

    if item_type not in ("lost", "found"):
        flash("Invalid report type.", "danger")
        return redirect(url_for("home"))

    if request.method == "POST":

        title = clean_text(request.form.get("title"), 100)
        category = clean_text(request.form.get("category"), 50)
        description = clean_text(request.form.get("description"), 1000)
        location = clean_text(request.form.get("location"), 150)
        item_date = clean_text(request.form.get("item_date"), 10)
        reporter_name = clean_text(request.form.get("reporter_name"), 100)
        reporter_contact = clean_text(
            request.form.get("reporter_contact"), 150
        )

        if not all([
            title, category, description, location,
            item_date, reporter_name, reporter_contact
        ]):
            flash("Please fill in all required fields.", "danger")
            return render_template(
                "report_item.html", item_type=item_type
            )

        try:
            parsed_date = date.fromisoformat(item_date)

            if parsed_date > date.today():
                raise ValueError

        except ValueError:
            flash("Please enter a valid date that is not in the future.", "danger")
            return render_template(
                "report_item.html", item_type=item_type
            )

        image_filename = None

        try:
            image_filename = save_uploaded_image(
                request.files.get("image")
            )

            connection = get_db_connection()

            connection.execute("""
                INSERT INTO items (
                    item_type, title, category, description,
                    location, item_date, image_filename,
                    reporter_name, reporter_contact
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                item_type, title, category, description,
                location, item_date, image_filename,
                reporter_name, reporter_contact
            ))

            connection.commit()
            connection.close()

            flash(
                "Your report has been submitted for admin review!",
                "success"
            )

            return redirect(url_for("home"))

        except ValueError as error:
            flash(str(error), "danger")

        except sqlite3.Error:
            if image_filename:
                image_path = os.path.join(
                    app.config["UPLOAD_FOLDER"], image_filename
                )
                if os.path.exists(image_path):
                    os.remove(image_path)

            flash("Something went wrong while saving your report.", "danger")

    return render_template(
        "report_item.html",
        item_type=item_type
    )


# --------------------------------------------------
# BROWSE ITEMS
# --------------------------------------------------

@app.route("/browse")
def browse_items():

    item_type = request.args.get("type", "").strip().lower()
    category = request.args.get("category", "").strip()
    search = request.args.get("search", "").strip()

    if item_type not in ("lost", "found"):
        item_type = ""

    query = """
        SELECT id, item_type, title, category,
               description, location, item_date,
               image_filename, created_at
        FROM items
        WHERE status = 'approved'
    """

    parameters = []

    if item_type:
        query += " AND item_type = ?"
        parameters.append(item_type)

    if category:
        query += " AND category = ?"
        parameters.append(category)

    if search:
        query += """
            AND (
                title LIKE ?
                OR description LIKE ?
                OR location LIKE ?
            )
        """

        search_term = f"%{search}%"
        parameters.extend([search_term] * 3)

    query += " ORDER BY created_at DESC"

    connection = get_db_connection()

    items = connection.execute(
        query, parameters
    ).fetchall()

    categories = connection.execute("""
        SELECT DISTINCT category
        FROM items
        WHERE status = 'approved'
        ORDER BY category
    """).fetchall()

    connection.close()

    return render_template(
        "browse_items.html",
        items=items,
        categories=categories,
        selected_type=item_type,
        selected_category=category,
        search=search
    )


# --------------------------------------------------
# ITEM DETAILS
# --------------------------------------------------

@app.route("/item/<int:item_id>")
def item_detail(item_id):

    connection = get_db_connection()

    item = connection.execute("""
        SELECT id, item_type, title, category,
               description, location, item_date,
               image_filename, status
        FROM items
        WHERE id = ? AND status = 'approved'
    """, (item_id,)).fetchone()

    connection.close()

    if not item:
        flash("This item could not be found.", "warning")
        return redirect(url_for("browse_items"))

    return render_template(
        "item_detail.html",
        item=item
    )


# --------------------------------------------------
# SUBMIT CLAIM / POSSIBLE MATCH
# --------------------------------------------------

@app.route("/claim/<int:item_id>", methods=["GET", "POST"])
@limiter.limit("5 per hour")
def submit_claim(item_id):

    connection = get_db_connection()

    item = connection.execute("""
        SELECT id, title, item_type
        FROM items
        WHERE id = ? AND status = 'approved'
    """, (item_id,)).fetchone()

    connection.close()

    if not item:
        flash("This item is no longer available.", "warning")
        return redirect(url_for("browse_items"))

    if request.method == "POST":

        claimant_name = clean_text(
            request.form.get("claimant_name"), 100
        )

        claimant_contact = clean_text(
            request.form.get("claimant_contact"), 150
        )

        claim_details = clean_text(
            request.form.get("claim_details"), 1000
        )

        if not all([
            claimant_name, claimant_contact, claim_details
        ]):
            flash("Please complete all required fields.", "danger")

        else:
            connection = get_db_connection()

            connection.execute("""
                INSERT INTO claim_requests (
                    item_id, claimant_name,
                    claimant_contact, claim_details
                )
                VALUES (?, ?, ?, ?)
            """, (
                item_id, claimant_name,
                claimant_contact, claim_details
            ))

            connection.commit()
            connection.close()

            flash(
                "Your request has been submitted for review!",
                "success"
            )

            return redirect(url_for("item_detail", item_id=item_id))

    return render_template(
        "submit_claim.html",
        item=item
    )


# --------------------------------------------------
# ADMIN LOGIN
# --------------------------------------------------

@app.route("/admin/login", methods=["GET", "POST"])
@limiter.limit("5 per minute")
def admin_login():

    if session.get("admin_logged_in"):
        return redirect(url_for("admin_dashboard"))

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        correct_username = os.environ.get("FINDIT_ADMIN_USERNAME")
        correct_password = os.environ.get("FINDIT_ADMIN_PASSWORD")

        if not correct_username or not correct_password:
            flash(
                "Admin credentials have not been configured.",
                "danger"
            )
            return render_template("admin.html")

        if (
            secrets.compare_digest(username, correct_username)
            and secrets.compare_digest(password, correct_password)
        ):
            session.clear()
            session["admin_logged_in"] = True

            flash("Welcome to the admin area!", "success")
            return redirect(url_for("admin_dashboard"))

        flash("Incorrect username or password.", "danger")

    return render_template("admin.html")


# --------------------------------------------------
# ADMIN DASHBOARD
# --------------------------------------------------

@app.route("/admin")
@admin_required
def admin_dashboard():

    connection = get_db_connection()

    items = connection.execute("""
        SELECT *
        FROM items
        ORDER BY created_at DESC
    """).fetchall()

    claims = connection.execute("""
        SELECT claim_requests.*,
               items.title AS item_title,
               items.item_type AS item_type
        FROM claim_requests
        JOIN items ON items.id = claim_requests.item_id
        ORDER BY claim_requests.created_at DESC
    """).fetchall()

    connection.close()

    return render_template(
        "admin.html",
        admin_logged_in=True,
        items=items,
        claims=claims
    )


# --------------------------------------------------
# ADMIN: UPDATE ITEM STATUS
# --------------------------------------------------

@app.route("/admin/item/<int:item_id>/<action>", methods=["POST"])
@admin_required
def update_item_status(item_id, action):

    status_options = {
        "approve": "approved",
        "reject": "rejected",
        "resolve": "resolved"
    }

    new_status = status_options.get(action)

    if not new_status:
        flash("Invalid action.", "danger")
        return redirect(url_for("admin_dashboard"))

    connection = get_db_connection()

    result = connection.execute("""
        UPDATE items
        SET status = ?
        WHERE id = ?
    """, (new_status, item_id))

    connection.commit()
    connection.close()

    if result.rowcount == 0:
        flash("Item not found.", "warning")
    else:
        flash(f"Item marked as {new_status}.", "success")

    return redirect(url_for("admin_dashboard"))


# --------------------------------------------------
# ADMIN: UPDATE CLAIM STATUS
# --------------------------------------------------

@app.route("/admin/claim/<int:claim_id>/<action>", methods=["POST"])
@admin_required
def update_claim_status(claim_id, action):

    status_options = {
        "approve": "approved",
        "reject": "rejected"
    }

    new_status = status_options.get(action)

    if not new_status:
        flash("Invalid action.", "danger")
        return redirect(url_for("admin_dashboard"))

    connection = get_db_connection()

    result = connection.execute("""
        UPDATE claim_requests
        SET status = ?
        WHERE id = ?
    """, (new_status, claim_id))

    connection.commit()
    connection.close()

    if result.rowcount == 0:
        flash("Claim request not found.", "warning")
    else:
        flash(f"Claim request marked as {new_status}.", "success")

    return redirect(url_for("admin_dashboard"))


# --------------------------------------------------
# ADMIN LOGOUT
# --------------------------------------------------

@app.route("/admin/logout", methods=["POST"])
@admin_required
def admin_logout():

    session.clear()
    flash("You have been logged out.", "success")

    return redirect(url_for("home"))


# --------------------------------------------------
# ERROR HANDLERS
# --------------------------------------------------

@app.errorhandler(404)
def page_not_found(error):
    return render_template("error.html", message="Page not found."), 404


@app.errorhandler(413)
def file_too_large(error):
    return "Image is too large. Maximum size is 5 MB.", 413


@app.errorhandler(429)
def too_many_requests(error):
    return "Too many requests. Please try again later.", 429


# --------------------------------------------------
# RUN APPLICATION
# --------------------------------------------------

if __name__ == "__main__":
    app.run(debug=True)
