"""Blogger Management System - Database Models"""
import os
from datetime import datetime, date
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


class User(db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    name = db.Column(db.String(80))
    role = db.Column(db.String(20), default='staff')  # admin / manager / staff
    avatar = db.Column(db.String(255), default='')
    phone = db.Column(db.String(20), default='')
    email = db.Column(db.String(120), default='')
    status = db.Column(db.String(10), default='active')  # active / disabled
    created_at = db.Column(db.DateTime, default=datetime.now)

    def set_password(self, pw):
        self.password_hash = generate_password_hash(pw)

    def check_password(self, pw):
        return check_password_hash(self.password_hash, pw)

    def to_dict(self):
        return {
            'id': self.id, 'username': self.username, 'name': self.name,
            'role': self.role, 'avatar': self.avatar, 'phone': self.phone,
            'email': self.email, 'status': self.status,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M') if self.created_at else ''
        }


class Order(db.Model):
    __tablename__ = 'orders'
    id = db.Column(db.Integer, primary_key=True)
    order_no = db.Column(db.String(60), unique=True, nullable=False)
    platform = db.Column(db.String(20), default='')  # 小红书/抖音/微博/B站
    blogger_name = db.Column(db.String(100), default='')
    brand = db.Column(db.String(100), default='')
    product_type = db.Column(db.String(50), default='')  # 产品类型
    content_type = db.Column(db.String(30), default='')  # 图文/视频/直播
    cost = db.Column(db.Float, default=0)  # 成本
    quote = db.Column(db.Float, default=0)  # 报价
    status = db.Column(db.String(20), default='待接收')  # 待接收/执行中/执行完成/审核中/完结/已结算
    receive_date = db.Column(db.Date, nullable=True)
    execute_date = db.Column(db.Date, nullable=True)
    complete_date = db.Column(db.Date, nullable=True)
    settle_date = db.Column(db.Date, nullable=True)
    customer = db.Column(db.String(100), default='')
    remark = db.Column(db.Text, default='')
    created_by = db.Column(db.String(80), default='')
    created_at = db.Column(db.DateTime, default=datetime.now)

    @property
    def profit(self):
        return self.quote - self.cost

    def to_dict(self):
        return {
            'id': self.id, 'order_no': self.order_no, 'platform': self.platform,
            'blogger_name': self.blogger_name, 'brand': self.brand,
            'product_type': self.product_type, 'content_type': self.content_type,
            'cost': self.cost, 'quote': self.quote, 'profit': self.profit,
            'status': self.status,
            'receive_date': self.receive_date.strftime('%Y-%m-%d') if self.receive_date else '',
            'execute_date': self.execute_date.strftime('%Y-%m-%d') if self.execute_date else '',
            'complete_date': self.complete_date.strftime('%Y-%m-%d') if self.complete_date else '',
            'settle_date': self.settle_date.strftime('%Y-%m-%d') if self.settle_date else '',
            'customer': self.customer, 'remark': self.remark,
            'created_by': self.created_by,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M') if self.created_at else ''
        }


class CustomerPayment(db.Model):
    __tablename__ = 'customer_payments'
    id = db.Column(db.Integer, primary_key=True)
    payment_no = db.Column(db.String(60), unique=True, nullable=False)
    customer = db.Column(db.String(100), default='')
    order_no = db.Column(db.String(60), default='')
    amount = db.Column(db.Float, default=0)
    payment_date = db.Column(db.Date, nullable=True)
    status = db.Column(db.String(20), default='待打款')  # 待打款/已打款/已核销
    method = db.Column(db.String(30), default='')  # 银行转账/支付宝/微信
    remark = db.Column(db.Text, default='')
    created_at = db.Column(db.DateTime, default=datetime.now)

    def to_dict(self):
        return {
            'id': self.id, 'payment_no': self.payment_no, 'customer': self.customer,
            'order_no': self.order_no, 'amount': self.amount,
            'payment_date': self.payment_date.strftime('%Y-%m-%d') if self.payment_date else '',
            'status': self.status, 'method': self.method, 'remark': self.remark,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M') if self.created_at else ''
        }


class Blogger(db.Model):
    """博主库"""
    __tablename__ = 'bloggers'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    platform = db.Column(db.String(20), default='')  # 小红书/抖音/微博/B站
    fans_count = db.Column(db.String(30), default='')  # 粉丝数
    like_count = db.Column(db.String(30), default='')  # 赞藏数
    homepage_url = db.Column(db.String(500), default='')
    cooperation_count = db.Column(db.Integer, default=0)
    contact = db.Column(db.String(100), default='')
    category = db.Column(db.String(50), default='')
    price = db.Column(db.Float, default=0)
    remark = db.Column(db.Text, default='')
    created_at = db.Column(db.DateTime, default=datetime.now)

    def to_dict(self):
        return {
            'id': self.id, 'name': self.name, 'platform': self.platform,
            'fans_count': self.fans_count, 'like_count': self.like_count,
            'homepage_url': self.homepage_url, 'cooperation_count': self.cooperation_count,
            'contact': self.contact, 'category': self.category, 'price': self.price,
            'remark': self.remark,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M') if self.created_at else ''
        }


class BloggerPrice(db.Model):
    """博主底价查询"""
    __tablename__ = 'blogger_prices'
    id = db.Column(db.Integer, primary_key=True)
    blogger_name = db.Column(db.String(100), nullable=False)
    brand = db.Column(db.String(100), default='')
    product_type = db.Column(db.String(50), default='')
    platform = db.Column(db.String(20), default='')
    min_price = db.Column(db.Float, default=0)
    max_price = db.Column(db.Float, default=0)
    base_price = db.Column(db.Float, default=0)
    remark = db.Column(db.Text, default='')
    created_at = db.Column(db.DateTime, default=datetime.now)

    def to_dict(self):
        return {
            'id': self.id, 'blogger_name': self.blogger_name, 'brand': self.brand,
            'product_type': self.product_type, 'platform': self.platform,
            'min_price': self.min_price, 'max_price': self.max_price,
            'base_price': self.base_price, 'remark': self.remark,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M') if self.created_at else ''
        }


class PaymentPool(db.Model):
    """公共领款池"""
    __tablename__ = 'payment_pool'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    amount = db.Column(db.Float, default=0)
    source = db.Column(db.String(100), default='')
    claim_deadline = db.Column(db.Date, nullable=True)
    status = db.Column(db.String(20), default='可领取')  # 可领取/已领取/已过期
    claimed_by = db.Column(db.String(80), default='')
    claim_date = db.Column(db.Date, nullable=True)
    remark = db.Column(db.Text, default='')
    created_at = db.Column(db.DateTime, default=datetime.now)

    def to_dict(self):
        return {
            'id': self.id, 'title': self.title, 'amount': self.amount,
            'source': self.source,
            'claim_deadline': self.claim_deadline.strftime('%Y-%m-%d') if self.claim_deadline else '',
            'status': self.status, 'claimed_by': self.claimed_by,
            'claim_date': self.claim_date.strftime('%Y-%m-%d') if self.claim_date else '',
            'remark': self.remark,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M') if self.created_at else ''
        }


class MyPayment(db.Model):
    """我的领款"""
    __tablename__ = 'my_payments'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    amount = db.Column(db.Float, default=0)
    source = db.Column(db.String(100), default='')
    claim_date = db.Column(db.Date, nullable=True)
    status = db.Column(db.String(20), default='已领取')  # 已领取/已核销/已退回
    remark = db.Column(db.Text, default='')
    claimed_by = db.Column(db.String(80), default='')
    created_at = db.Column(db.DateTime, default=datetime.now)

    def to_dict(self):
        return {
            'id': self.id, 'title': self.title, 'amount': self.amount,
            'source': self.source,
            'claim_date': self.claim_date.strftime('%Y-%m-%d') if self.claim_date else '',
            'status': self.status, 'remark': self.remark, 'claimed_by': self.claimed_by,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M') if self.created_at else ''
        }


class Knowledge(db.Model):
    """知识库"""
    __tablename__ = 'knowledge'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    category = db.Column(db.String(50), default='')  # 平台规则/合作流程/话术模板/案例分析
    content = db.Column(db.Text, default='')
    tags = db.Column(db.String(200), default='')
    author = db.Column(db.String(80), default='')
    views = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.now)

    def to_dict(self):
        return {
            'id': self.id, 'title': self.title, 'category': self.category,
            'content': self.content, 'tags': self.tags, 'author': self.author,
            'views': self.views,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M') if self.created_at else ''
        }


