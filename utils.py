import math
import random
from datetime import datetime, timedelta

import config


def generate_otp():
    return str(random.randint(100000, 999999))


def get_otp_expiry():
    return datetime.now() + timedelta(minutes=config.OTP_EXPIRY_MINUTES)


def haversine_distance(lat1, lon1, lat2, lon2):
    """Calculate distance in km between two GPS coordinates."""
    R = 6371
    lat1, lon1, lat2, lon2 = map(math.radians, [float(lat1), float(lon1), float(lat2), float(lon2)])
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    a = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    c = 2 * math.asin(math.sqrt(a))
    return round(R * c, 2)


def find_nearest_mechanic(mysql, user_lat, user_lon):
    """Find the nearest available mechanic."""
    cursor = mysql.connection.cursor()
    cursor.execute("""
        SELECT mechanic_id, full_name, phone, latitude, longitude, experience
        FROM mechanics
        WHERE availability = 'Available'
          AND latitude IS NOT NULL
          AND longitude IS NOT NULL
          AND is_verified = 1
    """)
    mechanics = cursor.fetchall()
    cursor.close()

    if not mechanics:
        return None

    nearest = None
    min_distance = float("inf")

    for m in mechanics:
        dist = haversine_distance(user_lat, user_lon, m[3], m[4])
        if dist < min_distance:
            min_distance = dist
            nearest = {
                "mechanic_id": m[0],
                "full_name": m[1],
                "phone": m[2],
                "latitude": float(m[3]),
                "longitude": float(m[4]),
                "experience": m[5],
                "distance_km": dist,
            }

    return nearest
