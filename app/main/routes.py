from flask import render_template, redirect, url_for
from flask_login import current_user, login_required
from app.main import main

@main.route('/')
@main.route('/index')
def index():
    if current_user.is_authenticated:
        if current_user.user_type == 'customer':
            return redirect(url_for('customer.dashboard'))
        elif current_user.user_type == 'driver':
            return redirect(url_for('driver.dashboard'))
        elif current_user.user_type == 'admin':
            return redirect(url_for('admin.dashboard'))
    return render_template('index.html')

@main.route('/about')
def about():
    return render_template('about.html', title='关于我们')

@main.route('/services')
def services():
    return render_template('services.html', title='服务介绍')
