"""Blogger Management System - Flask Application"""
import os
import random
from datetime import datetime, date, timedelta
from flask import Flask, request, jsonify, session, send_from_directory
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from functools import wraps
from models import db, User, Order, CustomerPayment, Blogger, BloggerPrice, \
    PaymentPool, MyPayment, Knowledge, DailyTask, Blacklist, \
    XhsBlogger, DouyinBlogger, Message, OperationLog

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DB_PATH = os.path.join(BASE_DIR, 'blogger.db')

app = Flask(__name__, static_folder='static', static_url_path='/static')

# Cloud database: use DATABASE_URL (PostgreSQL) if available, otherwise SQLite
_database_url = os.environ.get('DATABASE_URL')
if _database_url:
    # Render/Heroku provide postgres:// but SQLAlchemy needs postgresql://
    if _database_url.startswith('postgres://'):
        _database_url = _database_url.replace('postgres://', 'postgresql://', 1)
    app.config['SQLALCHEMY_DATABASE_URI'] = _database_url
else:
    app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{DB_PATH}'

app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'blogger-mgmt-secret-2024')
app.config['SEND_FILE_MAX_AGE_DEFAULT'] = 0  # Disable static file caching
db.init_app(app)
CORS(app, supports_credentials=True)

@app.after_request
def add_no_cache_headers(response):
    if 'static' in request.path:
        response.headers['Cache-Control'] = 'no-cache, no-store, must-revalidate'
        response.headers['Pragma'] = 'no-cache'
        response.headers['Expires'] = '0'
    return response

# ==================== Auth ====================

def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'code': 401, 'message': '请先登录'})
        return f(*args, **kwargs)
    return wrapper

def admin_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'code': 401, 'message': '请先登录'})
        if session.get('role') != 'admin':
            return jsonify({'code': 403, 'message': '权限不足'})
        return f(*args, **kwargs)
    return wrapper

def current_user():
    uid = session.get('user_id')
    if uid:
        return User.query.get(uid)
    return None

def log_action(action, module=''):
    u = current_user()
    log = OperationLog(user=u.name if u else '', action=action, module=module, ip=request.remote_addr)
    db.session.add(log)
    db.session.commit()


@app.route('/api/auth/login', methods=['POST'])
def auth_login():
    data = request.get_json()
    username = data.get('username', '').strip()
    password = data.get('password', '')
    user = User.query.filter_by(username=username).first()
    if not user or not user.check_password(password):
        return jsonify({'code': 1, 'message': '用户名或密码错误'})
    if user.status != 'active':
        return jsonify({'code': 1, 'message': '账号已被禁用'})
    session['user_id'] = user.id
    session['role'] = user.role
    session['username'] = user.username
    log_action(f'用户 {user.username} 登录', '认证')
    return jsonify({'code': 0, 'data': user.to_dict()})


@app.route('/api/auth/logout', methods=['POST'])
def auth_logout():
    log_action('用户登出', '认证')
    session.clear()
    return jsonify({'code': 0})


@app.route('/api/auth/info', methods=['GET'])
def auth_info():
    u = current_user()
    if not u:
        return jsonify({'code': 401, 'message': '未登录'})
    return jsonify({'code': 0, 'data': u.to_dict()})


@app.route('/api/auth/password', methods=['POST'])
@login_required
def auth_password():
    data = request.get_json()
    u = current_user()
    if not u.check_password(data.get('old_password', '')):
        return jsonify({'code': 1, 'message': '原密码错误'})
    u.set_password(data.get('new_password', ''))
    db.session.commit()
    return jsonify({'code': 0, 'message': '密码修改成功'})


# ==================== Generic CRUD Helper ====================

def crud_list(model, filters=None):
    q = model.query
    if filters:
        for key, val in filters.items():
            if val:
                col = getattr(model, key, None)
                if col is not None:
                    q = q.filter(col.contains(val))
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 20, type=int)
    pag = q.order_by(model.id.desc()).paginate(page=page, per_page=per_page, error_out=False)
    return jsonify({
        'code': 0,
        'data': {
            'list': [r.to_dict() for r in pag.items],
            'total': pag.total,
            'page': page,
            'per_page': per_page
        }
    })

def crud_create(model, data):
    obj = model()
    for k, v in data.items():
        if hasattr(obj, k) and v is not None:
            if k.endswith('_date') and v:
                try:
                    v = datetime.strptime(v[:10], '%Y-%m-%d').date()
                except:
                    v = None
            setattr(obj, k, v)
    db.session.add(obj)
    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        raise Exception(f'数据库写入失败: {str(e)}')
    return obj

def crud_update(model, oid, data):
    obj = model.query.get(oid)
    if not obj:
        return None
    for k, v in data.items():
        if hasattr(obj, k):
            if k.endswith('_date') and v:
                try:
                    v = datetime.strptime(v[:10], '%Y-%m-%d').date()
                except:
                    v = None
            setattr(obj, k, v)
    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        raise Exception(f'数据库更新失败: {str(e)}')
    return obj

