from flask import render_template, redirect, url_for, flash, request
from werkzeug.urls import url_parse
from flask_login import login_user, logout_user, current_user
from app import db
from app.auth import auth
from app.auth.forms import LoginForm, RegistrationForm
from app.models import User, Customer, Driver

@auth.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user is None or not user.check_password(form.password.data):
            flash('无效的用户名或密码', 'danger')
            return redirect(url_for('auth.login'))
        if not user.is_active:
            flash('您的账户已被禁用，请联系管理员', 'danger')
            return redirect(url_for('auth.login'))
        login_user(user, remember=form.remember_me.data)
        next_page = request.args.get('next')
        if not next_page or url_parse(next_page).netloc != '':
            next_page = url_for('main.index')
        return redirect(next_page)
    return render_template('auth/login.html', title='登录', form=form)

@auth.route('/logout')
def logout():
    logout_user()
    return redirect(url_for('main.index'))

@auth.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('main.index'))
    form = RegistrationForm()
    if form.validate_on_submit():
        user = User(
            username=form.username.data,
            email=form.email.data,
            phone=form.phone.data,
            user_type=form.user_type.data
        )
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.flush()
        
        if form.user_type.data == 'customer':
            customer = Customer(
                user_id=user.id,
                address=form.address.data if form.address.data else None
            )
            db.session.add(customer)
        elif form.user_type.data == 'driver':
            driver = Driver(
                user_id=user.id,
                license_number=form.license_number.data if form.license_number.data else None,
                license_plate=form.license_plate.data if form.license_plate.data else None,
                vehicle_type=form.vehicle_type.data if form.vehicle_type.data else None,
                bank_account=form.bank_account.data if form.bank_account.data else None
            )
            db.session.add(driver)
        
        db.session.commit()
        flash('恭喜您，注册成功！', 'success')
        return redirect(url_for('auth.login'))
    return render_template('auth/register.html', title='注册', form=form)
