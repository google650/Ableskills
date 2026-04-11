from datetime import date, timedelta
from flask import Blueprint, render_template
from app.database import get_db

dashboard_bp = Blueprint('dashboard', __name__)


@dashboard_bp.route('/')
def index():
    db = get_db()

    # KPI: active product count
    active_products = db.execute(
        "SELECT COUNT(*) as cnt FROM products WHERE is_active=1"
    ).fetchone()['cnt']

    # KPI: total reports
    total_reports = db.execute(
        "SELECT COUNT(*) as cnt FROM weekly_reports"
    ).fetchone()['cnt']

    # Current and previous week starts
    today = date.today()
    this_week = (today - timedelta(days=today.weekday())).isoformat()
    last_week = (today - timedelta(days=today.weekday() + 7)).isoformat()

    # KPI: units sold this week
    this_week_row = db.execute(
        """SELECT COALESCE(SUM(rl.units_sold), 0) as total
           FROM weekly_reports wr
           JOIN report_lines rl ON rl.report_id = wr.id
           WHERE wr.week_start = ?""",
        [this_week]
    ).fetchone()
    this_week_units = this_week_row['total'] if this_week_row else 0

    # KPI: units sold last week
    last_week_row = db.execute(
        """SELECT COALESCE(SUM(rl.units_sold), 0) as total
           FROM weekly_reports wr
           JOIN report_lines rl ON rl.report_id = wr.id
           WHERE wr.week_start = ?""",
        [last_week]
    ).fetchone()
    last_week_units = last_week_row['total'] if last_week_row else 0

    # Chart data: last 12 weeks totals
    weekly_rows = db.execute(
        """SELECT wr.week_start, COALESCE(SUM(rl.units_sold), 0) AS total
           FROM weekly_reports wr
           LEFT JOIN report_lines rl ON rl.report_id = wr.id
           GROUP BY wr.id
           ORDER BY wr.week_start DESC
           LIMIT 12"""
    ).fetchall()
    # Reverse so chart goes oldest → newest
    weekly_rows = list(reversed(weekly_rows))
    weekly_chart = {
        'labels': [r['week_start'] for r in weekly_rows],
        'values': [r['total'] for r in weekly_rows],
    }

    # Chart data: top 10 products by total units
    product_rows = db.execute(
        """SELECT p.name, COALESCE(SUM(rl.units_sold), 0) AS total
           FROM products p
           JOIN report_lines rl ON rl.product_id = p.id
           GROUP BY p.id
           ORDER BY total DESC
           LIMIT 10"""
    ).fetchall()
    product_chart = {
        'labels': [r['name'] for r in product_rows],
        'values': [r['total'] for r in product_rows],
    }

    return render_template(
        'dashboard/index.html',
        active_products=active_products,
        total_reports=total_reports,
        this_week_units=this_week_units,
        last_week_units=last_week_units,
        this_week=this_week,
        weekly_chart=weekly_chart,
        product_chart=product_chart,
    )
