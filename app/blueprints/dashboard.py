from datetime import date, timedelta
from flask import Blueprint, render_template
from app.database import get_db

dashboard_bp = Blueprint('dashboard', __name__)


@dashboard_bp.route('/')
def index():
    db = get_db()
    today = date.today().isoformat()
    week_ahead = (date.today() + timedelta(days=7)).isoformat()

    total_properties = db.execute("SELECT COUNT(*) AS cnt FROM properties").fetchone()['cnt']

    total_rooms = db.execute(
        "SELECT COUNT(*) AS cnt FROM rooms WHERE is_active=1"
    ).fetchone()['cnt']

    occupied_tonight = db.execute(
        "SELECT COUNT(DISTINCT room_id) AS cnt FROM bookings WHERE check_in <= ? AND check_out > ?",
        [today, today]
    ).fetchone()['cnt']

    upcoming_checkins = db.execute(
        "SELECT COUNT(*) AS cnt FROM bookings WHERE check_in BETWEEN ? AND ?",
        [today, week_ahead]
    ).fetchone()['cnt']

    outstanding_total = db.execute(
        "SELECT COALESCE(SUM(cost), 0) AS total FROM bookings WHERE payment_received=0"
    ).fetchone()['total']

    upcoming = db.execute(
        """SELECT b.id, b.check_in, b.check_out, g.name AS guest_name,
                  r.name AS room_name, p.name AS property_name
           FROM bookings b
           JOIN guests g ON g.id = b.guest_id
           JOIN rooms r ON r.id = b.room_id
           JOIN properties p ON p.id = r.property_id
           WHERE b.check_in BETWEEN ? AND ?
           ORDER BY b.check_in
           LIMIT 10""",
        [today, week_ahead]
    ).fetchall()

    return render_template(
        'dashboard/index.html',
        total_properties=total_properties,
        total_rooms=total_rooms,
        occupied_tonight=occupied_tonight,
        upcoming_checkins=upcoming_checkins,
        outstanding_total=outstanding_total,
        upcoming=upcoming,
    )