def crud_delete(model, oid):
    obj = model.query.get(oid)
    if not obj:
        return False
    db.session.delete(obj)
    db.session.commit()
    return True


# ==================== Orders ====================

@app.route('/api/orders', methods=['GET'])
@login_required
def orders_list():
    filters = {}
    for k in ['order_no', 'blogger_name', 'brand', 'platform', 'status', 'customer']:
        v = request.args.get(k, '')
        if v:
            filters[k] = v
    return crud_list(Order, filters if filters else None)


@app.route('/api/orders', methods=['POST'])
@login_required
def orders_create():
    data = request.get_json()
    data['order_no'] = data.get('order_no') or f'ORD{datetime.now().strftime("%Y%m%d%H%M%S")}'
    data['created_by'] = session.get('username', '')
    obj = crud_create(Order, data)
    log_action(f'创建订单 {obj.order_no}', '订单管理')
    return jsonify({'code': 0, 'data': obj.to_dict()})


@app.route('/api/orders/<int:oid>', methods=['PUT'])
@login_required
def orders_update(oid):
    data = request.get_json()
    obj = crud_update(Order, oid, data)
    if not obj:
        return jsonify({'code': 1, 'message': '订单不存在'})
    log_action(f'修改订单 {obj.order_no}', '订单管理')
    return jsonify({'code': 0, 'data': obj.to_dict()})


@app.route('/api/orders/<int:oid>', methods=['DELETE'])
@login_required
def orders_delete(oid):
    if crud_delete(Order, oid):
        log_action(f'删除订单 ID={oid}', '订单管理')
        return jsonify({'code': 0})
    return jsonify({'code': 1, 'message': '订单不存在'})


@app.route('/api/orders/stats', methods=['GET'])
@login_required
def orders_stats():
    orders = Order.query.all()
    status_count = {}
    total_cost = total_quote = total_profit = 0
    for o in orders:
        status_count[o.status] = status_count.get(o.status, 0) + 1
        total_cost += o.cost
        total_quote += o.quote
        total_profit += o.profit
    return jsonify({'code': 0, 'data': {
        'total': len(orders),
        'status_count': status_count,
        'total_cost': total_cost,
        'total_quote': total_quote,
        'total_profit': total_profit
    }})


# ==================== Customer Payments ====================

@app.route('/api/customer-payments', methods=['GET'])
@login_required
def cp_list():
    return crud_list(CustomerPayment)

@app.route('/api/customer-payments', methods=['POST'])
@login_required
def cp_create():
    data = request.get_json()
    data['payment_no'] = data.get('payment_no') or f'PAY{datetime.now().strftime("%Y%m%d%H%M%S")}'
    obj = crud_create(CustomerPayment, data)
    log_action(f'创建客户打款 {obj.payment_no}', '客户打款')
    return jsonify({'code': 0, 'data': obj.to_dict()})

@app.route('/api/customer-payments/<int:oid>', methods=['PUT'])
@login_required
def cp_update(oid):
    data = request.get_json()
    obj = crud_update(CustomerPayment, oid, data)
    if not obj:
        return jsonify({'code': 1, 'message': '记录不存在'})
    return jsonify({'code': 0, 'data': obj.to_dict()})

@app.route('/api/customer-payments/<int:oid>', methods=['DELETE'])
@login_required
def cp_delete(oid):
    if crud_delete(CustomerPayment, oid):
        return jsonify({'code': 0})
    return jsonify({'code': 1, 'message': '记录不存在'})


# ==================== Bloggers ====================

@app.route('/api/bloggers', methods=['GET'])
@login_required
def bloggers_list():
    return crud_list(Blogger)

@app.route('/api/bloggers', methods=['POST'])
@login_required
def bloggers_create():
    data = request.get_json()
    obj = crud_create(Blogger, data)
    log_action(f'创建博主 {obj.name}', '博主管理')
    return jsonify({'code': 0, 'data': obj.to_dict()})

@app.route('/api/bloggers/<int:oid>', methods=['PUT'])
@login_required
def bloggers_update(oid):
    data = request.get_json()
    obj = crud_update(Blogger, oid, data)
    if not obj:
        return jsonify({'code': 1, 'message': '博主不存在'})
    return jsonify({'code': 0, 'data': obj.to_dict()})

@app.route('/api/bloggers/<int:oid>', methods=['DELETE'])
@login_required
def bloggers_delete(oid):
    if crud_delete(Blogger, oid):
        return jsonify({'code': 0})
    return jsonify({'code': 1, 'message': '博主不存在'})


# ==================== Blogger Prices ====================

@app.route('/api/blogger-prices', methods=['GET'])
@login_required
def bp_list():
    return crud_list(BloggerPrice)

