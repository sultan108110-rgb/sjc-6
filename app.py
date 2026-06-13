import os
from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'sjc_oman_secure_secret_key_93971944'  # مفتاح أمان الجلسات

# إعداد قاعدة البيانات المدمجة SQLite
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(BASE_DIR, 'sjc_judiciary.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# ════════════════════════════════════════
# نماذج الجداول في قاعدة البيانات (Database Models)
# ════════════════════════════════════════

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    password = db.Column(db.String(100), nullable=False)
    fullname = db.Column(db.String(150), nullable=False)
    role = db.Column(db.String(20), nullable=False) # admin or emp
    avatar = db.Column(db.String(5), nullable=False)

class Task(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    emp_id = db.Column(db.Integer, nullable=False)
    title = db.Column(db.String(200), nullable=False)
    inputs = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), default='wait') # wait, doing, done
    priority = db.Column(db.String(20), default='medium') # high, medium, low
    date = db.Column(db.String(20), nullable=False)
    notes = db.Column(db.Text, nullable=True)

class ChatMessage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, nullable=False)
    fullname = db.Column(db.String(150), nullable=False)
    role = db.Column(db.String(20), nullable=False)
    msg = db.Column(db.Text, nullable=False)
    time = db.Column(db.String(10), nullable=False)

# ════════════════════════════════════════
# المسارات البرمجية (Routes)
# ════════════════════════════════════════

@app.route('/')
def index():
    # عرض الصفحة الرئيسية
    return render_template('index.html')

@app.route('/api/login', methods=['POST'])
def api_login():
    data = request.json
    username = data.get('username')
    password = data.get('password')
    
    user = User.query.filter_by(username=username, password=password).first()
    if user:
        return jsonify({
            'success': True,
            'user': {
                'id': user.id,
                'username': user.username,
                'fullname': user.fullname,
                'role': user.role,
                'avatar': user.avatar
            }
        })
    return jsonify({'success': False, 'message': 'بيانات الدخول غير صحيحة'})

@app.route('/api/tasks', methods=['GET', 'POST'])
def handle_tasks():
    if request.method == 'POST':
        data = request.json
        new_task = Task(
            emp_id=int(data['empId']),
            title=data['title'],
            inputs=data.get('inputs', ''),
            status=data.get('status', 'wait'),
            priority=data.get('priority', 'medium'),
            date=data.get('date', datetime.now().strftime('%Y-%m-%d')),
            notes=data.get('notes', '')
        )
        db.session.add(new_task)
        db.session.commit()
        return jsonify({'success': True})
    
    # في حالة GET، أرجع كافة المهام من قاعدة البيانات للعامة
    tasks = Task.query.all()
    tasks_list = []
    for t in tasks:
        tasks_list.append({
            'id': t.id, 'empId': t.emp_id, 'title': t.title,
            'inputs': t.inputs, 'status': t.status,
            'priority': t.priority, 'date': t.date, 'notes': t.notes
        })
    return jsonify(tasks_list)

@app.route('/api/tasks/update_status', methods=['POST'])
def update_task_status():
    data = request.json
    task = Task.query.get(data['id'])
    if task:
        task.status = data['status']
        db.session.commit()
        return jsonify({'success': True})
    return jsonify({'success': False, 'message': 'المهمة غير موجودة'})

@app.route('/api/tasks/delete/<int:task_id>', methods=['DELETE'])
def delete_task(task_id):
    task = Task.query.get(task_id)
    if task:
        db.session.delete(task)
        db.session.commit()
        return jsonify({'success': True})
    return jsonify({'success': False})

@app.route('/api/chat', methods=['GET', 'POST'])
def handle_chat():
    if request.method == 'POST':
        data = request.json
        new_msg = ChatMessage(
            user_id=data['userId'],
            fullname=data['fullname'],
            role=data['role'],
            msg=data['msg'],
            time=datetime.now().strftime('%H:%M')
        )
        db.session.add(new_msg)
        db.session.commit()
        return jsonify({'success': True})
    
    messages = ChatMessage.query.all()
    msg_list = []
    for m in messages:
        msg_list.append({
            'id': m.id, 'userId': m.user_id, 'fullname': m.fullname,
            'role': m.role, 'msg': m.msg, 'time': m.time
        })
    return jsonify(msg_list)

@app.route('/api/users', methods=['GET'])
def get_users():
    users = User.query.all()
    return jsonify([{'id': u.id, 'username': u.username, 'fullname': u.fullname, 'role': u.role, 'avatar': u.avatar} for u in users])

# ════════════════════════════════════════
# تهيئة قاعدة البيانات وضخ حسابات تجريبية أول مرة
# ════════════════════════════════════════
def seed_initial_data():
    with app.app_context():
        db.create_all()
        # إضافة حسابات المستخدمين الافتراضية إذا كان الجدول فارغاً
        if User.query.count() == 0:
            admin_user = User(username='admin', password='admin123', fullname='فضيلة الشيخ / رئيس المجلس الأعلى', role='admin', avatar='ر')
            emp1 = User(username='mohammed', password='123', fullname='الفاضل / محمد بن راشد البوسعيدي', role='emp', avatar='م')
            emp2 = User(username='fatma', password='123', fullname='الفاضلة / فاطمة بنت علي السعيدية', role='emp', avatar='ف')
            
            db.session.add_all([admin_user, emp1, emp2])
            
            # إضافة مهام تجريبية أولية لقاعدة البيانات
            t1 = Task(emp_id=2, title='مراجعة ملف القضية رقم 2026/145', inputs='يرجى مراجعة جميع المستندات المقدمة والتحقق من استيفاء الشروط الشكلية.', status='doing', priority='high', date='2026-06-10', notes='إنجاز خلال 48 ساعة.')
            t2 = Task(emp_id=3, title='إعداد تقرير الأداء الشهري - يونيو', inputs='تجميع بيانات الجلسات والأحكام وإعداد التقرير المالي للشهر.', status='wait', priority='medium', date='2026-06-11')
            
            db.session.add_all([t1, t2])
            db.session.commit()
            print("✓ تم إنشاء قاعدة البيانات وضخ الحسابات التجريبية بنجاح.")

if __name__ == '__main__':
    seed_initial_data()
    # تشغيل السيرفر محلياً على البورت 5000
    app.run(debug=True, host='0.0.0.0', port=5000)