import os
import math
from dotenv import load_dotenv

load_dotenv()


def haversine(lat1, lon1, lat2, lon2):

    radius = 6371000

    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)

    delta_lat = math.radians(lat2 - lat1)
    delta_lon = math.radians(lon2 - lon1)

    a = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(phi1)
        * math.cos(phi2)
        * math.sin(delta_lon / 2) ** 2
    )

    a = max(0, min(1, a))

    return radius * 2 * math.atan2(
        math.sqrt(a),
        math.sqrt(1 - a)
    )


def check_location(lat, lon):

    allowed_lat = float(os.environ["ALLOWED_LAT"])
    allowed_lon = float(os.environ["ALLOWED_LON"])
    allowed_radius = float(os.getenv("ALLOWED_RADIUS", "100"))

    distance = haversine(
        allowed_lat,
        allowed_lon,
        lat,
        lon
    )

    return distance <= allowed_radius, distance
