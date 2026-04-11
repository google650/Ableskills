from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from app.database import get_db

catalog_bp = Blueprint('catalog', __name__)


@catalog_bp.route('/')
def index():
    db = get_db()
    products = db.execute(
        "SELECT * FROM products ORDER BY category, name"
    ).fetchall()
    return render_template('catalog/index.html', products=products)


@catalog_bp.route('/add', methods=['GET', 'POST'])
def add():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        sku = request.form.get('sku', '').strip()
        category = request.form.get('category', '').strip()
        description = request.form.get('description', '').strip()
        is_active = 1 if request.form.get('is_active') else 0

        errors = _validate_product(name, sku, product_id=None)
        if errors:
            for e in errors:
                flash(e, 'error')
            return render_template('catalog/form.html', product=None,
                                   form=request.form)

        db = get_db()
        db.execute(
            "INSERT INTO products (name, sku, category, description, is_active) VALUES (?, ?, ?, ?, ?)",
            [name, sku, category, description, is_active]
        )
        db.commit()
        flash(f'Product "{name}" added successfully.', 'success')
        return redirect(url_for('catalog.index'))

    return render_template('catalog/form.html', product=None, form={})


@catalog_bp.route('/<int:product_id>/edit', methods=['GET', 'POST'])
def edit(product_id):
    db = get_db()
    product = db.execute("SELECT * FROM products WHERE id = ?", [product_id]).fetchone()
    if product is None:
        flash('Product not found.', 'error')
        return redirect(url_for('catalog.index'))

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        sku = request.form.get('sku', '').strip()
        category = request.form.get('category', '').strip()
        description = request.form.get('description', '').strip()
        is_active = 1 if request.form.get('is_active') else 0

        errors = _validate_product(name, sku, product_id=product_id)
        if errors:
            for e in errors:
                flash(e, 'error')
            return render_template('catalog/form.html', product=product,
                                   form=request.form)

        db.execute(
            """UPDATE products
               SET name=?, sku=?, category=?, description=?, is_active=?,
                   updated_at=datetime('now')
               WHERE id=?""",
            [name, sku, category, description, is_active, product_id]
        )
        db.commit()
        flash(f'Product "{name}" updated successfully.', 'success')
        return redirect(url_for('catalog.index'))

    return render_template('catalog/form.html', product=product, form=product)


@catalog_bp.route('/<int:product_id>/delete', methods=['POST'])
def delete(product_id):
    db = get_db()
    product = db.execute("SELECT * FROM products WHERE id = ?", [product_id]).fetchone()
    if product is None:
        flash('Product not found.', 'error')
        return redirect(url_for('catalog.index'))

    # Check if this product has any sales history
    has_sales = db.execute(
        "SELECT 1 FROM report_lines WHERE product_id = ? LIMIT 1", [product_id]
    ).fetchone()

    if has_sales:
        db.execute(
            "UPDATE products SET is_active=0, updated_at=datetime('now') WHERE id=?",
            [product_id]
        )
        db.commit()
        flash(
            f'"{product["name"]}" has sales history and cannot be deleted. '
            'It has been deactivated instead.',
            'warning'
        )
    else:
        db.execute("DELETE FROM products WHERE id=?", [product_id])
        db.commit()
        flash(f'Product "{product["name"]}" deleted.', 'success')

    return redirect(url_for('catalog.index'))


@catalog_bp.route('/<int:product_id>/toggle', methods=['POST'])
def toggle(product_id):
    db = get_db()
    product = db.execute("SELECT * FROM products WHERE id = ?", [product_id]).fetchone()
    if product is None:
        return jsonify({'error': 'Not found'}), 404

    new_state = 0 if product['is_active'] else 1
    db.execute(
        "UPDATE products SET is_active=?, updated_at=datetime('now') WHERE id=?",
        [new_state, product_id]
    )
    db.commit()
    return jsonify({'is_active': new_state})


def _validate_product(name, sku, product_id):
    errors = []
    if not name:
        errors.append('Product name is required.')
    if not sku:
        errors.append('SKU / Code is required.')
    else:
        db = get_db()
        if product_id is None:
            existing = db.execute("SELECT id FROM products WHERE sku=?", [sku]).fetchone()
        else:
            existing = db.execute(
                "SELECT id FROM products WHERE sku=? AND id != ?", [sku, product_id]
            ).fetchone()
        if existing:
            errors.append(f'SKU "{sku}" is already in use by another product.')
    return errors
