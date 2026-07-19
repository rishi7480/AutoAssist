from datetime import datetime

from flask import Blueprint, flash, redirect, render_template, request, session, url_for

import config
from utils import generate_otp, get_otp_expiry

auth_bp = Blueprint("auth", __name__)


from extensions import mysql


def get_mysql():
    return mysql


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "").strip()
        mysql = get_mysql()
        cursor = mysql.connection.cursor()
        cursor.execute("SELECT user_id, full_name, phone, password FROM users WHERE phone = %s", (phone,))
        user = cursor.fetchone()
        cursor.close()

        if user and user[3] == password:
            session.clear()
            session["user_id"] = user[0]
            session["user_name"] = user[1]
            session["role"] = "user"
            flash("Login successful!", "success")
            return redirect(url_for("user.dashboard"))
        flash("Invalid phone number or password.", "danger")

    return render_template("login.html", role="user")


@auth_bp.route("/login/otp", methods=["GET", "POST"])
def login_otp():
    mysql = get_mysql()

    if request.method == "POST":
        step = request.form.get("step", "send")

        if step == "send":
            phone = request.form.get("phone", "").strip()
            cursor = mysql.connection.cursor()
            cursor.execute("SELECT user_id FROM users WHERE phone = %s", (phone,))
            if not cursor.fetchone():
                cursor.close()
                flash("Phone number not registered.", "danger")
                return render_template("login.html", role="user", otp_mode=True)

            otp = generate_otp()
            expires = get_otp_expiry()
            cursor.execute(
                "INSERT INTO otp_codes (phone, otp_code, role, expires_at) VALUES (%s, %s, 'user', %s)",
                (phone, otp, expires),
            )
            mysql.connection.commit()
            cursor.close()
            session["otp_phone"] = phone
            session["otp_role"] = "user"
            if config.DEMO_OTP_DISPLAY:
                flash(f"Demo OTP: {otp}", "info")
            flash("OTP sent to your mobile number.", "success")
            return render_template("login.html", role="user", otp_mode=True, phone=phone, verify_otp=True)

        phone = session.get("otp_phone") or request.form.get("phone", "").strip()
        otp_entered = request.form.get("otp", "").strip()
        cursor = mysql.connection.cursor()
        cursor.execute(
            """
            SELECT otp_id FROM otp_codes
            WHERE phone = %s AND otp_code = %s AND role = 'user'
              AND is_used = 0 AND expires_at > NOW()
            ORDER BY created_at DESC LIMIT 1
            """,
            (phone, otp_entered),
        )
        otp_row = cursor.fetchone()

        if not otp_row:
            cursor.close()
            flash("Invalid or expired OTP.", "danger")
            return render_template("login.html", role="user", otp_mode=True, phone=phone, verify_otp=True)

        cursor.execute("UPDATE otp_codes SET is_used = 1 WHERE otp_id = %s", (otp_row[0],))
        cursor.execute("SELECT user_id, full_name FROM users WHERE phone = %s", (phone,))
        user = cursor.fetchone()
        mysql.connection.commit()
        cursor.close()

        session.clear()
        session["user_id"] = user[0]
        session["user_name"] = user[1]
        session["role"] = "user"
        flash("Login successful!", "success")
        return redirect(url_for("user.dashboard"))

    return render_template("login.html", role="user", otp_mode=True)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    mysql = get_mysql()

    if request.method == "POST":
        step = request.form.get("step", "details")

        if step == "send_otp":
            phone = request.form.get("phone", "").strip()
            cursor = mysql.connection.cursor()
            cursor.execute("SELECT user_id FROM users WHERE phone = %s", (phone,))
            if cursor.fetchone():
                cursor.close()
                flash("Phone number already registered.", "danger")
                return render_template("register.html", role="user")

            otp = generate_otp()
            expires = get_otp_expiry()
            cursor.execute(
                "INSERT INTO otp_codes (phone, otp_code, role, expires_at) VALUES (%s, %s, 'user', %s)",
                (phone, otp, expires),
            )
            mysql.connection.commit()
            cursor.close()
            session["reg_phone"] = phone
            session["reg_fullname"] = request.form.get("fullname", "").strip()
            session["reg_email"] = request.form.get("email", "").strip()
            session["reg_password"] = request.form.get("password", "").strip()
            if config.DEMO_OTP_DISPLAY:
                flash(f"Demo OTP: {otp}", "info")
            flash("OTP sent! Enter it to complete registration.", "success")
            return render_template("register.html", role="user", verify_otp=True, phone=phone)

        otp_entered = request.form.get("otp", "").strip()
        phone = session.get("reg_phone", "")
        cursor = mysql.connection.cursor()
        cursor.execute(
            """
            SELECT otp_id FROM otp_codes
            WHERE phone = %s AND otp_code = %s AND role = 'user'
              AND is_used = 0 AND expires_at > NOW()
            ORDER BY created_at DESC LIMIT 1
            """,
            (phone, otp_entered),
        )
        otp_row = cursor.fetchone()

        if not otp_row:
            cursor.close()
            flash("Invalid or expired OTP.", "danger")
            return render_template("register.html", role="user", verify_otp=True, phone=phone)

        cursor.execute("UPDATE otp_codes SET is_used = 1 WHERE otp_id = %s", (otp_row[0],))
        cursor.execute(
            """
            INSERT INTO users (full_name, email, phone, password, is_verified)
            VALUES (%s, %s, %s, %s, 1)
            """,
            (
                session.get("reg_fullname"),
                session.get("reg_email") or None,
                phone,
                session.get("reg_password"),
            ),
        )
        mysql.connection.commit()
        cursor.close()
        session.pop("reg_phone", None)
        session.pop("reg_fullname", None)
        session.pop("reg_email", None)
        session.pop("reg_password", None)
        flash("Registration successful! Please login.", "success")
        return redirect(url_for("auth.login"))

    return render_template("register.html", role="user")