@app.route('/api/blogger-prices', methods=['POST'])
@login_required
def bp_create():
    data = request.get_json()
    obj = crud_create(BloggerPrice, data)
    return jsonify({'code': 0, 'data': obj.to_dict()})

@app.route('/api/blogger-prices/<int:oid>', methods=['PUT'])
@login_required
def bp_update(oid):
    data = request.get_json()
    obj = crud_update(BloggerPrice, oid, data)
    if not obj:
        return jsonify({'code': 1, 'message': '记录不存在'})
    return jsonify({'code': 0, 'data': obj.to_dict()})

@app.route('/api/blogger-prices/<int:oid>', methods=['DELETE'])
@login_required
def bp_delete(oid):
    if crud_delete(BloggerPrice, oid):
        return jsonify({'code': 0})
    return jsonify({'code': 1, 'message': '记录不存在'})


# ==================== Payment Pool ====================

@app.route('/api/payment-pool', methods=['GET'])
@login_required
def pp_list():
    return crud_list(PaymentPool)

@app.route('/api/payment-pool', methods=['POST'])
@login_required
def pp_create():
    data = request.get_json()
    obj = crud_create(PaymentPool, data)
    log_action(f'创建领款 {obj.title}', '领款管理')
    return jsonify({'code': 0, 'data': obj.to_dict()})

@app.route('/api/payment-pool/<int:oid>', methods=['PUT'])
@login_required
def pp_update(oid):
    data = request.get_json()
    obj = crud_update(PaymentPool, oid, data)
    if not obj:
        return jsonify({'code': 1, 'message': '记录不存在'})
    return jsonify({'code': 0, 'data': obj.to_dict()})

@app.route('/api/payment-pool/<int:oid>', methods=['DELETE'])
@login_required
def pp_delete(oid):
    if crud_delete(PaymentPool, oid):
        return jsonify({'code': 0})
    return jsonify({'code': 1, 'message': '记录不存在'})

@app.route('/api/payment-pool/<int:oid>/claim', methods=['POST'])
@login_required
def pp_claim(oid):
    obj = PaymentPool.query.get(oid)
    if not obj:
        return jsonify({'code': 1, 'message': '记录不存在'})
    if obj.status != '可领取':
        return jsonify({'code': 1, 'message': '该款项不可领取'})
    u = current_user()
    obj.status = '已领取'
    obj.claimed_by = u.name if u else ''
    obj.claim_date = date.today()
    db.session.commit()
    mp = MyPayment(title=obj.title, amount=obj.amount, source=obj.source,
                   claim_date=date.today(), status='已领取',
                   claimed_by=u.name if u else '', remark=obj.remark)
    db.session.add(mp)
    db.session.commit()
    log_action(f'领取款项 {obj.title}', '领款管理')
    return jsonify({'code': 0, 'message': '领取成功'})


# ==================== My Payments ====================

@app.route('/api/my-payments', methods=['GET'])
@login_required
def mp_list():
    return crud_list(MyPayment)

@app.route('/api/my-payments/<int:oid>', methods=['DELETE'])
@login_required
def mp_delete(oid):
    if crud_delete(MyPayment, oid):
        return jsonify({'code': 0})
    return jsonify({'code': 1, 'message': '记录不存在'})


# ==================== Knowledge ====================

@app.route('/api/knowledge', methods=['GET'])
@login_required
def kn_list():
    return crud_list(Knowledge)

@app.route('/api/knowledge', methods=['POST'])
@login_required
def kn_create():
    data = request.get_json()
    u = current_user()
    data['author'] = u.name if u else ''
    obj = crud_create(Knowledge, data)
    return jsonify({'code': 0, 'data': obj.to_dict()})

@app.route('/api/knowledge/<int:oid>', methods=['PUT'])
@login_required
def kn_update(oid):
    data = request.get_json()
    obj = crud_update(Knowledge, oid, data)
    if not obj:
        return jsonify({'code': 1, 'message': '记录不存在'})
    return jsonify({'code': 0, 'data': obj.to_dict()})

@app.route('/api/knowledge/<int:oid>', methods=['DELETE'])
@login_required
def kn_delete(oid):
    if crud_delete(Knowledge, oid):
        return jsonify({'code': 0})
    return jsonify({'code': 1, 'message': '记录不存在'})


# ==================== Daily Tasks ====================

@app.route('/api/tasks', methods=['GET'])
@login_required
def task_list():
    return crud_list(DailyTask)

@app.route('/api/tasks', methods=['POST'])
@login_required
def task_create():
    data = request.get_json()
    obj = crud_create(DailyTask, data)
    return jsonify({'code': 0, 'data': obj.to_dict()})

@app.route('/api/tasks/<int:oid>', methods=['PUT'])
@login_required
def task_update(oid):
    data = request.get_json()
    obj = crud_update(DailyTask, oid, data)
    if not obj:
        return jsonify({'code': 1, 'message': '记录不存在'})
    return jsonify({'code': 0, 'data': obj.to_dict()})

