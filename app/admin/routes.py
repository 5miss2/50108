from flask import render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from datetime import datetime
from app import db
from app.admin import admin
from app.models import Order, Driver, User, Customer, Vehicle, Settlement, Review

def generate_settlement_number():
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    return f'ST{timestamp}'

@admin.route('/dashboard')
@login_required
def dashboard():
    if current_user.user_type != 'admin':
        abort(403)
    
    total_users = User.query.count()
    total_orders = Order.query.count()
    total_drivers = Driver.query.count()
    total_vehicles = Vehicle.query.count()
    
    pending_orders = Order.query.filter_by(status='pending').count()
    assigned_orders = Order.query.filter_by(status='assigned').count()
    in_progress_orders = Order.query.filter_by(status='in_progress').count()
    completed_orders = Order.query.filter_by(status='completed').count()
    
    recent_orders = Order.query.order_by(Order.created_at.desc()).limit(10).all()
    
    total_revenue = db.session.query(db.func.sum(Order.total_cost)).filter(
        Order.status == 'completed'
    ).scalar() or 0
    
    return render_template('admin/dashboard.html', 
                          title='管理后台',
                          total_users=total_users,
                          total_orders=total_orders,
                          total_drivers=total_drivers,
                          total_vehicles=total_vehicles,
                          pending_orders=pending_orders,
                          assigned_orders=assigned_orders,
                          in_progress_orders=in_progress_orders,
                          completed_orders=completed_orders,
                          recent_orders=recent_orders,
                          total_revenue=total_revenue,
                          now=datetime.now())

@admin.route('/orders')
@login_required
def orders():
    if current_user.user_type != 'admin':
        abort(403)
    
    status_filter = request.args.get('status', 'all')
    
    query = Order.query
    
    if status_filter != 'all':
        query = query.filter_by(status=status_filter)
    
    orders = query.order_by(Order.created_at.desc()).all()
    
    return render_template('admin/orders.html', 
                          title='订单管理', 
                          orders=orders,
                          status_filter=status_filter)

@admin.route('/order/<int:order_id>')
@login_required
def order_detail(order_id):
    if current_user.user_type != 'admin':
        abort(403)
    
    order = Order.query.get_or_404(order_id)
    
    customer_info = User.query.get(order.customer_id)
    driver_info = None
    
    if order.driver_id:
        driver_info = User.query.get(order.driver_id)
    
    review = Review.query.filter_by(order_id=order.id).first()
    
    return render_template('admin/order_detail.html', 
                          title=f'订单详情 - {order.order_number}',
                          order=order,
                          customer_info=customer_info,
                          driver_info=driver_info,
                          review=review)

@admin.route('/order/<int:order_id>/assign', methods=['GET', 'POST'])
@login_required
def assign_order(order_id):
    if current_user.user_type != 'admin':
        abort(403)
    
    order = Order.query.get_or_404(order_id)
    
    if order.status != 'pending':
        flash('该订单无法派单。', 'danger')
        return redirect(url_for('admin.order_detail', order_id=order.id))
    
    available_drivers = Driver.query.filter_by(
        status='available',
        vehicle_type=order.vehicle_type
    ).all()
    
    if request.method == 'POST':
        driver_id = request.form.get('driver_id')
        
        if not driver_id:
            flash('请选择司机。', 'warning')
            return redirect(url_for('admin.assign_order', order_id=order_id))
        
        try:
            order = db.session.query(Order).filter(
                Order.id == order_id
            ).with_for_update().first()
            
            if not order or order.status != 'pending':
                flash('该订单已被处理。', 'warning')
                return redirect(url_for('admin.orders'))
            
            driver = db.session.query(Driver).filter(
                Driver.id == driver_id
            ).with_for_update().first()
            
            if not driver or driver.status != 'available':
                flash('所选司机不可用。', 'danger')
                return redirect(url_for('admin.assign_order', order_id=order_id))
            
            order.driver_id = driver.user_id
            order.status = 'assigned'
            
            db.session.commit()
            
            flash('订单已成功派单！', 'success')
            return redirect(url_for('admin.order_detail', order_id=order_id))
        
        except Exception as e:
            db.session.rollback()
            flash('派单失败，请稍后重试。', 'danger')
            return redirect(url_for('admin.assign_order', order_id=order_id))
    
    return render_template('admin/assign_order.html', 
                          title='派单',
                          order=order,
                          available_drivers=available_drivers)

@admin.route('/drivers')
@login_required
def drivers():
    if current_user.user_type != 'admin':
        abort(403)
    
    drivers = Driver.query.order_by(Driver.id.desc()).all()
    
    return render_template('admin/drivers.html', 
                          title='司机管理',
                          drivers=drivers)

