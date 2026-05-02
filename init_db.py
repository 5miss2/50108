from app import create_app, db
from app.models import User, Customer, Driver, Vehicle, Order, Review, Settlement

app = create_app()

with app.app_context():
    print('正在创建数据库表...')
    db.create_all()
    print('数据库表创建成功！')
    
    print('正在创建默认管理员账户...')
    
    admin = User.query.filter_by(username='admin').first()
    if not admin:
        admin = User(
            username='admin',
            email='admin@moving.com',
            phone='13800138000',
            user_type='admin'
        )
        admin.set_password('admin123')
        db.session.add(admin)
        db.session.commit()
        print('管理员账户创建成功！')
        print('用户名: admin')
        print('密码: admin123')
    else:
        print('管理员账户已存在。')
    
    print('数据库初始化完成！')
