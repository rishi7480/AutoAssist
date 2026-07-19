from flask import Flask, render_template

import config
from extensions import mysql
from routes.auth import auth_bp
from routes.user import user_bp
from routes.mechanic import mechanic_bp
from routes.admin import admin_bp

app = Flask(__name__)
app.secret_key = config.SECRET_KEY

app.config["MYSQL_HOST"] = config.MYSQL_HOST
app.config["MYSQL_USER"] = config.MYSQL_USER
app.config["MYSQL_PASSWORD"] = config.MYSQL_PASSWORD
app.config["MYSQL_DB"] = config.MYSQL_DB

mysql.init_app(app)

app.register_blueprint(auth_bp)
app.register_blueprint(user_bp)
app.register_blueprint(mechanic_bp)
app.register_blueprint(admin_bp)


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/services")
def services():
    return render_template("services.html")


@app.route("/contact")
def contact():
    return render_template("contact.html")


@app.context_processor
def inject_globals():
    from flask import session
    return dict(session=session)


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