@auth_bp.route("/mechanic/login", methods=["GET", "POST"])
def mechanic_login():
    if request.method == "POST":
        phone = request.form.get("phone", "").strip()
        password = request.form.get("password", "").strip()
        mysql = get_mysql()
        cursor = mysql.connection.cursor()
        cursor.execute(
            "SELECT mechanic_id, full_name, phone, password FROM mechanics WHERE phone = %s",
            (phone,),
        )
        mechanic = cursor.fetchone()
        cursor.close()

        if mechanic and mechanic[3] == password:
            session.clear()
            session["mechanic_id"] = mechanic[0]
            session["mechanic_name"] = mechanic[1]
            session["role"] = "mechanic"
            flash("Login successful!", "success")
            return redirect(url_for("mechanic.dashboard"))
        flash("Invalid phone number or password.", "danger")

    return render_template("login.html", role="mechanic")


@auth_bp.route("/mechanic/login/otp", methods=["GET", "POST"])
def mechanic_login_otp():
    mysql = get_mysql()

    if request.method == "POST":
        step = request.form.get("step", "send")

        if step == "send":
            phone = request.form.get("phone", "").strip()
            cursor = mysql.connection.cursor()
            cursor.execute("SELECT mechanic_id FROM mechanics WHERE phone = %s", (phone,))
            if not cursor.fetchone():
                cursor.close()
                flash("Phone number not registered.", "danger")
                return render_template("login.html", role="mechanic", otp_mode=True)

            otp = generate_otp()
            expires = get_otp_expiry()
            cursor.execute(
                "INSERT INTO otp_codes (phone, otp_code, role, expires_at) VALUES (%s, %s, 'mechanic', %s)",
                (phone, otp, expires),
            )
            mysql.connection.commit()
            cursor.close()
            session["otp_phone"] = phone
            session["otp_role"] = "mechanic"
            if config.DEMO_OTP_DISPLAY:
                flash(f"Demo OTP: {otp}", "info")
            flash("OTP sent to your mobile number.", "success")
            return render_template("login.html", role="mechanic", otp_mode=True, phone=phone, verify_otp=True)

        phone = session.get("otp_phone") or request.form.get("phone", "").strip()
        otp_entered = request.form.get("otp", "").strip()
        cursor = mysql.connection.cursor()
        cursor.execute(
            """
            SELECT otp_id FROM otp_codes
            WHERE phone = %s AND otp_code = %s AND role = 'mechanic'
              AND is_used = 0 AND expires_at > NOW()
            ORDER BY created_at DESC LIMIT 1
            """,
            (phone, otp_entered),
        )
        otp_row = cursor.fetchone()

        if not otp_row:
            cursor.close()
            flash("Invalid or expired OTP.", "danger")
            return render_template("login.html", role="mechanic", otp_mode=True, phone=phone, verify_otp=True)

        cursor.execute("UPDATE otp_codes SET is_used = 1 WHERE otp_id = %s", (otp_row[0],))
        cursor.execute("SELECT mechanic_id, full_name FROM mechanics WHERE phone = %s", (phone,))
        mechanic = cursor.fetchone()
        mysql.connection.commit()
        cursor.close()

        session.clear()
        session["mechanic_id"] = mechanic[0]
        session["mechanic_name"] = mechanic[1]
        session["role"] = "mechanic"
        flash("Login successful!", "success")
        return redirect(url_for("mechanic.dashboard"))

    return render_template("login.html", role="mechanic", otp_mode=True)


