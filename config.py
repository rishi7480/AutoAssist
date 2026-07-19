import os
from dotenv import load_dotenv

load_dotenv()

MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
MYSQL_USER = os.getenv("MYSQL_USER", "root")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "root")
MYSQL_DB = os.getenv("MYSQL_DB", "autoassist")

SECRET_KEY = os.getenv("SECRET_KEY", "autoassist_secret_key_change_in_production")

# OTP expires in 10 minutes
OTP_EXPIRY_MINUTES = 10

# For demo: show OTP in flash messages (set False in production with real SMS API)
DEMO_OTP_DISPLAY = True
