import sqlite3

from flask import Blueprint, render_template, request, redirect, url_for, flash
from app.database import get_db

guests_bp = Blueprint('guests', __name__)


@guests_bp.route('/')
def index():
    db = get_db()
    guests = db.execute(
        """SELECT g.*,
                  COUNT(b.id) AS booking_count
           FROM guests g
           LEFT JOIN bookings b ON b.guest_id = g.id
           GROUP BY g.id
           ORDER BY g.name"""
    ).fetchall()
    return render_template('guests/index.html', guests=guests)


@guests_bp.route('/add', methods=['GET', 'POST'])
def add():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        phone = request.form.get('phone', '').strip()
        email = request.form.get('email', '').strip()
        notes = request.form.get('notes', '').strip()

        errors = _validate_guest(name)
        if errors:
            for e in errors:
                flash(e, 'error')
            return render_template('guests/form.html', guest=None, form=request.form)

        db = get_db()
        db.execute(
            "INSERT INTO guests (name, phone, email, notes) VALUES (?, ?, ?, ?)",
            [name, phone, email, notes]
        )
        db.commit()
        flash(f'Guest "{name}" added successfully.', 'success')
        return redirect(url_for('guests.index'))

    return render_template('guests/form.html', guest=None, form={})


@guests_bp.route('/<int:guest_id>/edit', methods=['GET', 'POST'])
def edit(guest_id):
    db = get_db()
    guest = db.execute("SELECT * FROM guests WHERE id=?", [guest_id]).fetchone()
    if guest is None:
        flash('Guest not found.', 'error')
        return redirect(url_for('guests.index'))

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        phone = request.form.get('phone', '').strip()
        email = request.form.get('email', '').strip()
        notes = request.form.get('notes', '').strip()

        errors = _validate_guest(name)
        if errors:
            for e in errors:
                flash(e, 'error')
            return render_template('guests/form.html', guest=guest, form=request.form)

        db.execute(
            """UPDATE guests
               SET name=?, phone=?, email=?, notes=?, updated_at=datetime('now')
               WHERE id=?""",
            [name, phone, email, notes, guest_id]
        )
        db.commit()
        flash(f'Guest "{name}" updated successfully.', 'success')
        return redirect(url_for('guests.index'))

    return render_template('guests/form.html', guest=guest, form=dict(guest))


@guests_bp.route('/<int:guest_id>/delete', methods=['POST'])
def delete(guest_id):
    db = get_db()
    guest = db.execute("SELECT * FROM guests WHERE id=?", [guest_id]).fetchone()
    if guest is None:
        flash('Guest not found.', 'error')
        return redirect(url_for('guests.index'))

    try:
        db.execute("DELETE FROM guests WHERE id=?", [guest_id])
        db.commit()
        flash(f'Guest "{guest["name"]}" deleted.', 'success')
    except sqlite3.IntegrityError:
        flash(f'Cannot delete "{guest["name"]}" — they have existing bookings.', 'error')

    return redirect(url_for('guests.index'))


def _validate_guest(name):
    errors = []
    if not name:
        errors.append('Guest name is required.')
    return errors
