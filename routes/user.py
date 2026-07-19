from flask import Blueprint, flash, redirect, render_template, request, session, url_for, jsonify

from utils import find_nearest_mechanic

user_bp = Blueprint("user", __name__, url_prefix="/user")


from extensions import mysql


def get_mysql():
    return mysql


def login_required(f):
    from functools import wraps

    @wraps(f)
    def decorated(*args, **kwargs):
        if session.get("role") != "user" or "user_id" not in session:
            flash("Please login as a user.", "warning")
            return redirect(url_for("auth.login"))
        return f(*args, **kwargs)

    return decorated


@user_bp.route("/dashboard")
@login_required
def dashboard():
    mysql = get_mysql()
    cursor = mysql.connection.cursor()
    cursor.execute(
        """
        SELECT request_id, issue_type, status, request_time
        FROM service_requests
        WHERE user_id = %s
        ORDER BY request_time DESC LIMIT 5
        """,
        (session["user_id"],),
    )
    recent_requests = cursor.fetchall()
    cursor.execute(
        "SELECT COUNT(*) FROM service_requests WHERE user_id = %s AND status = 'Completed'",
        (session["user_id"],),
    )
    completed_count = cursor.fetchone()[0]
    cursor.execute(
        "SELECT COUNT(*) FROM service_requests WHERE user_id = %s AND status IN ('Pending','Accepted','On The Way')",
        (session["user_id"],),
    )
    active_count = cursor.fetchone()[0]
    cursor.close()
    return render_template(
        "dashboard.html",
        recent_requests=recent_requests,
        completed_count=completed_count,
        active_count=active_count,
    )


@user_bp.route("/request", methods=["GET", "POST"])
@login_required
def request_repair():
    mysql = get_mysql()

    if request.method == "POST":
        issue_type = request.form.get("issue_type", "").strip()
        description = request.form.get("description", "").strip()
        latitude = request.form.get("latitude")
        longitude = request.form.get("longitude")

        if not latitude or not longitude:
            flash("Please allow location access to submit a request.", "danger")
            return render_template("request.html")

        nearest = find_nearest_mechanic(mysql, latitude, longitude)
        mechanic_id = nearest["mechanic_id"] if nearest else None

        cursor = mysql.connection.cursor()
        cursor.execute(
            """
            INSERT INTO service_requests (user_id, mechanic_id, issue_type, description, latitude, longitude, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (
                session["user_id"],
                mechanic_id,
                issue_type,
                description,
                latitude,
                longitude,
                "Accepted" if mechanic_id else "Pending",
            ),
        )
        request_id = cursor.lastrowid

        if mechanic_id:
            cursor.execute("UPDATE mechanics SET availability = 'Busy' WHERE mechanic_id = %s", (mechanic_id,))

        mysql.connection.commit()
        cursor.close()

        if nearest:
            flash(
                f"Mechanic {nearest['full_name']} assigned! Distance: {nearest['distance_km']} km",
                "success",
            )
        else:
            flash("Request submitted. Waiting for mechanic assignment.", "warning")

        return redirect(url_for("user.tracking", request_id=request_id))

    return render_template("request.html")


@user_bp.route("/tracking/<int:request_id>")
@login_required
def tracking(request_id):
    mysql = get_mysql()
    cursor = mysql.connection.cursor()
    cursor.execute(
        """
        SELECT sr.request_id, sr.issue_type, sr.description, sr.latitude, sr.longitude,
               sr.status, sr.request_time, m.full_name, m.phone, m.latitude, m.longitude
        FROM service_requests sr
        LEFT JOIN mechanics m ON sr.mechanic_id = m.mechanic_id
        WHERE sr.request_id = %s AND sr.user_id = %s
        """,
        (request_id, session["user_id"]),
    )
    req = cursor.fetchone()
    cursor.close()

    if not req:
        flash("Request not found.", "danger")
        return redirect(url_for("user.dashboard"))

    return render_template("tracking.html", req=req)


@user_bp.route("/tracking/<int:request_id>/status")
@login_required
def tracking_status(request_id):
    mysql = get_mysql()
    cursor = mysql.connection.cursor()
    cursor.execute(
        """
        SELECT sr.status, sr.request_time, m.full_name, m.phone, m.latitude, m.longitude
        FROM service_requests sr
        LEFT JOIN mechanics m ON sr.mechanic_id = m.mechanic_id
        WHERE sr.request_id = %s AND sr.user_id = %s
        """,
        (request_id, session["user_id"]),
    )
    row = cursor.fetchone()
    cursor.close()

    if not row:
        return jsonify({"error": "Not found"}), 404

    return jsonify({
        "status": row[0],
        "request_time": str(row[1]),
        "mechanic_name": row[2],
        "mechanic_phone": row[3],
        "mechanic_lat": float(row[4]) if row[4] else None,
        "mechanic_lng": float(row[5]) if row[5] else None,
    })


@user_bp.route("/history")
@login_required
def history():
    mysql = get_mysql()
    cursor = mysql.connection.cursor()
    cursor.execute(
        """
        SELECT sr.request_id, sr.issue_type, sr.description, sr.status, sr.request_time,
               sr.completed_at, m.full_name, f.rating, f.comments
        FROM service_requests sr
        LEFT JOIN mechanics m ON sr.mechanic_id = m.mechanic_id
        LEFT JOIN feedback f ON sr.request_id = f.request_id
        WHERE sr.user_id = %s
        ORDER BY sr.request_time DESC
        """,
        (session["user_id"],),
    )
    history_rows = cursor.fetchall()
    cursor.close()
    return render_template("history.html", history_rows=history_rows)


@user_bp.route("/feedback/<int:request_id>", methods=["POST"])
@login_required
def submit_feedback(request_id):
    rating = request.form.get("rating")
    comments = request.form.get("comments", "").strip()
    mysql = get_mysql()
    cursor = mysql.connection.cursor()
    cursor.execute(
        "SELECT request_id FROM service_requests WHERE request_id = %s AND user_id = %s AND status = 'Completed'",
        (request_id, session["user_id"]),
    )
    if not cursor.fetchone():
        cursor.close()
        flash("Invalid request for feedback.", "danger")
        return redirect(url_for("user.history"))

    cursor.execute(
        "INSERT INTO feedback (request_id, rating, comments) VALUES (%s, %s, %s)",
        (request_id, rating, comments),
    )
    mysql.connection.commit()
    cursor.close()
    flash("Thank you for your feedback!", "success")
    return redirect(url_for("user.history"))
