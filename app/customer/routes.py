from flask import render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from datetime import datetime
from app import db
from app.customer import customer
from app.customer.forms import OrderForm, ReviewForm
from app.models import Order, Driver, Review, User

def generate_order_number():
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    return f'MO{timestamp}'

@customer.route('/dashboard')
@login_required
def dashboard():
    if current_user.user_type != 'customer':
        abort(403)
    
    total_orders = Order.query.filter_by(customer_id=current_user.id).count()
    pending_orders = Order.query.filter_by(customer_id=current_user.id, status='pending').count()
    in_progress_orders = Order.query.filter_by(customer_id=current_user.id).filter(
        Order.status.in_(['assigned', 'accepted', 'in_progress'])
    ).count()
    completed_orders = Order.query.filter_by(customer_id=current_user.id, status='completed').count()
    
    recent_orders = Order.query.filter_by(customer_id=current_user.id).order_by(
        Order.created_at.desc()
    ).limit(5).all()
    
    return render_template('customer/dashboard.html', 
                          title='客户中心',
                          total_orders=total_orders,
                          pending_orders=pending_orders,
                          in_progress_orders=in_progress_orders,
                          completed_orders=completed_orders,
                          recent_orders=recent_orders,
                          now=datetime.now())

@customer.route('/order/new', methods=['GET', 'POST'])
@login_required
def new_order():
    if current_user.user_type != 'customer':
        abort(403)
    
    form = OrderForm()
    if form.validate_on_submit():
        order = Order(
            order_number=generate_order_number(),
            customer_id=current_user.id,
            pickup_address=form.pickup_address.data,
            destination_address=form.destination_address.data,
            move_date=form.move_date.data,
            move_time=form.move_time.data,
            vehicle_type=form.vehicle_type.data,
            items_description=form.items_description.data,
            special_requirements=form.special_requirements.data,
            status='pending'
        )
        
        base_cost = calculate_cost(form.vehicle_type.data)
        order.base_cost = base_cost
        order.total_cost = base_cost
        
        db.session.add(order)
        db.session.commit()
        
        flash('订单提交成功！我们将尽快为您安排司机。', 'success')
        return redirect(url_for('customer.order_detail', order_id=order.id))
    
    return render_template('customer/new_order.html', title='创建订单', form=form)

@customer.route('/orders')
@login_required
def orders():
    if current_user.user_type != 'customer':
        abort(403)
    
    status_filter = request.args.get('status', 'all')
    
    query = Order.query.filter_by(customer_id=current_user.id)
    
    if status_filter != 'all':
        query = query.filter_by(status=status_filter)
    
    orders = query.order_by(Order.created_at.desc()).all()
    
    return render_template('customer/orders.html', 
                          title='我的订单', 
                          orders=orders,
                          status_filter=status_filter)

@customer.route('/order/<int:order_id>')
@login_required
def order_detail(order_id):
    if current_user.user_type != 'customer':
        abort(403)
    
    order = Order.query.get_or_404(order_id)
    
    if order.customer_id != current_user.id:
        abort(403)
    
    review = Review.query.filter_by(order_id=order.id).first()
    driver_info = None
    
    if order.driver_id:
        driver_info = Driver.query.filter_by(user_id=order.driver_id).first()
    
    return render_template('customer/order_detail.html', 
                          title=f'订单详情 - {order.order_number}',
                          order=order,
                          review=review,
                          driver_info=driver_info)

@customer.route('/order/<int:order_id>/cancel', methods=['POST'])
@login_required
def cancel_order(order_id):
    if current_user.user_type != 'customer':
        abort(403)
    
    try:
        order = db.session.query(Order).filter(
            Order.id == order_id
        ).with_for_update().first()
        
        if not order:
            abort(404)
        
        if order.customer_id != current_user.id:
            abort(403)
        
        if order.status not in ['pending', 'assigned']:
            flash('该订单无法取消。', 'danger')
            return redirect(url_for('customer.order_detail', order_id=order.id))
        
        if order.status == 'assigned' and order.driver_id is not None:
            driver = db.session.query(Driver).filter(
                Driver.user_id == order.driver_id
            ).with_for_update().first()
            
            if driver and driver.status == 'on_order':
                driver.status = 'available'
        
        order.status = 'cancelled'
        order.cancelled_at = datetime.utcnow()
        
        db.session.commit()
        
        flash('订单已取消。', 'info')
        return redirect(url_for('customer.orders'))
    
    except Exception as e:
        db.session.rollback()
        flash('取消订单失败，请稍后重试。', 'danger')
        return redirect(url_for('customer.order_detail', order_id=order_id))

@customer.route('/order/<int:order_id>/review', methods=['GET', 'POST'])
@login_required
def review_order(order_id):
    if current_user.user_type != 'customer':
        abort(403)
    
    order = Order.query.get_or_404(order_id)
    
    if order.customer_id != current_user.id:
        abort(403)
    
    if order.status != 'completed':
        flash('只有已完成的订单才能评价。', 'warning')
        return redirect(url_for('customer.order_detail', order_id=order.id))
    
    existing_review = Review.query.filter_by(order_id=order.id).first()
    if existing_review:
        flash('您已经评价过此订单。', 'warning')
        return redirect(url_for('customer.order_detail', order_id=order.id))
    
    form = ReviewForm()
    if form.validate_on_submit():
        review = Review(
            order_id=order.id,
            customer_id=current_user.id,
            driver_id=order.driver_id,
            rating=int(form.rating.data),
            comment=form.comment.data
        )
        db.session.add(review)
        
        if order.driver_id:
            driver = Driver.query.filter_by(user_id=order.driver_id).first()
            if driver:
                all_reviews = Review.query.filter_by(driver_id=order.driver_id).all()
                total_rating = sum(r.rating for r in all_reviews) + int(form.rating.data)
                driver.rating = total_rating / (len(all_reviews) + 1)
        
        db.session.commit()
        flash('评价提交成功！', 'success')
        return redirect(url_for('customer.order_detail', order_id=order.id))
    
    return render_template('customer/review_order.html', 
                          title='评价订单',
                          order=order,
                          form=form)

def calculate_cost(vehicle_type):
    base_prices = {
        'small': 199.0,
        'medium': 299.0,
        'large': 399.0
    }
    return base_prices.get(vehicle_type, 299.0)
