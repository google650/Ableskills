import sqlite3

from flask import Blueprint, render_template, request, redirect, url_for, flash
from app.database import get_db

properties_bp = Blueprint('properties', __name__)


@properties_bp.route('/')
def index():
    db = get_db()
    properties = db.execute(
        """SELECT p.*,
                  COUNT(r.id) AS room_count
           FROM properties p
           LEFT JOIN rooms r ON r.property_id = p.id
           GROUP BY p.id
           ORDER BY p.name"""
    ).fetchall()
    return render_template('properties/index.html', properties=properties)


@properties_bp.route('/<int:property_id>')
def view(property_id):
    db = get_db()
    property_row = db.execute("SELECT * FROM properties WHERE id=?", [property_id]).fetchone()
    if property_row is None:
        flash('Property not found.', 'error')
        return redirect(url_for('properties.index'))

    rooms = db.execute(
        "SELECT * FROM rooms WHERE property_id=? ORDER BY name", [property_id]
    ).fetchall()
    return render_template('properties/view.html', property=property_row, rooms=rooms)


@properties_bp.route('/add', methods=['GET', 'POST'])
def add():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        address = request.form.get('address', '').strip()
        notes = request.form.get('notes', '').strip()

        errors = _validate_property(name, property_id=None)
        if errors:
            for e in errors:
                flash(e, 'error')
            return render_template('properties/form.html', property=None, form=request.form)

        db = get_db()
        db.execute(
            "INSERT INTO properties (name, address, notes) VALUES (?, ?, ?)",
            [name, address, notes]
        )
        db.commit()
        flash(f'Property "{name}" added successfully.', 'success')
        return redirect(url_for('properties.index'))

    return render_template('properties/form.html', property=None, form={})


@properties_bp.route('/<int:property_id>/edit', methods=['GET', 'POST'])
def edit(property_id):
    db = get_db()
    property_row = db.execute("SELECT * FROM properties WHERE id=?", [property_id]).fetchone()
    if property_row is None:
        flash('Property not found.', 'error')
        return redirect(url_for('properties.index'))

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        address = request.form.get('address', '').strip()
        notes = request.form.get('notes', '').strip()

        errors = _validate_property(name, property_id=property_id)
        if errors:
            for e in errors:
                flash(e, 'error')
            return render_template('properties/form.html', property=property_row, form=request.form)

        db.execute(
            """UPDATE properties
               SET name=?, address=?, notes=?, updated_at=datetime('now')
               WHERE id=?""",
            [name, address, notes, property_id]
        )
        db.commit()
        flash(f'Property "{name}" updated successfully.', 'success')
        return redirect(url_for('properties.index'))

    return render_template('properties/form.html', property=property_row, form=dict(property_row))


@properties_bp.route('/<int:property_id>/delete', methods=['POST'])
def delete(property_id):
    db = get_db()
    property_row = db.execute("SELECT * FROM properties WHERE id=?", [property_id]).fetchone()
    if property_row is None:
        flash('Property not found.', 'error')
        return redirect(url_for('properties.index'))

    room_count = db.execute(
        "SELECT COUNT(*) AS cnt FROM rooms WHERE property_id=?", [property_id]
    ).fetchone()['cnt']
    if room_count:
        flash(
            f'"{property_row["name"]}" still has {room_count} room(s). '
            'Remove its rooms before deleting the property.',
            'error'
        )
        return redirect(url_for('properties.view', property_id=property_id))

    db.execute("DELETE FROM properties WHERE id=?", [property_id])
    db.commit()
    flash(f'Property "{property_row["name"]}" deleted.', 'success')
    return redirect(url_for('properties.index'))


