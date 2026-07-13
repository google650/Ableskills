from flask import Blueprint, render_template, request, redirect, url_for, flash, session, current_app

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        password = request.form.get('password', '')
        if password == current_app.config['APP_PASSWORD']:
            session['authenticated'] = True
            flash('Logged in successfully.', 'success')
            next_url = request.args.get('next') or url_for('dashboard.index')
            return redirect(next_url)
        flash('Incorrect password.', 'error')

    return render_template('auth/login.html')


@auth_bp.route('/logout', methods=['POST'])
def logout():
    session.clear()
    flash('Logged out.', 'info')
    return redirect(url_for('auth.login'))