@admin.route('/driver/<int:driver_id>')
@login_required
def driver_detail(driver_id):
    if current_user.user_type != 'admin':
        abort(403)
    
    driver = Driver.query.get_or_404(driver_id)
    user_info = User.query.get(driver.user_id)
    
    driver_orders = Order.query.filter_by(driver_id=driver.user_id).order_by(
        Order.created_at.desc()
    ).limit(10).all()
    
    return render_template('admin/driver_detail.html', 
                          title=f'司机详情 - {user_info.username}',
                          driver=driver,
                          user_info=user_info,
                          driver_orders=driver_orders)

@admin.route('/customers')
@login_required
def customers():
    if current_user.user_type != 'admin':
        abort(403)
    
    customers = Customer.query.order_by(Customer.id.desc()).all()
    
    return render_template('admin/customers.html', 
                          title='客户管理',
                          customers=customers)

@admin.route('/customer/<int:customer_id>')
@login_required
def customer_detail(customer_id):
    if current_user.user_type != 'admin':
        abort(403)
    
    customer = Customer.query.get_or_404(customer_id)
    user_info = User.query.get(customer.user_id)
    
    customer_orders = Order.query.filter_by(customer_id=customer.user_id).order_by(
        Order.created_at.desc()
    ).limit(10).all()
    
    return render_template('admin/customer_detail.html', 
                          title=f'客户详情 - {user_info.username}',
                          customer=customer,
                          user_info=user_info,
                          customer_orders=customer_orders)

@admin.route('/vehicles')
@login_required
def vehicles():
    if current_user.user_type != 'admin':
        abort(403)
    
    vehicles = Vehicle.query.order_by(Vehicle.id.desc()).all()
    
    return render_template('admin/vehicles.html', 
                          title='车辆管理',
                          vehicles=vehicles)

@admin.route('/settlements')
@login_required
def settlements():
    if current_user.user_type != 'admin':
        abort(403)
    
    settlements = Settlement.query.order_by(Settlement.created_at.desc()).all()
    
    return render_template('admin/settlements.html', 
                          title='结算管理',
                          settlements=settlements)

@admin.route('/settlement/create', methods=['GET', 'POST'])
@login_required
def create_settlement():
    if current_user.user_type != 'admin':
        abort(403)
    
    drivers = Driver.query.all()
    
    if request.method == 'POST':
        driver_id = request.form.get('driver_id')
        
        if not driver_id:
            flash('请选择司机。', 'warning')
            return redirect(url_for('admin.create_settlement'))
        
        driver = Driver.query.get(driver_id)
        user = User.query.get(driver.user_id)
        
        completed_orders = Order.query.filter_by(
            driver_id=user.id,
            status='completed'
        ).all()
        
        total_amount = sum(order.total_cost for order in completed_orders)
        platform_fee_rate = 0.2
        platform_fee = total_amount * platform_fee_rate
        driver_earnings = total_amount - platform_fee
        
        settlement = Settlement(
            settlement_number=generate_settlement_number(),
            driver_id=user.id,
            total_orders=len(completed_orders),
            total_amount=total_amount,
            platform_fee=platform_fee,
            driver_earnings=driver_earnings,
            status='pending'
        )
        
        db.session.add(settlement)
        db.session.commit()
        
        flash('结算单创建成功！', 'success')
        return redirect(url_for('admin.settlement_detail', settlement_id=settlement.id))
    
    return render_template('admin/create_settlement.html', 
                          title='创建结算',
                          drivers=drivers)

@admin.route('/settlement/<int:settlement_id>')
@login_required
def settlement_detail(settlement_id):
    if current_user.user_type != 'admin':
        abort(403)
    
    settlement = Settlement.query.get_or_404(settlement_id)
    driver_info = User.query.get(settlement.driver_id)
    
    return render_template('admin/settlement_detail.html', 
                          title=f'结算详情 - {settlement.settlement_number}',
                          settlement=settlement,
                          driver_info=driver_info)

@admin.route('/settlement/<int:settlement_id>/process', methods=['POST'])
@login_required
def process_settlement(settlement_id):
    if current_user.user_type != 'admin':
        abort(403)
    
    settlement = Settlement.query.get_or_404(settlement_id)
    
    if settlement.status != 'pending':
        flash('该结算无法处理。', 'danger')
        return redirect(url_for('admin.settlement_detail', settlement_id=settlement.id))
    
    settlement.status = 'processing'
    settlement.processed_at = datetime.utcnow()
    db.session.commit()
    
    flash('结算已开始处理。', 'info')
    return redirect(url_for('admin.settlement_detail', settlement_id=settlement.id))

@admin.route('/settlement/<int:settlement_id>/complete', methods=['POST'])
@login_required
def complete_settlement(settlement_id):
    if current_user.user_type != 'admin':
        abort(403)
    
    settlement = Settlement.query.get_or_404(settlement_id)
    
    if settlement.status != 'processing':
        flash('该结算无法完成。', 'danger')
        return redirect(url_for('admin.settlement_detail', settlement_id=settlement.id))
    
    settlement.status = 'completed'
    settlement.completed_at = datetime.utcnow()
    db.session.commit()
    
    flash('结算已完成！', 'success')
    return redirect(url_for('admin.settlement_detail', settlement_id=settlement.id))