@properties_bp.route('/<int:property_id>/rooms/add', methods=['GET', 'POST'])
def add_room(property_id):
    db = get_db()
    property_row = db.execute("SELECT * FROM properties WHERE id=?", [property_id]).fetchone()
    if property_row is None:
        flash('Property not found.', 'error')
        return redirect(url_for('properties.index'))

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        nightly_rate = request.form.get('nightly_rate', '').strip()

        errors, rate = _validate_room(name, nightly_rate, property_id, room_id=None)
        if errors:
            for e in errors:
                flash(e, 'error')
            return render_template(
                'properties/room_form.html', property=property_row, room=None, form=request.form
            )

        db.execute(
            "INSERT INTO rooms (property_id, name, nightly_rate) VALUES (?, ?, ?)",
            [property_id, name, rate]
        )
        db.commit()
        flash(f'Room "{name}" added to "{property_row["name"]}".', 'success')
        return redirect(url_for('properties.view', property_id=property_id))

    return render_template(
        'properties/room_form.html', property=property_row, room=None, form={'nightly_rate': '35.00'}
    )


@properties_bp.route('/<int:property_id>/rooms/<int:room_id>/edit', methods=['GET', 'POST'])
def edit_room(property_id, room_id):
    db = get_db()
    property_row = db.execute("SELECT * FROM properties WHERE id=?", [property_id]).fetchone()
    if property_row is None:
        flash('Property not found.', 'error')
        return redirect(url_for('properties.index'))

    room = db.execute(
        "SELECT * FROM rooms WHERE id=? AND property_id=?", [room_id, property_id]
    ).fetchone()
    if room is None:
        flash('Room not found.', 'error')
        return redirect(url_for('properties.view', property_id=property_id))

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        nightly_rate = request.form.get('nightly_rate', '').strip()

        errors, rate = _validate_room(name, nightly_rate, property_id, room_id=room_id)
        if errors:
            for e in errors:
                flash(e, 'error')
            return render_template(
                'properties/room_form.html', property=property_row, room=room, form=request.form
            )

        db.execute(
            """UPDATE rooms
               SET name=?, nightly_rate=?, updated_at=datetime('now')
               WHERE id=?""",
            [name, rate, room_id]
        )
        db.commit()
        flash(f'Room "{name}" updated successfully.', 'success')
        return redirect(url_for('properties.view', property_id=property_id))

    return render_template('properties/room_form.html', property=property_row, room=room, form=dict(room))


@properties_bp.route('/<int:property_id>/rooms/<int:room_id>/delete', methods=['POST'])
def delete_room(property_id, room_id):
    db = get_db()
    room = db.execute(
        "SELECT * FROM rooms WHERE id=? AND property_id=?", [room_id, property_id]
    ).fetchone()
    if room is None:
        flash('Room not found.', 'error')
        return redirect(url_for('properties.view', property_id=property_id))

    try:
        db.execute("DELETE FROM rooms WHERE id=?", [room_id])
        db.commit()
        flash(f'Room "{room["name"]}" deleted.', 'success')
    except sqlite3.IntegrityError:
        flash(f'Cannot delete "{room["name"]}" — it has existing bookings.', 'error')

    return redirect(url_for('properties.view', property_id=property_id))


def _validate_property(name, property_id):
    errors = []
    if not name:
        errors.append('Property name is required.')
    else:
        db = get_db()
        if property_id is None:
            existing = db.execute("SELECT id FROM properties WHERE name=?", [name]).fetchone()
        else:
            existing = db.execute(
                "SELECT id FROM properties WHERE name=? AND id != ?", [name, property_id]
            ).fetchone()
        if existing:
            errors.append(f'A property named "{name}" already exists.')
    return errors


def _validate_room(name, nightly_rate, property_id, room_id):
    errors = []
    rate = None

    if not name:
        errors.append('Room name is required.')
    else:
        db = get_db()
        if room_id is None:
            existing = db.execute(
                "SELECT id FROM rooms WHERE property_id=? AND name=?", [property_id, name]
            ).fetchone()
        else:
            existing = db.execute(
                "SELECT id FROM rooms WHERE property_id=? AND name=? AND id != ?",
                [property_id, name, room_id]
            ).fetchone()
        if existing:
            errors.append(f'This property already has a room named "{name}".')

    try:
        rate = round(float(nightly_rate), 2)
        if rate < 0:
            errors.append('Nightly rate cannot be negative.')
    except (TypeError, ValueError):
        errors.append('Nightly rate must be a valid number.')

    return errors, rate