class DailyTask(db.Model):
    """日常工作"""
    __tablename__ = 'daily_tasks'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, default='')
    priority = db.Column(db.String(10), default='中')  # 高/中/低
    status = db.Column(db.String(20), default='待办')  # 待办/进行中/已完成
    due_date = db.Column(db.Date, nullable=True)
    assignee = db.Column(db.String(80), default='')
    created_at = db.Column(db.DateTime, default=datetime.now)

    def to_dict(self):
        return {
            'id': self.id, 'title': self.title, 'description': self.description,
            'priority': self.priority, 'status': self.status,
            'due_date': self.due_date.strftime('%Y-%m-%d') if self.due_date else '',
            'assignee': self.assignee,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M') if self.created_at else ''
        }


class Blacklist(db.Model):
    """恶劣品牌or博主公示"""
    __tablename__ = 'blacklist'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    type = db.Column(db.String(20), default='品牌')  # 品牌/博主
    platform = db.Column(db.String(20), default='')
    reason = db.Column(db.Text, default='')
    severity = db.Column(db.String(10), default='中')  # 严重/中/轻
    date = db.Column(db.Date, nullable=True)
    reporter = db.Column(db.String(80), default='')
    remark = db.Column(db.Text, default='')
    created_at = db.Column(db.DateTime, default=datetime.now)

    def to_dict(self):
        return {
            'id': self.id, 'name': self.name, 'type': self.type,
            'platform': self.platform, 'reason': self.reason,
            'severity': self.severity,
            'date': self.date.strftime('%Y-%m-%d') if self.date else '',
            'reporter': self.reporter, 'remark': self.remark,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M') if self.created_at else ''
        }


