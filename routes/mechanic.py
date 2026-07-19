from flask import Blueprint, flash, redirect, render_template, request, session, url_for, jsonify

mechanic_bp = Blueprint("mechanic", __name__, url_prefix="/mechanic")


from extensions import mysql


def get_mysql():
    return mysql


def login_required(f):
    from functools import wraps

    @wraps(f)
    def decorated(*args, **kwargs):
        if session.get("role") != "mechanic" or "mechanic_id" not in session:
            flash("Please login as a mechanic.", "warning")
            return redirect(url_for("auth.mechanic_login"))
        return f(*args, **kwargs)

    return decorated


@mechanic_bp.route("/dashboard")
@login_required
def dashboard():
    mysql = get_mysql()
    mechanic_id = session["mechanic_id"]
    cursor = mysql.connection.cursor()

    cursor.execute(
        "SELECT availability, latitude, longitude, experience FROM mechanics WHERE mechanic_id = %s",
        (mechanic_id,),
    )
    profile = cursor.fetchone()

    cursor.execute(
        """
        SELECT sr.request_id, sr.issue_type, sr.description, sr.latitude, sr.longitude,
               sr.status, sr.request_time, u.full_name, u.phone
        FROM service_requests sr
        JOIN users u ON sr.user_id = u.user_id
        WHERE sr.mechanic_id = %s AND sr.status IN ('Accepted', 'On The Way')
        ORDER BY sr.request_time DESC
        """,
        (mechanic_id,),
    )
    active_jobs = cursor.fetchall()

    cursor.execute(
        """
        SELECT sr.request_id, sr.issue_type, sr.status, sr.request_time, u.full_name
        FROM service_requests sr
        JOIN users u ON sr.user_id = u.user_id
        WHERE sr.mechanic_id = %s
        ORDER BY sr.request_time DESC LIMIT 10
        """,
        (mechanic_id,),
    )
    recent_jobs = cursor.fetchall()

    cursor.execute(
        "SELECT COUNT(*) FROM service_requests WHERE mechanic_id = %s AND status = 'Completed'",
        (mechanic_id,),
    )
    completed_count = cursor.fetchone()[0]

    cursor.close()
    return render_template(
        "mechanic_dashboard.html",
        profile=profile,
        active_jobs=active_jobs,
        recent_jobs=recent_jobs,
        completed_count=completed_count,
    )


@mechanic_bp.route("/update-location", methods=["POST"])
@login_required
def update_location():
    latitude = request.form.get("latitude")
    longitude = request.form.get("longitude")
    if not latitude or not longitude:
        flash("Location required.", "danger")
        return redirect(url_for("mechanic.dashboard"))

    mysql = get_mysql()
    cursor = mysql.connection.cursor()
    cursor.execute(
        "UPDATE mechanics SET latitude = %s, longitude = %s WHERE mechanic_id = %s",
        (latitude, longitude, session["mechanic_id"]),
    )
    mysql.connection.commit()
    cursor.close()
    flash("Location updated successfully.", "success")
    return redirect(url_for("mechanic.dashboard"))


@mechanic_bp.route("/toggle-availability", methods=["POST"])
@login_required
def toggle_availability():
    mysql = get_mysql()
    cursor = mysql.connection.cursor()
    cursor.execute("SELECT availability FROM mechanics WHERE mechanic_id = %s", (session["mechanic_id"],))
    current = cursor.fetchone()[0]
    new_status = "Busy" if current == "Available" else "Available"
    cursor.execute(
        "UPDATE mechanics SET availability = %s WHERE mechanic_id = %s",
        (new_status, session["mechanic_id"]),
    )
    mysql.connection.commit()
    cursor.close()
    flash(f"Status changed to {new_status}.", "success")
    return redirect(url_for("mechanic.dashboard"))


@mechanic_bp.route("/job/<int:request_id>/status", methods=["POST"])
@login_required
def update_job_status(request_id):
    new_status = request.form.get("status")
    valid = ("Accepted", "On The Way", "Completed", "Cancelled")
    if new_status not in valid:
        flash("Invalid status.", "danger")
        return redirect(url_for("mechanic.dashboard"))

    mysql = get_mysql()
    cursor = mysql.connection.cursor()
    cursor.execute(
        "SELECT mechanic_id FROM service_requests WHERE request_id = %s",
        (request_id,),
    )
    row = cursor.fetchone()
    if not row or row[0] != session["mechanic_id"]:
        cursor.close()
        flash("Unauthorized.", "danger")
        return redirect(url_for("mechanic.dashboard"))

    if new_status == "Completed":
        cursor.execute(
            "UPDATE service_requests SET status = %s, completed_at = NOW() WHERE request_id = %s",
            (new_status, request_id),
        )
        cursor.execute(
            "UPDATE mechanics SET availability = 'Available' WHERE mechanic_id = %s",
            (session["mechanic_id"],),
        )
    else:
        cursor.execute(
            "UPDATE service_requests SET status = %s WHERE request_id = %s",
            (new_status, request_id),
        )

    mysql.connection.commit()
    cursor.close()
    flash(f"Job status updated to {new_status}.", "success")
    return redirect(url_for("mechanic.dashboard"))


@mechanic_bp.route("/pending")
@login_required
def pending_requests():
    mysql = get_mysql()
    cursor = mysql.connection.cursor()
    cursor.execute(
        """
        SELECT sr.request_id, sr.issue_type, sr.description, sr.latitude, sr.longitude,
               sr.status, sr.request_time, u.full_name, u.phone
        FROM service_requests sr
        JOIN users u ON sr.user_id = u.user_id
        WHERE sr.status = 'Pending' AND sr.mechanic_id IS NULL
        ORDER BY sr.request_time ASC
        """
    )
    pending = cursor.fetchall()
    cursor.close()
    return render_template("mechanic_dashboard.html", pending_only=pending)


@mechanic_bp.route("/accept/<int:request_id>", methods=["POST"])
@login_required
def accept_request(request_id):
    mysql = get_mysql()
    cursor = mysql.connection.cursor()
    cursor.execute(
        "SELECT status, mechanic_id FROM service_requests WHERE request_id = %s",
        (request_id,),
    )
    row = cursor.fetchone()
    if not row or row[0] != "Pending":
        cursor.close()
        flash("Request no longer available.", "danger")
        return redirect(url_for("mechanic.dashboard"))

    cursor.execute(
        "UPDATE service_requests SET mechanic_id = %s, status = 'Accepted' WHERE request_id = %s",
        (session["mechanic_id"], request_id),
    )
    cursor.execute(
        "UPDATE mechanics SET availability = 'Busy' WHERE mechanic_id = %s",
        (session["mechanic_id"],),
    )
    mysql.connection.commit()
    cursor.close()
    flash("Request accepted!", "success")
    return redirect(url_for("mechanic.dashboard"))
