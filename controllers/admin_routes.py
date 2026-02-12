# controllers/admin_routes.py
from flask import Blueprint, render_template, request
from models.models import db, Student, Course, Doctor, User, Appointment
from flask_login import login_required, current_user
from functools import wraps
from sqlalchemy import or_

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

def role_required(role):
    def wrapper(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if not current_user.is_authenticated:
                return render_template('login.html', error='Please login as an admin'), 200
            if current_user.role != role:
                return render_template('index.html', error='Unauthorized'), 200
            return f(*args, **kwargs)
        return decorated
    return wrapper

# Admin dashboard
@admin_bp.route('/dashboard', methods=['GET'])
@login_required
@role_required('admin')
def dashboard():
    total_doctors = Doctor.query.count()
    total_patients = User.query.filter_by(role='patient').count()
    total_appointments = Appointment.query.count()
    upcoming = Appointment.query.filter(Appointment.status=='Booked').order_by(Appointment.date, Appointment.time).limit(10).all()
    return render_template('admin_dashboard.html', total_doctors=total_doctors, total_patients=total_patients, total_appointments=total_appointments, upcoming=upcoming), 200

# --- Students list/create/update/delete (keep previous) ---
@admin_bp.route('/students', methods=['GET'])
@login_required
@role_required('admin')
def students_list():
    students = Student.query.all()
    return render_template('students_list.html', students=students), 200

# ... include your existing student create/update/delete functions here (paste from previous working admin_routes.py) ...
# For brevity, I'm including concise versions below:

@admin_bp.route('/students/create', methods=['GET', 'POST'])
@login_required
@role_required('admin')
def create_student():
    all_courses = Course.query.all()
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip()
        age = request.form.get('age') or None
        selected_course_ids = request.form.getlist('courses')
        try:
            student = Student(name=name, email=email, age=int(age) if age else None)
            if selected_course_ids:
                ids = [int(cid) for cid in selected_course_ids if cid.isdigit()]
                if ids:
                    courses = Course.query.filter(Course.id.in_(ids)).all()
                    for c in courses:
                        student.courses.append(c)
            db.session.add(student)
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            return render_template('student_form.html', error=str(e), student=None, courses=all_courses), 200
        return render_template('students_list.html', students=Student.query.all(), message='Created'), 200
    return render_template('student_form.html', courses=all_courses), 200

@admin_bp.route('/students/update/<int:student_id>', methods=['GET', 'POST'])
@login_required
@role_required('admin')
def update_student(student_id):
    student = Student.query.get_or_404(student_id)
    all_courses = Course.query.all()
    if request.method == 'POST':
        student.name = request.form.get('name', student.name)
        student.email = request.form.get('email', student.email)
        age = request.form.get('age')
        student.age = int(age) if age else None
        selected_course_ids = request.form.getlist('courses')
        try:
            ids = [int(cid) for cid in selected_course_ids if cid.isdigit()]
            student.courses = Course.query.filter(Course.id.in_(ids)).all() if ids else []
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            return render_template('student_form.html', student=student, error=str(e), courses=all_courses), 200
        return render_template('students_list.html', students=Student.query.all(), message='Updated'), 200
    return render_template('student_form.html', student=student, courses=all_courses), 200

@admin_bp.route('/students/delete/<int:student_id>', methods=['POST'])
@login_required
@role_required('admin')
def delete_student(student_id):
    student = Student.query.get_or_404(student_id)
    try:
        db.session.delete(student)
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        return render_template('students_list.html', students=Student.query.all(), error=str(e)), 200
    return render_template('students_list.html', students=Student.query.all(), message='Deleted'), 200

# --- Courses: CRUD (keep previous) ---
@admin_bp.route('/courses', methods=['GET'])
@login_required
@role_required('admin')
def courses_list():
    courses = Course.query.all()
    return render_template('courses_list.html', courses=courses), 200

@admin_bp.route('/courses/create', methods=['GET', 'POST'])
@login_required
@role_required('admin')
def create_course():
    if request.method == 'POST':
        title = request.form.get('title', '').strip()
        code = request.form.get('code', '').strip()
        credit = request.form.get('credit') or 3
        course = Course(title=title, code=code, credit=int(credit))
        try:
            db.session.add(course)
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            return render_template('course_form.html', error=str(e)), 200
        return render_template('courses_list.html', courses=Course.query.all(), message='Created'), 200
    return render_template('course_form.html'), 200

@admin_bp.route('/courses/update/<int:course_id>', methods=['GET', 'POST'])
@login_required
@role_required('admin')
def update_course(course_id):
    course = Course.query.get_or_404(course_id)
    if request.method == 'POST':
        course.title = request.form.get('title', course.title)
        course.code = request.form.get('code', course.code)
        credit = request.form.get('credit')
        course.credit = int(credit) if credit else course.credit
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            return render_template('course_form.html', course=course, error=str(e)), 200
        return render_template('courses_list.html', courses=Course.query.all(), message='Updated'), 200
    return render_template('course_form.html', course=course), 200

@admin_bp.route('/courses/delete/<int:course_id>', methods=['POST'])
@login_required
@role_required('admin')
def delete_course(course_id):
    course = Course.query.get_or_404(course_id)
    try:
        db.session.delete(course)
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        return render_template('courses_list.html', courses=Course.query.all(), error=str(e)), 200
    return render_template('courses_list.html', courses=Course.query.all(), message='Deleted'), 200

# --- Doctors CRUD (admin only) ---
@admin_bp.route('/doctors', methods=['GET'])
@login_required
@role_required('admin')
def doctors_list():
    doctors = Doctor.query.all()
    return render_template('doctor_list.html', doctors=doctors), 200

@admin_bp.route('/doctors/create', methods=['GET', 'POST'])
@login_required
@role_required('admin')
def create_doctor():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        specialization = request.form.get('specialization', '').strip()
        availability = request.form.get('availability', '').strip()
        bio = request.form.get('bio', '').strip()
        create_user = request.form.get('create_user') == 'on'
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        try:
            user_id = None
            if create_user:
                if not username or not password:
                    raise Exception('Username and password required to create doctor account')
                if User.query.filter_by(username=username).first():
                    raise Exception('Username already exists')
                u = User(username=username, role='doctor')
                u.set_password(password)
                db.session.add(u)
                db.session.commit()
                user_id = u.id
            doc = Doctor(name=name, specialization=specialization, availability=availability, bio=bio, user_id=user_id)
            db.session.add(doc)
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            return render_template('doctor_form.html', error=str(e)), 200
        return render_template('doctor_list.html', doctors=Doctor.query.all(), message='Created'), 200
    return render_template('doctor_form.html'), 200

@admin_bp.route('/doctors/update/<int:doctor_id>', methods=['GET', 'POST'])
@login_required
@role_required('admin')
def update_doctor(doctor_id):
    doc = Doctor.query.get_or_404(doctor_id)
    if request.method == 'POST':
        doc.name = request.form.get('name', doc.name)
        doc.specialization = request.form.get('specialization', doc.specialization)
        doc.availability = request.form.get('availability', doc.availability)
        doc.bio = request.form.get('bio', doc.bio)
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            return render_template('doctor_form.html', doctor=doc, error=str(e)), 200
        return render_template('doctor_list.html', doctors=Doctor.query.all(), message='Updated'), 200
    return render_template('doctor_form.html', doctor=doc), 200

@admin_bp.route('/doctors/delete/<int:doctor_id>', methods=['POST'])
@login_required
@role_required('admin')
def delete_doctor(doctor_id):
    doc = Doctor.query.get_or_404(doctor_id)
    try:
        # optionally delete linked user as well? not automatic
        db.session.delete(doc)
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        return render_template('doctor_list.html', doctors=Doctor.query.all(), error=str(e)), 200
    return render_template('doctor_list.html', doctors=Doctor.query.all(), message='Deleted'), 200

# --- Admin search (doctors/patients) ---
@admin_bp.route('/search', methods=['GET'])
@login_required
@role_required('admin')
def admin_search():
    q = request.args.get('q', '').strip()
    doctors = []
    patients = []
    if q:
        doctors = Doctor.query.filter(or_(Doctor.name.ilike(f"%{q}%"), Doctor.specialization.ilike(f"%{q}%"))).all()
        patients = User.query.filter(User.role=='patient').filter(User.username.ilike(f"%{q}%")).all()
    return render_template('admin_search.html', query=q, doctors=doctors, patients=patients), 200