@app.route('/api/tasks/<int:oid>', methods=['DELETE'])
@login_required
def task_delete(oid):
    if crud_delete(DailyTask, oid):
        return jsonify({'code': 0})
    return jsonify({'code': 1, 'message': '记录不存在'})


# ==================== Blacklist ====================

@app.route('/api/blacklist', methods=['GET'])
@login_required
def bl_list():
    return crud_list(Blacklist)

@app.route('/api/blacklist', methods=['POST'])
@login_required
def bl_create():
    data = request.get_json()
    obj = crud_create(Blacklist, data)
    log_action(f'添加黑名单 {obj.name}', '恶劣公示')
    return jsonify({'code': 0, 'data': obj.to_dict()})

@app.route('/api/blacklist/<int:oid>', methods=['PUT'])
@login_required
def bl_update(oid):
    data = request.get_json()
    obj = crud_update(Blacklist, oid, data)
    if not obj:
        return jsonify({'code': 1, 'message': '记录不存在'})
    return jsonify({'code': 0, 'data': obj.to_dict()})

@app.route('/api/blacklist/<int:oid>', methods=['DELETE'])
@login_required
def bl_delete(oid):
    if crud_delete(Blacklist, oid):
        return jsonify({'code': 0})
    return jsonify({'code': 1, 'message': '记录不存在'})


# ==================== XHS Bloggers ====================

XHS_CATEGORIES = ['穿搭', 'vlog', '美妆', '穿搭男', '母婴', '家居', '情侣']

@app.route('/api/xhs-bloggers', methods=['GET'])
@login_required
def xhs_list():
    cat = request.args.get('category', '')
    q = XhsBlogger.query
    if cat:
        q = q.filter(XhsBlogger.category == cat)
    kw = request.args.get('keyword', '')
    if kw:
        q = q.filter(XhsBlogger.name.contains(kw))
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 50, type=int)
    pag = q.order_by(XhsBlogger.id.desc()).paginate(page=page, per_page=per_page, error_out=False)
    return jsonify({'code': 0, 'data': {
        'list': [r.to_dict() for r in pag.items],
        'total': pag.total, 'page': page, 'per_page': per_page
    }})

@app.route('/api/xhs-bloggers', methods=['POST'])
@login_required
def xhs_create():
    data = request.get_json()
    obj = crud_create(XhsBlogger, data)
    return jsonify({'code': 0, 'data': obj.to_dict()})

@app.route('/api/xhs-bloggers/<int:oid>', methods=['PUT'])
@login_required
def xhs_update(oid):
    data = request.get_json()
    obj = crud_update(XhsBlogger, oid, data)
    if not obj:
        return jsonify({'code': 1, 'message': '博主不存在'})
    return jsonify({'code': 0, 'data': obj.to_dict()})

@app.route('/api/xhs-bloggers/<int:oid>', methods=['DELETE'])
@login_required
def xhs_delete(oid):
    if crud_delete(XhsBlogger, oid):
        return jsonify({'code': 0})
    return jsonify({'code': 1, 'message': '博主不存在'})


# ==================== Douyin Bloggers ====================

DY_CATEGORIES = ['穿搭', '直播', '其他', '明星资源', '媒介评分']

@app.route('/api/douyin-bloggers', methods=['GET'])
@login_required
def dy_list():
    cat = request.args.get('category', '')
    q = DouyinBlogger.query
    if cat:
        q = q.filter(DouyinBlogger.category == cat)
    kw = request.args.get('keyword', '')
    if kw:
        q = q.filter(DouyinBlogger.name.contains(kw))
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 50, type=int)
    pag = q.order_by(DouyinBlogger.id.desc()).paginate(page=page, per_page=per_page, error_out=False)
    return jsonify({'code': 0, 'data': {
        'list': [r.to_dict() for r in pag.items],
        'total': pag.total, 'page': page, 'per_page': per_page
    }})

@app.route('/api/douyin-bloggers', methods=['POST'])
@login_required
def dy_create():
    data = request.get_json()
    obj = crud_create(DouyinBlogger, data)
    return jsonify({'code': 0, 'data': obj.to_dict()})

@app.route('/api/douyin-bloggers/<int:oid>', methods=['PUT'])
@login_required
def dy_update(oid):
    data = request.get_json()
    obj = crud_update(DouyinBlogger, oid, data)
    if not obj:
        return jsonify({'code': 1, 'message': '博主不存在'})
    return jsonify({'code': 0, 'data': obj.to_dict()})

@app.route('/api/douyin-bloggers/<int:oid>', methods=['DELETE'])
@login_required
def dy_delete(oid):
    if crud_delete(DouyinBlogger, oid):
        return jsonify({'code': 0})
    return jsonify({'code': 1, 'message': '博主不存在'})


# ==================== Messages ====================

@app.route('/api/messages', methods=['GET'])
@login_required
def msg_list():
    return crud_list(Message)

