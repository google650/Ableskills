from datetime import date, timedelta
from flask import Blueprint, render_template, request, redirect, url_for, flash
from app.database import get_db

reports_bp = Blueprint('reports', __name__)


def get_week_start(iso_date_str=None):
    """Return the Monday of the given (or current) week as an ISO date string."""
    if iso_date_str:
        try:
            d = date.fromisoformat(iso_date_str)
        except ValueError:
            d = date.today()
    else:
        d = date.today()
    return (d - timedelta(days=d.weekday())).isoformat()


def get_week_label(iso_date_str):
    """Return a human-friendly week label like 'Apr 7 – Apr 13, 2026'."""
    start = date.fromisoformat(iso_date_str)
    end = start + timedelta(days=6)
    if start.month == end.month:
        return f"{start.strftime('%b %-d')} – {end.strftime('%-d, %Y')}"
    elif start.year == end.year:
        return f"{start.strftime('%b %-d')} – {end.strftime('%b %-d, %Y')}"
    else:
        return f"{start.strftime('%b %-d, %Y')} – {end.strftime('%b %-d, %Y')}"


@reports_bp.route('/')
def index():
    db = get_db()
    reports = db.execute(
        """SELECT wr.id, wr.week_start, wr.notes,
                  COALESCE(SUM(rl.units_sold), 0) AS total_units,
                  COUNT(DISTINCT rl.product_id) AS product_count
           FROM weekly_reports wr
           LEFT JOIN report_lines rl ON rl.report_id = wr.id
           GROUP BY wr.id
           ORDER BY wr.week_start DESC"""
    ).fetchall()
    reports = [dict(r) | {'week_label': get_week_label(r['week_start'])} for r in reports]
    return render_template('reports/index.html', reports=reports)


@reports_bp.route('/new', methods=['GET', 'POST'])
def new_report():
    if request.method == 'POST':
        return _save_report(report_id=None)

    week = get_week_start(request.args.get('week'))
    db = get_db()

    # If a report already exists for this week, redirect to edit
    existing = db.execute(
        "SELECT id FROM weekly_reports WHERE week_start=?", [week]
    ).fetchone()
    if existing:
        flash('A report for this week already exists. You can edit it here.', 'info')
        return redirect(url_for('reports.edit_report', report_id=existing['id']))

    products = _get_active_products(db)
    prev_week = (date.fromisoformat(week) - timedelta(weeks=1)).isoformat()
    next_week = (date.fromisoformat(week) + timedelta(weeks=1)).isoformat()

    return render_template(
        'reports/entry.html',
        week=week,
        week_label=get_week_label(week),
        prev_week=prev_week,
        next_week=next_week,
        products=products,
        existing={},
        report=None,
        notes=''
    )


@reports_bp.route('/<int:report_id>')
def view_report(report_id):
    db = get_db()
    report = db.execute("SELECT * FROM weekly_reports WHERE id=?", [report_id]).fetchone()
    if report is None:
        flash('Report not found.', 'error')
        return redirect(url_for('reports.index'))

    lines = db.execute(
        """SELECT rl.units_sold, p.name, p.sku, p.category
           FROM report_lines rl
           JOIN products p ON p.id = rl.product_id
           WHERE rl.report_id = ?
           ORDER BY p.category, p.name""",
        [report_id]
    ).fetchall()

    total = sum(r['units_sold'] for r in lines)
    return render_template(
        'reports/view.html',
        report=report,
        lines=lines,
        total=total,
        week_label=get_week_label(report['week_start'])
    )


