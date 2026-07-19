from flask import Blueprint, flash, redirect, render_template, request, session, url_for

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


from extensions import mysql


def get_mysql():
    return mysql


def login_required(f):
    from functools import wraps

    @wraps(f)
    def decorated(*args, **kwargs):
        if session.get("role") != "admin" or "admin_id" not in session:
            flash("Please login as admin.", "warning")
            return redirect(url_for("auth.admin_login"))
        return f(*args, **kwargs)

    return decorated


@admin_bp.route("/dashboard")
@login_required
def dashboard():
    mysql = get_mysql()
    cursor = mysql.connection.cursor()

    cursor.execute("SELECT COUNT(*) FROM users")
    total_users = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM mechanics")
    total_mechanics = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM service_requests")
    total_requests = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM service_requests WHERE status = 'Completed'")
    completed_requests = cursor.fetchone()[0]

    cursor.execute("SELECT COUNT(*) FROM service_requests WHERE status IN ('Pending','Accepted','On The Way')")
    active_requests = cursor.fetchone()[0]

    cursor.execute(
        """
        SELECT sr.request_id, u.full_name, m.full_name, sr.issue_type, sr.status, sr.request_time
        FROM service_requests sr
        JOIN users u ON sr.user_id = u.user_id
        LEFT JOIN mechanics m ON sr.mechanic_id = m.mechanic_id
        ORDER BY sr.request_time DESC LIMIT 20
        """
    )
    recent_requests = cursor.fetchall()

    cursor.execute(
        """
        SELECT issue_type, COUNT(*) as cnt
        FROM service_requests
        GROUP BY issue_type
        ORDER BY cnt DESC
        """
    )
    issue_stats = cursor.fetchall()

    cursor.execute(
        """
        SELECT m.full_name, m.phone, m.availability, m.experience,
               COUNT(sr.request_id) as job_count
        FROM mechanics m
        LEFT JOIN service_requests sr ON m.mechanic_id = sr.mechanic_id
        GROUP BY m.mechanic_id
        ORDER BY job_count DESC
        """
    )
    mechanics_list = cursor.fetchall()

    cursor.execute(
        """
        SELECT u.full_name, u.phone, u.email, u.created_at,
               COUNT(sr.request_id) as request_count
        FROM users u
        LEFT JOIN service_requests sr ON u.user_id = sr.user_id
        GROUP BY u.user_id
        ORDER BY u.created_at DESC
        """
    )
    users_list = cursor.fetchall()

    cursor.close()
    return render_template(
        "admin_dashboard.html",
        total_users=total_users,
        total_mechanics=total_mechanics,
        total_requests=total_requests,
        completed_requests=completed_requests,
        active_requests=active_requests,
        recent_requests=recent_requests,
        issue_stats=issue_stats,
        mechanics_list=mechanics_list,
        users_list=users_list,
    )


@admin_bp.route("/reports")
@login_required
def reports():
    mysql = get_mysql()
    cursor = mysql.connection.cursor()

    cursor.execute(
        """
        SELECT DATE(request_time) as day, COUNT(*) as total,
               SUM(CASE WHEN status = 'Completed' THEN 1 ELSE 0 END) as completed
        FROM service_requests
        GROUP BY DATE(request_time)
        ORDER BY day DESC LIMIT 30
        """
    )
    daily_stats = cursor.fetchall()

    cursor.execute(
        """
        SELECT AVG(f.rating) as avg_rating, COUNT(f.feedback_id) as total_feedback
        FROM feedback f
        """
    )
    feedback_stats = cursor.fetchone()

    cursor.execute(
        """
        SELECT sr.request_id, u.full_name, m.full_name, f.rating, f.comments, f.created_at
        FROM feedback f
        JOIN service_requests sr ON f.request_id = sr.request_id
        JOIN users u ON sr.user_id = u.user_id
        LEFT JOIN mechanics m ON sr.mechanic_id = m.mechanic_id
        ORDER BY f.created_at DESC
        """
    )
    feedback_list = cursor.fetchall()

    cursor.close()
    return render_template(
        "admin_dashboard.html",
        reports_mode=True,
        daily_stats=daily_stats,
        feedback_stats=feedback_stats,
        feedback_list=feedback_list,
    )