@app.route('/api/messages/<int:oid>/read', methods=['POST'])
@login_required
def msg_read(oid):
    obj = Message.query.get(oid)
    if obj:
        obj.is_read = True
        db.session.commit()
    return jsonify({'code': 0})


# ==================== Users ====================

@app.route('/api/users', methods=['GET'])
@admin_required
def user_list():
    return crud_list(User)

@app.route('/api/users', methods=['POST'])
@admin_required
def user_create():
    data = request.get_json()
    if User.query.filter_by(username=data.get('username', '')).first():
        return jsonify({'code': 1, 'message': '用户名已存在'})
    obj = User()
    obj.username = data.get('username', '')
    obj.name = data.get('name', '')
    obj.role = data.get('role', 'staff')
    obj.phone = data.get('phone', '')
    obj.email = data.get('email', '')
    obj.set_password(data.get('password', '123456'))
    db.session.add(obj)
    db.session.commit()
    return jsonify({'code': 0, 'data': obj.to_dict()})

@app.route('/api/users/<int:oid>', methods=['PUT'])
@admin_required
def user_update(oid):
    data = request.get_json()
    obj = User.query.get(oid)
    if not obj:
        return jsonify({'code': 1, 'message': '用户不存在'})
    for k in ['name', 'role', 'phone', 'email', 'status']:
        if k in data:
            setattr(obj, k, data[k])
    if data.get('password'):
        obj.set_password(data['password'])
    db.session.commit()
    return jsonify({'code': 0, 'data': obj.to_dict()})

@app.route('/api/users/<int:oid>', methods=['DELETE'])
@admin_required
def user_delete(oid):
    if oid == 1:
        return jsonify({'code': 1, 'message': '不能删除超级管理员'})
    if crud_delete(User, oid):
        return jsonify({'code': 0})
    return jsonify({'code': 1, 'message': '用户不存在'})


# ==================== Logs ====================

@app.route('/api/logs', methods=['GET'])
@admin_required
def log_list():
    return crud_list(OperationLog)


# ==================== Dashboard ====================

@app.route('/api/dashboard/stats', methods=['GET'])
@login_required
def dashboard_stats():
    orders = Order.query.all()
    bloggers = Blogger.query.count()
    xhs_count = XhsBlogger.query.count()
    dy_count = DouyinBlogger.query.count()
    pool_available = PaymentPool.query.filter_by(status='可领取').count()
    my_payments = MyPayment.query.count()
    tasks_pending = DailyTask.query.filter(DailyTask.status.in_(['待办', '进行中'])).count()
    blacklist_count = Blacklist.query.count()
    unread_msg = Message.query.filter_by(is_read=False).count()

    status_count = {}
    total_cost = total_quote = total_profit = 0
    for o in orders:
        status_count[o.status] = status_count.get(o.status, 0) + 1
        total_cost += o.cost
        total_quote += o.quote
        total_profit += o.profit

    return jsonify({'code': 0, 'data': {
        'orders_total': len(orders),
        'status_count': status_count,
        'total_cost': total_cost,
        'total_quote': total_quote,
        'total_profit': total_profit,
        'bloggers_total': bloggers,
        'xhs_total': xhs_count,
        'dy_total': dy_count,
        'pool_available': pool_available,
        'my_payments': my_payments,
        'tasks_pending': tasks_pending,
        'blacklist_count': blacklist_count,
        'unread_msg': unread_msg
    }})


# ==================== Page Routes ====================

@app.route('/')
def index():
    return send_from_directory(app.static_folder, 'index.html')


# ==================== Seed Data ====================

