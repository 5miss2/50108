from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin
from app import db, login

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(64), index=True, unique=True)
    email = db.Column(db.String(120), index=True, unique=True)
    phone = db.Column(db.String(20))
    password_hash = db.Column(db.String(256))
    user_type = db.Column(db.String(20))  # customer, driver, admin
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_active = db.Column(db.Boolean, default=True)
    
    customer = db.relationship('Customer', backref='user', uselist=False, lazy=True)
    driver = db.relationship('Driver', backref='user', uselist=False, lazy=True)
    orders_as_customer = db.relationship('Order', foreign_keys='Order.customer_id', backref='customer_user', lazy='dynamic')
    orders_as_driver = db.relationship('Order', foreign_keys='Order.driver_id', backref='driver_user', lazy='dynamic')
    reviews_written = db.relationship('Review', foreign_keys='Review.customer_id', backref='reviewer', lazy='dynamic')
    reviews_received = db.relationship('Review', foreign_keys='Review.driver_id', backref='reviewee', lazy='dynamic')
    settlements = db.relationship('Settlement', backref='driver', lazy='dynamic')
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def __repr__(self):
        return f'<User {self.username}>'

class Customer(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    address = db.Column(db.String(256))
    default_pickup = db.Column(db.String(256))
    default_destination = db.Column(db.String(256))
    
    def __repr__(self):
        return f'<Customer {self.user.username}>'

class Driver(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    license_number = db.Column(db.String(50), unique=True)
    license_plate = db.Column(db.String(20))
    vehicle_type = db.Column(db.String(50))  # small, medium, large
    status = db.Column(db.String(20), default='available')  # available, on_order, offline
    rating = db.Column(db.Float, default=5.0)
    total_orders = db.Column(db.Integer, default=0)
    completed_orders = db.Column(db.Integer, default=0)
    current_location = db.Column(db.String(256))
    bank_account = db.Column(db.String(50))
    
    def __repr__(self):
        return f'<Driver {self.user.username}>'

class Vehicle(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    license_plate = db.Column(db.String(20), unique=True, nullable=False)
    vehicle_type = db.Column(db.String(50), nullable=False)  # small, medium, large
    capacity = db.Column(db.String(100))  # 载重/容积
    driver_id = db.Column(db.Integer, db.ForeignKey('driver.id'))
    status = db.Column(db.String(20), default='available')  # available, in_use, maintenance
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    driver = db.relationship('Driver', backref='vehicles', lazy=True)
    
    def __repr__(self):
        return f'<Vehicle {self.license_plate}>'

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_number = db.Column(db.String(20), unique=True, nullable=False)
    customer_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    driver_id = db.Column(db.Integer, db.ForeignKey('user.id'))
    vehicle_id = db.Column(db.Integer, db.ForeignKey('vehicle.id'))
    
    pickup_address = db.Column(db.String(256), nullable=False)
    pickup_lat = db.Column(db.Float)
    pickup_lng = db.Column(db.Float)
    destination_address = db.Column(db.String(256), nullable=False)
    destination_lat = db.Column(db.Float)
    destination_lng = db.Column(db.Float)
    
    move_date = db.Column(db.DateTime, nullable=False)
    move_time = db.Column(db.String(20))
    
    vehicle_type = db.Column(db.String(50))  # small, medium, large
    items_description = db.Column(db.Text)
    special_requirements = db.Column(db.Text)
    
    distance = db.Column(db.Float)
    estimated_duration = db.Column(db.Integer)
    base_cost = db.Column(db.Float)
    additional_cost = db.Column(db.Float, default=0)
    total_cost = db.Column(db.Float)
    
    status = db.Column(db.String(20), default='pending')
    # pending: 待派单, assigned: 已派单, accepted: 司机已接单, 
    # in_progress: 进行中, completed: 已完成, cancelled: 已取消
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    accepted_at = db.Column(db.DateTime)
    started_at = db.Column(db.DateTime)
    completed_at = db.Column(db.DateTime)
    cancelled_at = db.Column(db.DateTime)
    
    vehicle = db.relationship('Vehicle', backref='orders', lazy=True)
    
    def __repr__(self):
        return f'<Order {self.order_number}>'

class Review(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=False)
    customer_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    driver_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    
    rating = db.Column(db.Integer, nullable=False)  # 1-5
    comment = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    order = db.relationship('Order', backref='review', uselist=False, lazy=True)
    
    def __repr__(self):
        return f'<Review {self.id} for Order {self.order_id}>'

class Settlement(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    settlement_number = db.Column(db.String(20), unique=True, nullable=False)
    driver_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    
    total_orders = db.Column(db.Integer, default=0)
    total_amount = db.Column(db.Float, default=0)
    platform_fee = db.Column(db.Float, default=0)
    driver_earnings = db.Column(db.Float, default=0)
    
    status = db.Column(db.String(20), default='pending')  # pending, processing, completed
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    processed_at = db.Column(db.DateTime)
    completed_at = db.Column(db.DateTime)
    
    def __repr__(self):
        return f'<Settlement {self.settlement_number}>'