@auth_bp.route("/mechanic/register", methods=["GET", "POST"])
def mechanic_register():
    mysql = get_mysql()

    if request.method == "POST":
        step = request.form.get("step", "details")

        if step == "send_otp":
            phone = request.form.get("phone", "").strip()
            cursor = mysql.connection.cursor()
            cursor.execute("SELECT mechanic_id FROM mechanics WHERE phone = %s", (phone,))
            if cursor.fetchone():
                cursor.close()
                flash("Phone number already registered.", "danger")
                return render_template("register.html", role="mechanic")

            otp = generate_otp()
            expires = get_otp_expiry()
            cursor.execute(
                "INSERT INTO otp_codes (phone, otp_code, role, expires_at) VALUES (%s, %s, 'mechanic', %s)",
                (phone, otp, expires),
            )
            mysql.connection.commit()
            cursor.close()
            session["reg_phone"] = phone
            session["reg_fullname"] = request.form.get("fullname", "").strip()
            session["reg_email"] = request.form.get("email", "").strip()
            session["reg_password"] = request.form.get("password", "").strip()
            session["reg_experience"] = request.form.get("experience", 0)
            if config.DEMO_OTP_DISPLAY:
                flash(f"Demo OTP: {otp}", "info")
            flash("OTP sent! Enter it to complete registration.", "success")
            return render_template("register.html", role="mechanic", verify_otp=True, phone=phone)

        otp_entered = request.form.get("otp", "").strip()
        phone = session.get("reg_phone", "")
        cursor = mysql.connection.cursor()
        cursor.execute(
            """
            SELECT otp_id FROM otp_codes
            WHERE phone = %s AND otp_code = %s AND role = 'mechanic'
              AND is_used = 0 AND expires_at > NOW()
            ORDER BY created_at DESC LIMIT 1
            """,
            (phone, otp_entered),
        )
        otp_row = cursor.fetchone()

        if not otp_row:
            cursor.close()
            flash("Invalid or expired OTP.", "danger")
            return render_template("register.html", role="mechanic", verify_otp=True, phone=phone)

        cursor.execute("UPDATE otp_codes SET is_used = 1 WHERE otp_id = %s", (otp_row[0],))
        cursor.execute(
            """
            INSERT INTO mechanics (full_name, email, phone, password, experience, is_verified)
            VALUES (%s, %s, %s, %s, %s, 1)
            """,
            (
                session.get("reg_fullname"),
                session.get("reg_email") or None,
                phone,
                session.get("reg_password"),
                session.get("reg_experience", 0),
            ),
        )
        mysql.connection.commit()
        cursor.close()
        for key in ("reg_phone", "reg_fullname", "reg_email", "reg_password", "reg_experience"):
            session.pop(key, None)
        flash("Registration successful! Please login.", "success")
        return redirect(url_for("auth.mechanic_login"))

    return render_template("register.html", role="mechanic")


@auth_bp.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()
        mysql = get_mysql()
        cursor = mysql.connection.cursor()
        cursor.execute("SELECT admin_id, username FROM admin WHERE username = %s AND password = %s", (username, password))
        admin = cursor.fetchone()
        cursor.close()

        if admin:
            session.clear()
            session["admin_id"] = admin[0]
            session["admin_name"] = admin[1]
            session["role"] = "admin"
            flash("Admin login successful!", "success")
            return redirect(url_for("admin.dashboard"))
        flash("Invalid admin credentials.", "danger")

    return render_template("admin_login.html")


@auth_bp.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("home"))