class XhsBlogger(db.Model):
    """小红书博主总表"""
    __tablename__ = 'xhs_bloggers'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(30), default='穿搭')  # 穿搭/vlog/美妆/穿搭男/母婴/家居/情侣
    age = db.Column(db.String(20), default='')
    region = db.Column(db.String(50), default='')
    style = db.Column(db.String(100), default='')
    fans_count = db.Column(db.String(30), default='')
    like_count = db.Column(db.String(30), default='')
    price = db.Column(db.Float, default=0)
    homepage_url = db.Column(db.String(500), default='')
    contact = db.Column(db.String(100), default='')
    cooperation_count = db.Column(db.Integer, default=0)
    remark = db.Column(db.Text, default='')
    created_at = db.Column(db.DateTime, default=datetime.now)

    def to_dict(self):
        return {
            'id': self.id, 'name': self.name, 'category': self.category,
            'age': self.age, 'region': self.region, 'style': self.style,
            'fans_count': self.fans_count, 'like_count': self.like_count,
            'price': self.price, 'homepage_url': self.homepage_url,
            'contact': self.contact, 'cooperation_count': self.cooperation_count,
            'remark': self.remark,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M') if self.created_at else ''
        }


class DouyinBlogger(db.Model):
    """抖音博主总表"""
    __tablename__ = 'douyin_bloggers'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(30), default='穿搭')  # 穿搭/直播/其他/明星资源/媒介评分
    age = db.Column(db.String(20), default='')
    region = db.Column(db.String(50), default='')
    style = db.Column(db.String(100), default='')
    fans_count = db.Column(db.String(30), default='')
    like_count = db.Column(db.String(30), default='')
    price = db.Column(db.Float, default=0)
    homepage_url = db.Column(db.String(500), default='')
    contact = db.Column(db.String(100), default='')
    cooperation_count = db.Column(db.Integer, default=0)
    remark = db.Column(db.Text, default='')
    created_at = db.Column(db.DateTime, default=datetime.now)

    def to_dict(self):
        return {
            'id': self.id, 'name': self.name, 'category': self.category,
            'age': self.age, 'region': self.region, 'style': self.style,
            'fans_count': self.fans_count, 'like_count': self.like_count,
            'price': self.price, 'homepage_url': self.homepage_url,
            'contact': self.contact, 'cooperation_count': self.cooperation_count,
            'remark': self.remark,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M') if self.created_at else ''
        }


class Message(db.Model):
    """消息"""
    __tablename__ = 'messages'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, default='')
    msg_type = db.Column(db.String(20), default='系统')  # 系统/订单/领款/任务
    sender = db.Column(db.String(80), default='系统')
    receiver = db.Column(db.String(80), default='')  # 空=全员
    is_read = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.now)

    def to_dict(self):
        return {
            'id': self.id, 'title': self.title, 'content': self.content,
            'msg_type': self.msg_type, 'sender': self.sender, 'receiver': self.receiver,
            'is_read': self.is_read,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M') if self.created_at else ''
        }


class OperationLog(db.Model):
    """操作日志"""
    __tablename__ = 'operation_logs'
    id = db.Column(db.Integer, primary_key=True)
    user = db.Column(db.String(80), default='')
    action = db.Column(db.String(200), default='')
    module = db.Column(db.String(50), default='')
    ip = db.Column(db.String(50), default='')
    created_at = db.Column(db.DateTime, default=datetime.now)

    def to_dict(self):
        return {
            'id': self.id, 'user': self.user, 'action': self.action,
            'module': self.module, 'ip': self.ip,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S') if self.created_at else ''
        }