@reports_bp.route('/<int:report_id>/edit', methods=['GET', 'POST'])
def edit_report(report_id):
    db = get_db()
    report = db.execute("SELECT * FROM weekly_reports WHERE id=?", [report_id]).fetchone()
    if report is None:
        flash('Report not found.', 'error')
        return redirect(url_for('reports.index'))

    if request.method == 'POST':
        return _save_report(report_id=report_id)

    week = report['week_start']
    existing_lines = db.execute(
        "SELECT product_id, units_sold FROM report_lines WHERE report_id=?", [report_id]
    ).fetchall()
    existing = {row['product_id']: row['units_sold'] for row in existing_lines}

    # Show active products + any inactive products that already have lines
    products = _get_products_for_report(db, existing.keys())
    prev_week = (date.fromisoformat(week) - timedelta(weeks=1)).isoformat()
    next_week = (date.fromisoformat(week) + timedelta(weeks=1)).isoformat()

    return render_template(
        'reports/entry.html',
        week=week,
        week_label=get_week_label(week),
        prev_week=prev_week,
        next_week=next_week,
        products=products,
        existing=existing,
        report=report,
        notes=report['notes']
    )


@reports_bp.route('/<int:report_id>/delete', methods=['POST'])
def delete_report(report_id):
    db = get_db()
    report = db.execute("SELECT * FROM weekly_reports WHERE id=?", [report_id]).fetchone()
    if report is None:
        flash('Report not found.', 'error')
        return redirect(url_for('reports.index'))

    db.execute("DELETE FROM weekly_reports WHERE id=?", [report_id])
    db.commit()
    flash(f'Report for week of {report["week_start"]} deleted.', 'success')
    return redirect(url_for('reports.index'))


def _save_report(report_id):
    """Handle POST for both new and edit report."""
    db = get_db()
    week = request.form.get('week', '').strip()
    notes = request.form.get('notes', '').strip()

    week = get_week_start(week)

    if report_id is None:
        # Check for duplicate week
        existing = db.execute(
            "SELECT id FROM weekly_reports WHERE week_start=?", [week]
        ).fetchone()
        if existing:
            report_id = existing['id']
            db.execute(
                "UPDATE weekly_reports SET notes=?, updated_at=datetime('now') WHERE id=?",
                [notes, report_id]
            )
        else:
            cursor = db.execute(
                "INSERT INTO weekly_reports (week_start, notes) VALUES (?, ?)",
                [week, notes]
            )
            report_id = cursor.lastrowid
    else:
        db.execute(
            "UPDATE weekly_reports SET notes=?, updated_at=datetime('now') WHERE id=?",
            [notes, report_id]
        )

    # Upsert each product line
    for key, value in request.form.items():
        if key.startswith('units_'):
            try:
                product_id = int(key[len('units_'):])
                units = max(0, int(value or 0))
            except (ValueError, TypeError):
                continue
            db.execute(
                """INSERT INTO report_lines (report_id, product_id, units_sold)
                   VALUES (?, ?, ?)
                   ON CONFLICT(report_id, product_id)
                   DO UPDATE SET units_sold=excluded.units_sold""",
                [report_id, product_id, units]
            )

    db.commit()
    flash('Report saved successfully.', 'success')
    return redirect(url_for('reports.view_report', report_id=report_id))


def _get_active_products(db):
    return db.execute(
        "SELECT * FROM products WHERE is_active=1 ORDER BY category, name"
    ).fetchall()


def _get_products_for_report(db, existing_product_ids):
    """Return all active products plus any inactive products already in the report."""
    products = db.execute(
        "SELECT * FROM products WHERE is_active=1 ORDER BY category, name"
    ).fetchall()
    if existing_product_ids:
        placeholders = ','.join('?' for _ in existing_product_ids)
        inactive_in_report = db.execute(
            f"SELECT * FROM products WHERE is_active=0 AND id IN ({placeholders}) ORDER BY category, name",
            list(existing_product_ids)
        ).fetchall()
        # Merge: active products first, then inactive ones that have lines
        seen_ids = {p['id'] for p in products}
        products = list(products) + [p for p in inactive_in_report if p['id'] not in seen_ids]
        products.sort(key=lambda p: (p['category'] or '', p['name']))
    return products
