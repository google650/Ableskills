from datetime import date

from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from app.database import get_db

bookings_bp = Blueprint('bookings', __name__)


@bookings_bp.route('/')
def index():
    db = get_db()
    bookings = db.execute(
        """SELECT b.*, g.name AS guest_name, r.name AS room_name, r.nightly_rate,
                  p.name AS property_name,
                  CAST(julianday(b.check_out) - julianday(b.check_in) AS INTEGER) AS nights
           FROM bookings b
           JOIN guests g ON g.id = b.guest_id
           JOIN rooms r ON r.id = b.room_id
           JOIN properties p ON p.id = r.property_id
           ORDER BY b.check_in DESC"""
    ).fetchall()
    return render_template('bookings/index.html', bookings=bookings)


@bookings_bp.route('/add', methods=['GET', 'POST'])
def add():
    db = get_db()

    if request.method == 'POST':
        guest_id = request.form.get('guest_id', '').strip()
        room_id = request.form.get('room_id', '').strip()
        check_in = request.form.get('check_in', '').strip()
        check_out = request.form.get('check_out', '').strip()
        cost_raw = request.form.get('cost', '').strip()
        payment_received = 1 if request.form.get('payment_received') else 0
        notes = request.form.get('notes', '').strip()

        errors, cost = _validate_booking(
            guest_id, room_id, check_in, check_out, cost_raw, booking_id=None
        )
        if errors:
            for e in errors:
                flash(e, 'error')
            return render_template(
                'bookings/form.html', booking=None, form=request.form,
                guests=_get_guests(db), properties=_get_properties_with_rooms(db)
            )

        db.execute(
            """INSERT INTO bookings
                   (guest_id, room_id, check_in, check_out, cost, payment_received, notes)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            [int(guest_id), int(room_id), check_in, check_out, cost, payment_received, notes]
        )
        db.commit()
        flash('Booking created successfully.', 'success')
        return redirect(url_for('bookings.index'))

    return render_template(
        'bookings/form.html', booking=None, form={'payment_received': None},
        guests=_get_guests(db), properties=_get_properties_with_rooms(db)
    )


@bookings_bp.route('/<int:booking_id>/edit', methods=['GET', 'POST'])
def edit(booking_id):
    db = get_db()
    booking = db.execute("SELECT * FROM bookings WHERE id=?", [booking_id]).fetchone()
    if booking is None:
        flash('Booking not found.', 'error')
        return redirect(url_for('bookings.index'))

    if request.method == 'POST':
        guest_id = request.form.get('guest_id', '').strip()
        room_id = request.form.get('room_id', '').strip()
        check_in = request.form.get('check_in', '').strip()
        check_out = request.form.get('check_out', '').strip()
        cost_raw = request.form.get('cost', '').strip()
        payment_received = 1 if request.form.get('payment_received') else 0
        notes = request.form.get('notes', '').strip()

        errors, cost = _validate_booking(
            guest_id, room_id, check_in, check_out, cost_raw, booking_id=booking_id
        )
        if errors:
            for e in errors:
                flash(e, 'error')
            return render_template(
                'bookings/form.html', booking=booking, form=request.form,
                guests=_get_guests(db), properties=_get_properties_with_rooms(db)
            )

        db.execute(
            """UPDATE bookings
               SET guest_id=?, room_id=?, check_in=?, check_out=?, cost=?,
                   payment_received=?, notes=?, updated_at=datetime('now')
               WHERE id=?""",
            [int(guest_id), int(room_id), check_in, check_out, cost,
             payment_received, notes, booking_id]
        )
        db.commit()
        flash('Booking updated successfully.', 'success')
        return redirect(url_for('bookings.index'))

    return render_template(
        'bookings/form.html', booking=booking, form=dict(booking),
        guests=_get_guests(db), properties=_get_properties_with_rooms(db)
    )


@bookings_bp.route('/<int:booking_id>/delete', methods=['POST'])
def delete(booking_id):
    db = get_db()
    booking = db.execute("SELECT * FROM bookings WHERE id=?", [booking_id]).fetchone()
    if booking is None:
        flash('Booking not found.', 'error')
        return redirect(url_for('bookings.index'))

    db.execute("DELETE FROM bookings WHERE id=?", [booking_id])
    db.commit()
    flash('Booking deleted.', 'success')
    return redirect(url_for('bookings.index'))


@bookings_bp.route('/<int:booking_id>/toggle-payment', methods=['POST'])
def toggle_payment(booking_id):
    db = get_db()
    booking = db.execute("SELECT * FROM bookings WHERE id=?", [booking_id]).fetchone()
    if booking is None:
        return jsonify({'error': 'Not found'}), 404

    new_state = 0 if booking['payment_received'] else 1
    db.execute(
        "UPDATE bookings SET payment_received=?, updated_at=datetime('now') WHERE id=?",
        [new_state, booking_id]
    )
    db.commit()
    return jsonify({'payment_received': new_state})


def _get_guests(db):
    return db.execute("SELECT * FROM guests ORDER BY name").fetchall()


def _get_properties_with_rooms(db):
    properties = db.execute("SELECT * FROM properties ORDER BY name").fetchall()
    rooms = db.execute(
        "SELECT * FROM rooms WHERE is_active=1 ORDER BY name"
    ).fetchall()
    rooms_by_property = {}
    for room in rooms:
        rooms_by_property.setdefault(room['property_id'], []).append(room)
    return [(p, rooms_by_property.get(p['id'], [])) for p in properties]


def _default_cost(nightly_rate, check_in_str, check_out_str):
    ci = date.fromisoformat(check_in_str)
    co = date.fromisoformat(check_out_str)
    nights = (co - ci).days
    return round(nightly_rate * nights, 2), nights


def _has_overlap(db, room_id, check_in, check_out, exclude_booking_id=None):
    query = "SELECT * FROM bookings WHERE room_id=? AND check_in < ? AND check_out > ?"
    params = [room_id, check_out, check_in]
    if exclude_booking_id is not None:
        query += " AND id != ?"
        params.append(exclude_booking_id)
    return db.execute(query + " LIMIT 1", params).fetchone()


def _validate_booking(guest_id, room_id, check_in, check_out, cost_raw, booking_id):
    db = get_db()
    errors = []
    cost = None

    guest = None
    if not guest_id:
        errors.append('Please select a guest.')
    else:
        guest = db.execute("SELECT * FROM guests WHERE id=?", [guest_id]).fetchone()
        if guest is None:
            errors.append('Selected guest does not exist.')

    room = None
    if not room_id:
        errors.append('Please select a room.')
    else:
        room = db.execute("SELECT * FROM rooms WHERE id=?", [room_id]).fetchone()
        if room is None:
            errors.append('Selected room does not exist.')

    ci_date = co_date = None
    try:
        ci_date = date.fromisoformat(check_in)
    except (TypeError, ValueError):
        errors.append('Check-in date is invalid.')
    try:
        co_date = date.fromisoformat(check_out)
    except (TypeError, ValueError):
        errors.append('Check-out date is invalid.')

    if ci_date and co_date and co_date <= ci_date:
        errors.append('Check-out date must be after check-in date.')

    if cost_raw:
        try:
            cost = round(float(cost_raw), 2)
            if cost < 0:
                errors.append('Cost cannot be negative.')
        except ValueError:
            errors.append('Cost must be a valid number.')
    elif room and ci_date and co_date and co_date > ci_date:
        cost, _ = _default_cost(room['nightly_rate'], check_in, check_out)
    else:
        errors.append('Cost is required.')

    if room and ci_date and co_date and co_date > ci_date:
        conflict = _has_overlap(db, room_id, check_in, check_out, exclude_booking_id=booking_id)
        if conflict:
            conflict_guest = db.execute(
                "SELECT name FROM guests WHERE id=?", [conflict['guest_id']]
            ).fetchone()
            errors.append(
                f'Room "{room["name"]}" is already booked '
                f'{conflict["check_in"]} to {conflict["check_out"]} '
                f'({conflict_guest["name"] if conflict_guest else "another guest"}). '
                'Choose different dates or a different room.'
            )

    return errors, cost