def seed_data():
    if User.query.count() > 0:
        return

    users = [
        ('admin', 'admin123', '管理员', 'admin'),
        ('manager', '123456', '运营经理', 'manager'),
        ('staff1', '123456', '小王', 'staff'),
        ('staff2', '123456', '小李', 'staff'),
    ]
    for uname, pw, name, role in users:
        u = User(username=uname, name=name, role=role, phone=f'138{random.randint(10000000,99999999)}')
        u.set_password(pw)
        db.session.add(u)
    db.session.commit()

    # Orders
    order_statuses = ['待接收', '执行中', '执行完成', '审核中', '完结', '已结算']
    platforms = ['小红书', '抖音', '微博', 'B站']
    brands = ['完美日记', '花西子', '薇诺娜', '珀莱雅', '韩束', '自然堂', '百雀羚', '橘朵']
    products = ['粉底液', '口红', '面膜', '精华', '防晒霜', '眼影盘', '卸妆水', '洗面奶']
    bloggers = ['小个子穿搭日记', '美妆小达人', '生活有妙招', '穿搭分享家', '护肤小课堂',
                '日常vlog记录', '好物推荐官', '潮流风向标', '精致生活馆', '元气少女日记']
    customers = ['完美日记品牌方', '花西子MCN', '薇诺娜代理', '珀莱雅直营', '韩束电商']

    for i in range(25):
        cost = random.randint(500, 5000)
        quote = cost + random.randint(200, 2000)
        status = random.choice(order_statuses)
        od = Order(
            order_no=f'ORD20260{random.randint(100,999)}{i:03d}',
            platform=random.choice(platforms),
            blogger_name=random.choice(bloggers),
            brand=random.choice(brands),
            product_type=random.choice(products),
            content_type=random.choice(['图文', '视频', '直播']),
            cost=cost, quote=quote, status=status,
            customer=random.choice(customers),
            created_by=random.choice(['admin', 'manager', 'staff1']),
            remark=random.choice(['合作顺利', '需要加急', '等待素材', '博主档期待确认', '']),
        )
        today = date.today()
        if status != '待接收':
            od.receive_date = today - timedelta(days=random.randint(5, 30))
        if status in ['执行中', '执行完成', '审核中', '完结', '已结算']:
            od.execute_date = today - timedelta(days=random.randint(1, 15))
        if status in ['执行完成', '审核中', '完结', '已结算']:
            od.complete_date = today - timedelta(days=random.randint(1, 10))
        if status == '已结算':
            od.settle_date = today - timedelta(days=random.randint(1, 5))
        od.created_at = datetime.now() - timedelta(days=random.randint(0, 30))
        db.session.add(od)

    # Customer Payments
    for i in range(12):
        amt = random.randint(1000, 10000)
        cp = CustomerPayment(
            payment_no=f'PAY20260{random.randint(100,999)}{i:03d}',
            customer=random.choice(customers),
            order_no=f'ORD20260{random.randint(100,999)}{random.randint(0,24):03d}',
            amount=amt,
            payment_date=date.today() - timedelta(days=random.randint(0, 30)),
            status=random.choice(['待打款', '已打款', '已核销']),
            method=random.choice(['银行转账', '支付宝', '微信']),
        )
        db.session.add(cp)

    # Bloggers
    blogger_data = [
        ('小个子穿搭日记', '小红书', '12.5万', '45.2万', 'https://www.xiaohongshu.com/user/profile/example1'),
        ('美妆小达人', '小红书', '38.7万', '120.5万', 'https://www.xiaohongshu.com/user/profile/example2'),
        ('生活有妙招', '抖音', '56.3万', '230.1万', 'https://www.douyin.com/user/example3'),
        ('穿搭分享家', '小红书', '8.9万', '32.1万', 'https://www.xiaohongshu.com/user/profile/example4'),
        ('护肤小课堂', '小红书', '25.4万', '89.7万', 'https://www.xiaohongshu.com/user/profile/example5'),
        ('日常vlog记录', '抖音', '15.2万', '56.8万', 'https://www.douyin.com/user/example6'),
        ('好物推荐官', '抖音', '42.6万', '180.3万', 'https://www.douyin.com/user/example7'),
        ('潮流风向标', '小红书', '19.8万', '67.4万', 'https://www.xiaohongshu.com/user/profile/example8'),
        ('精致生活馆', '小红书', '7.3万', '25.9万', 'https://www.xiaohongshu.com/user/profile/example9'),
        ('元气少女日记', '抖音', '33.5万', '145.2万', 'https://www.douyin.com/user/example10'),
    ]
    for name, plat, fans, likes, url in blogger_data:
        b = Blogger(name=name, platform=plat, fans_count=fans, like_count=likes,
                    homepage_url=url, cooperation_count=random.randint(1, 20),
                    contact=f'微信: blogger_{random.randint(100,999)}',
                    category=random.choice(['穿搭', '美妆', '生活', 'vlog']),
                    price=random.randint(500, 5000))
        db.session.add(b)

    # Blogger Prices
    for i in range(15):
        bp = BloggerPrice(
            blogger_name=random.choice([b[0] for b in blogger_data]),
            brand=random.choice(brands),
            product_type=random.choice(products),
            platform=random.choice(platforms),
            min_price=random.randint(500, 2000),
            max_price=random.randint(2000, 5000),
            base_price=random.randint(800, 3000),
        )
        db.session.add(bp)

    # Payment Pool
    pool_items = [
        ('完美日记8月合作款', 3500, '完美日记品牌方', '可领取'),
        ('花西子口红推广费', 2800, '花西子MCN', '可领取'),
        ('薇诺娜面膜合作尾款', 1500, '薇诺娜代理', '已领取'),
        ('珀莱雅防晒霜推广', 4200, '珀莱雅直营', '可领取'),
        ('韩束精华合作款', 3200, '韩束电商', '已过期'),
        ('百雀羚国庆活动款', 2600, '百雀羚品牌方', '可领取'),
        ('橘朵眼影盘推广', 1800, '橘朵电商', '已领取'),
    ]
    for title, amt, source, status in pool_items:
        pp = PaymentPool(
            title=title, amount=amt, source=source, status=status,
            claim_deadline=date.today() + timedelta(days=random.randint(-5, 15)),
            claimed_by='小王' if status == '已领取' else '',
            claim_date=date.today() - timedelta(days=random.randint(1, 10)) if status == '已领取' else None,
        )
        db.session.add(pp)

    # My Payments
    for i in range(8):
        mp = MyPayment(
            title=random.choice(['完美日记合作款', '花西子推广费', '薇诺娜尾款', '珀莱雅推广', '韩束合作款']),
            amount=random.randint(1000, 5000),
            source=random.choice(customers),
            claim_date=date.today() - timedelta(days=random.randint(1, 20)),
            status=random.choice(['已领取', '已核销']),
            claimed_by=random.choice(['小王', '小李']),
        )
        db.session.add(mp)

    # Knowledge
    kn_items = [
        ('小红书品牌合作规范', '平台规则', '小红书品牌合作人需要通过官方平台报备，未报备的推广内容可能被限流。合作前请确认博主已开通品牌合作功能。', '小红书,品牌合作,报备'),
        ('抖音星图平台操作指南', '平台规则', '通过星图平台下单的流程：1.创建订单 2.选择博主 3.确认报价 4.上传需求 5.博主接单 6.内容审核 7.发布', '抖音,星图,操作'),
        ('博主合作话术模板', '话术模板', '初次联系话术：您好，我是XX品牌的商务合作，看了您的内容觉得非常符合我们品牌调性，想咨询下合作档期和报价。', '话术,博主,合作'),
        ('美妆类目投放数据分析', '案例分析', '2024年Q3美妆类目投放数据显示，小红书图文笔记的ROI平均为1:3.5，视频笔记为1:4.2。抖音短视频为1:2.8。', '美妆,数据,ROI'),
        ('穿搭博主选号标准', '合作流程', '1.粉丝画像匹配度 2.近期笔记数据 3.互动率（赞藏评/粉丝数）4.内容质量 5.合作品牌重合度', '穿搭,选号,标准'),
    ]
    for title, cat, content, tags in kn_items:
        kn = Knowledge(title=title, category=cat, content=content, tags=tags,
                       author=random.choice(['admin', 'manager']), views=random.randint(10, 200))
        db.session.add(kn)

    # Daily Tasks
    tasks = [
        ('跟进完美日记8月合作进度', '确认博主档期，提交报价单', '高', '进行中'),
        ('整理小红书穿搭博主清单', '筛选粉丝5万+的穿搭博主', '中', '待办'),
        ('花西子合作博主素材审核', '审核3位博主的初稿内容', '高', '待办'),
        ('月度投放数据汇总', '统计本月所有平台投放数据', '中', '待办'),
        ('更新博主库联系方式', '补充新博主的微信和报价', '低', '已完成'),
        ('薇诺娜合作复盘报告', '整理薇诺娜Q3合作数据和效果', '高', '进行中'),
        ('抖音直播博主筛选', '为国庆活动筛选直播带货博主', '中', '待办'),
    ]
    for title, desc, pri, status in tasks:
        t = DailyTask(title=title, description=desc, priority=pri, status=status,
                      due_date=date.today() + timedelta(days=random.randint(-2, 10)),
                      assignee=random.choice(['小王', '小李', '管理员']))
        db.session.add(t)

    # Blacklist
    bl_items = [
        ('XX化妆品品牌', '品牌', '', '恶意拖欠尾款，合作后拒绝支付尾款3500元', '严重'),
        ('虚假粉丝博主A', '博主', '小红书', '刷粉刷赞严重，真实互动率不足0.5%', '严重'),
        ('YY护肤品', '品牌', '', '频繁要求改价，签约后多次要求降价', '中'),
        ('水军博主B', '博主', '抖音', '评论区大量水军，真实粉丝不足20%', '中'),
        ('ZZ服饰品牌', '品牌', '', '合作态度恶劣，对接人频繁更换', '轻'),
    ]
    for name, typ, plat, reason, sev in bl_items:
        bl = Blacklist(name=name, type=typ, platform=plat, reason=reason,
                       severity=sev, date=date.today() - timedelta(days=random.randint(1, 60)),
                       reporter=random.choice(['小王', '小李', '管理员']))
        db.session.add(bl)

    # XHS Bloggers
    xhs_styles = {
        '穿搭': ['日系简约', '韩系温柔', '法式优雅', '美式休闲', '复古风', '极简风'],
        'vlog': ['生活日常', '旅行记录', '美食探店', '学习打卡'],
        '美妆': ['日常妆容', '创意彩妆', '护肤分享', '美妆教程'],
        '穿搭男': ['商务休闲', '街头潮流', '日系 City Boy', '极简风'],
        '母婴': ['育儿分享', '亲子穿搭', '辅食制作', '早教游戏'],
        '家居': ['北欧风', '日式无印', '现代简约', '租房改造'],
        '情侣': ['情侣穿搭', '情侣日常', '旅行vlog', '纪念日'],
    }
    xhs_names = {
        '穿搭': ['小个子穿搭日记', '温柔系穿搭', '法式优雅猫', '韩系小姐姐', '复古少女心', '极简穿搭控', '每日穿搭灵感', '微胖穿搭指南'],
        'vlog': ['生活慢记录', '旅行小马达', '美食探索者', '考研日记本'],
        '美妆': ['美妆小达人', '护肤小课堂', '彩妆实验室', '平价美妆控', '油皮护肤指南'],
        '穿搭男': ['City Boy日记', '男士穿搭志', '商务型男风', '街头少年感'],
        '母婴': ['虎妈猫爸', '二胎妈妈日记', '亲子穿搭控', '宝宝辅食记'],
        '家居': ['租房改造家', '北欧生活馆', '小户型收纳', '日式家居控'],
        '情侣': ['情侣穿搭日记', '我们俩的日常', '双人旅行记', '纪念日特辑'],
    }
    regions = ['北京', '上海', '广州', '深圳', '杭州', '成都', '武汉', '南京', '重庆', '西安']
    for cat in XHS_CATEGORIES:
        names = xhs_names.get(cat, [])
        styles = xhs_styles.get(cat, ['通用'])
        for nm in names:
            xb = XhsBlogger(
                name=nm, category=cat,
                age=f'{random.randint(18, 35)}岁',
                region=random.choice(regions),
                style=random.choice(styles),
                fans_count=f'{random.randint(1, 50)}.{random.randint(0, 9)}万',
                like_count=f'{random.randint(10, 200)}.{random.randint(0, 9)}万',
                price=random.randint(500, 5000),
                homepage_url=f'https://www.xiaohongshu.com/user/profile/{cat}_{random.randint(100,999)}',
                contact=f'微信: xhs_{random.randint(1000,9999)}',
                cooperation_count=random.randint(0, 30),
            )
            db.session.add(xb)

    # Douyin Bloggers
    dy_styles = {
        '穿搭': ['时尚穿搭', '街拍风格', '日常穿搭', '潮流搭配'],
        '直播': ['直播带货', '直播互动', '品牌专场', '日常直播'],
        '其他': ['知识分享', '美食制作', '旅行记录', '搞笑日常'],
        '明星资源': ['明星合作', '明星代言', '明星直播', '综艺植入'],
        '媒介评分': ['头部达人', '腰部达人', '素人推广', 'KOC种草'],
    }
    dy_names = {
        '穿搭': ['时尚穿搭日记', '每日OOTD', '穿搭灵感库', '潮流风向标', '气质穿搭', '简约穿搭控'],
        '直播': ['好物推荐直播间', '品牌专场直播', '美妆带货达人', '服饰直播号'],
        '其他': ['知识小课堂', '美食探店记', '旅行日记本', '欢乐日常'],
        '明星资源': ['明星A合作', '明星B代言', '明星C直播', '综艺IP合作'],
        '媒介评分': ['头部美妆达人', '腰部穿搭博主', '素人种草号', 'KOC体验官'],
    }
    for cat in DY_CATEGORIES:
        names = dy_names.get(cat, [])
        styles = dy_styles.get(cat, ['通用'])
        for nm in names:
            db_ = DouyinBlogger(
                name=nm, category=cat,
                age=f'{random.randint(18, 40)}岁',
                region=random.choice(regions),
                style=random.choice(styles),
                fans_count=f'{random.randint(5, 200)}.{random.randint(0, 9)}万',
                like_count=f'{random.randint(20, 500)}.{random.randint(0, 9)}万',
                price=random.randint(1000, 20000),
                homepage_url=f'https://www.douyin.com/user/{cat}_{random.randint(100,999)}',
                contact=f'微信: dy_{random.randint(1000,9999)}',
                cooperation_count=random.randint(0, 50),
            )
            db.session.add(db_)

    # Messages
    msgs = [
        ('新订单提醒', '您有3个新订单待接收，请及时处理', '订单'),
        ('领款提醒', '公共领款池有2笔新款项可领取', '领款'),
        ('任务到期', '您有1个高优先级任务即将到期', '任务'),
        ('系统通知', '系统将于今晚22:00进行维护升级', '系统'),
        ('合作完成', '订单ORD2026012003已完结，请确认结算', '订单'),
    ]
    for title, content, mtype in msgs:
        m = Message(title=title, content=content, msg_type=mtype, sender='系统')
        db.session.add(m)

    db.session.commit()
    print(f'Seed data created: {User.query.count()} users, {Order.query.count()} orders, '
          f'{Blogger.query.count()} bloggers, {XhsBlogger.query.count()} XHS bloggers, '
          f'{DouyinBlogger.query.count()} DY bloggers')


# ==================== Init ====================

with app.app_context():
    db.create_all()
    seed_data()

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
