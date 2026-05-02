from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, SubmitField, SelectField, TextAreaField, DateTimeField, FloatField
from wtforms.validators import ValidationError, DataRequired, Email, EqualTo, Length, NumberRange
from datetime import datetime

class OrderForm(FlaskForm):
    pickup_address = StringField('取货地址', validators=[DataRequired(), Length(max=256)])
    destination_address = StringField('送货地址', validators=[DataRequired(), Length(max=256)])
    move_date = DateTimeField('搬家日期', format='%Y-%m-%d', validators=[DataRequired()])
    move_time = SelectField('搬家时间', choices=[
        ('morning', '上午 (8:00-12:00)'),
        ('afternoon', '下午 (12:00-18:00)'),
        ('evening', '晚上 (18:00-22:00)'),
        ('anytime', '任意时间')
    ], validators=[DataRequired()])
    vehicle_type = SelectField('车辆类型', choices=[
        ('small', '小型货车 (适合小件搬家)'),
        ('medium', '中型货车 (适合普通搬家)'),
        ('large', '大型货车 (适合大型搬家)')
    ], validators=[DataRequired()])
    items_description = TextAreaField('物品描述', validators=[Length(max=500)])
    special_requirements = TextAreaField('特殊要求', validators=[Length(max=500)])
    submit = SubmitField('提交订单')
    
    def validate_move_date(self, move_date):
        if move_date.data.date() < datetime.now().date():
            raise ValidationError('搬家日期不能早于今天。')

class ReviewForm(FlaskForm):
    rating = SelectField('评分', choices=[
        ('5', '5分 - 非常满意'),
        ('4', '4分 - 满意'),
        ('3', '3分 - 一般'),
        ('2', '2分 - 不满意'),
        ('1', '1分 - 非常不满意')
    ], validators=[DataRequired()])
    comment = TextAreaField('评价内容', validators=[Length(max=500)])
    submit = SubmitField('提交评价')
