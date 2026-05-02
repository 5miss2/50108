from flask import render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from datetime import datetime
from app import db
from app.driver import driver
from app.models import Order, Driver, Settlement, User

@driver.route('/dashboard')
@login_required
def dashboard():
    if current_user.user_type != 'driver':
        abort(403)
    
    driver_info = Driver.query.filter_by(user_id=current_user.id).first()
    
    total_orders = Order.query.filter_by(driver_id=current_user.id).count()
    pending_orders = Order.query.filter_by(driver_id=current_user.id, status='assigned').count()
    in_progress_orders = Order.query.filter_by(driver_id=current_user.id, status='in_progress').count()
    completed_orders = Order.query.filter_by(driver_id=current_user.id, status='completed').count()
    
    recent_orders = Order.query.filter_by(driver_id=current_user.id).order_by(
        Order.created_at.desc()
    ).limit(5).all()
    
    total_earnings = db.session.query(db.func.sum(Order.total_cost)).filter(
        Order.driver_id == current_user.id,
        Order.status == 'completed'
    ).scalar() or 0
    
    return render_template('driver/dashboard.html', 
                          title='司机中心',
                          driver_info=driver_info,
                          total_orders=total_orders,
                          pending_orders=pending_orders,
                          in_progress_orders=in_progress_orders,
                          completed_orders=completed_orders,
                          recent_orders=recent_orders,
                          total_earnings=total_earnings,
                          now=datetime.now())

@driver.route('/available_orders')
@login_required
def available_orders():
    if current_user.user_type != 'driver':
        abort(403)
    
    driver_info = Driver.query.filter_by(user_id=current_user.id).first()
    
    orders = Order.query.filter_by(
        status='assigned',
        vehicle_type=driver_info.vehicle_type
    ).order_by(Order.created_at.desc()).all()
    
    return render_template('driver/available_orders.html', 
                          title='可接订单',
                          orders=orders)

@driver.route('/orders')
@login_required
def orders():
    if current_user.user_type != 'driver':
        abort(403)
    
    status_filter = request.args.get('status', 'all')
    
    query = Order.query.filter_by(driver_id=current_user.id)
    
    if status_filter != 'all':
        query = query.filter_by(status=status_filter)
    
    orders = query.order_by(Order.created_at.desc()).all()
    
    return render_template('driver/orders.html', 
                          title='我的订单', 
                          orders=orders,
                          status_filter=status_filter)

@driver.route('/order/<int:order_id>')
@login_required
def order_detail(order_id):
    if current_user.user_type != 'driver':
        abort(403)
    
    order = Order.query.get_or_404(order_id)
    
    if order.driver_id and order.driver_id != current_user.id:
        abort(403)
    
    customer_info = User.query.get(order.customer_id)
    
    return render_template('driver/order_detail.html', 
                          title=f'订单详情 - {order.order_number}',
                          order=order,
                          customer_info=customer_info)

@driver.route('/order/<int:order_id>/accept', methods=['POST'])
@login_required
def accept_order(order_id):
    if current_user.user_type != 'driver':
        abort(403)
    
    try:
        order = db.session.query(Order).filter(
            Order.id == order_id
        ).with_for_update().first()
        
        if not order:
            abort(404)
        
        if order.status != 'assigned':
            flash('该订单无法接单。', 'danger')
            return redirect(url_for('driver.order_detail', order_id=order_id))
        
        if order.driver_id is not None:
            flash('该订单已被其他司机接走。', 'warning')
            return redirect(url_for('driver.available_orders'))
        
        driver_info = db.session.query(Driver).filter(
            Driver.user_id == current_user.id
        ).with_for_update().first()
        
        if not driver_info:
            flash('司机信息不存在，请联系管理员。', 'danger')
            return redirect(url_for('driver.dashboard'))
        
        if driver_info.status != 'available':
            flash('您当前状态不可接单，请先完成当前订单。', 'warning')
            return redirect(url_for('driver.order_detail', order_id=order_id))
        
        order.driver_id = current_user.id
        order.status = 'accepted'
        order.accepted_at = datetime.utcnow()
        
        driver_info.status = 'on_order'
        
        db.session.commit()
        
        flash('接单成功！请及时联系客户。', 'success')
        return redirect(url_for('driver.order_detail', order_id=order_id))
    
    except Exception as e:
        db.session.rollback()
        flash('接单失败，请稍后重试。', 'danger')
        return redirect(url_for('driver.available_orders'))

@driver.route('/order/<int:order_id>/start', methods=['POST'])
@login_required
def start_order(order_id):
    if current_user.user_type != 'driver':
        abort(403)
    
    try:
        order = db.session.query(Order).filter(
            Order.id == order_id
        ).with_for_update().first()
        
        if not order:
            abort(404)
        
        if order.driver_id != current_user.id:
            abort(403)
        
        if order.status != 'accepted':
            flash('该订单无法开始服务。', 'danger')
            return redirect(url_for('driver.order_detail', order_id=order_id))
        
        order.status = 'in_progress'
        order.started_at = datetime.utcnow()
        
        db.session.commit()
        
        flash('服务已开始！', 'info')
        return redirect(url_for('driver.order_detail', order_id=order_id))
    
    except Exception as e:
        db.session.rollback()
        flash('开始服务失败，请稍后重试。', 'danger')
        return redirect(url_for('driver.orders'))

@driver.route('/order/<int:order_id>/complete', methods=['POST'])
@login_required
def complete_order(order_id):
    if current_user.user_type != 'driver':
        abort(403)
    
    try:
        order = db.session.query(Order).filter(
            Order.id == order_id
        ).with_for_update().first()
        
        if not order:
            abort(404)
        
        if order.driver_id != current_user.id:
            abort(403)
        
        if order.status != 'in_progress':
            flash('该订单无法完成。', 'danger')
            return redirect(url_for('driver.order_detail', order_id=order_id))
        
        driver_info = db.session.query(Driver).filter(
            Driver.user_id == current_user.id
        ).with_for_update().first()
        
        if not driver_info:
            flash('司机信息不存在，请联系管理员。', 'danger')
            return redirect(url_for('driver.dashboard'))
        
        order.status = 'completed'
        order.completed_at = datetime.utcnow()
        
        driver_info.status = 'available'
        driver_info.total_orders += 1
        driver_info.completed_orders += 1
        
        db.session.commit()
        
        flash('订单已完成！', 'success')
        return redirect(url_for('driver.order_detail', order_id=order_id))
    
    except Exception as e:
        db.session.rollback()
        flash('完成订单失败，请稍后重试。', 'danger')
        return redirect(url_for('driver.orders'))

@driver.route('/settlements')
@login_required
def settlements():
    if current_user.user_type != 'driver':
        abort(403)
    
    settlements = Settlement.query.filter_by(driver_id=current_user.id).order_by(
        Settlement.created_at.desc()
    ).all()
    
    return render_template('driver/settlements.html', 
                          title='结算记录',
                          settlements=settlements)

@driver.route('/settlement/<int:settlement_id>')
@login_required
def settlement_detail(settlement_id):
    if current_user.user_type != 'driver':
        abort(403)
    
    settlement = Settlement.query.get_or_404(settlement_id)
    
    if settlement.driver_id != current_user.id:
        abort(403)
    
    return render_template('driver/settlement_detail.html', 
                          title=f'结算详情 - {settlement.settlement_number}',
                          settlement=settlement)
