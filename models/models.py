# models/models.py
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import UserMixin

db = SQLAlchemy()

# Association table (kept for compatibility)
class Enrollment(db.Model):
    __tablename__ = 'enrollments'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey('courses.id'), nullable=False)
    enrolled_on = db.Column(db.DateTime, default=datetime.utcnow)

class Student(db.Model):
    __tablename__ = 'students'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    age = db.Column(db.Integer)
    courses = db.relationship('Course', secondary='enrollments', backref='students')

class Course(db.Model):
    __tablename__ = 'courses'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(120), nullable=False)
    code = db.Column(db.String(40), unique=True, nullable=False)
    credit = db.Column(db.Integer, default=3)

# Doctor model now links to a User (doctor account) via user_id
class Doctor(db.Model):
    __tablename__ = 'doctors'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    specialization = db.Column(db.String(150), nullable=False)
    availability = db.Column(db.String(500), nullable=True)
    bio = db.Column(db.String(500), nullable=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)

    appointments = db.relationship('Appointment', backref='doctor', lazy=True)
    user = db.relationship('User', backref='doctor_profile', uselist=False)

class Appointment(db.Model):
    __tablename__ = 'appointments'
    id = db.Column(db.Integer, primary_key=True)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctors.id'), nullable=False)
    patient_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    date = db.Column(db.Date, nullable=False)
    time = db.Column(db.String(20), nullable=False)
    status = db.Column(db.String(30), default='Booked')  # Booked, Completed, Cancelled
    created_on = db.Column(db.DateTime, default=datetime.utcnow)
    diagnosis = db.Column(db.String(1000), nullable=True)
    prescription = db.Column(db.String(1000), nullable=True)
    notes = db.Column(db.String(2000), nullable=True)

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(30), nullable=False)  # admin/doctor/patient

    # helper: show-friendly name (for patients/doctor users we use username)
    def display_name(self):
        return self.username

    def set_password(self, pw):
        self.password_hash = generate_password_hash(pw)

    def check_password(self, pw):
        return check_password_hash(self.password_hash, pw)

def init_db():
    db.create_all()

def seed_data():
    # Create sample students/courses (compat)
    if Student.query.first() is None and Course.query.first() is None:
        s1 = Student(name='Ravi Kumar', email='ravi@example.com', age=20)
        s2 = Student(name='Asha Singh', email='asha@example.com', age=21)
        c1 = Course(title='Intro to Web', code='WEB101', credit=3)
        c2 = Course(title='Databases', code='DBS101', credit=3)
        db.session.add_all([s1, s2, c1, c2])
        db.session.commit()
        s1.courses.append(c1)
        s1.courses.append(c2)
        db.session.commit()

    # Create default admin
    if User.query.filter_by(username='admin').first() is None:
        admin = User(username='admin', role='admin')
        admin.set_password('admin123')
        db.session.add(admin)
        db.session.commit()

    # Create default doctor users and doctor profiles (if not present)
    # doctor user 1
    if User.query.filter_by(username='dr_arjun').first() is None:
        druser = User(username='dr_arjun', role='doctor')
        druser.set_password('doctor123')
        db.session.add(druser)
        db.session.commit()
        # create doctor profile and link it
        if Doctor.query.filter_by(name='Dr. Arjun Verma').first() is None:
            d1 = Doctor(name='Dr. Arjun Verma', specialization='General Physician', availability='Mon-Fri 10:00-14:00', bio='Experienced GP', user_id=druser.id)
            db.session.add(d1)
            db.session.commit()

    # doctor user 2
    if User.query.filter_by(username='dr_meera').first() is None:
        druser2 = User(username='dr_meera', role='doctor')
        druser2.set_password('doctor123')
        db.session.add(druser2)
        db.session.commit()
        if Doctor.query.filter_by(name='Dr. Meera Sharma').first() is None:
            d2 = Doctor(name='Dr. Meera Sharma', specialization='Cardiologist', availability='Tue/Thu 12:00-16:00', bio='Cardiology specialist', user_id=druser2.id)
            db.session.add(d2)
            db.session.commit()

    # Create a sample patient user to test bookings
    if User.query.filter_by(username='patient1').first() is None:
        p = User(username='patient1', role='patient')
        p.set_password('patient123')
        db.session.add(p)
        db.session.commit()

    # Optional: create one sample appointment for testing if none exists
    if Appointment.query.first() is None:
        doc = Doctor.query.first()
        patient = User.query.filter_by(role='patient').first()
        if doc and patient:
            appt = Appointment(doctor_id=doc.id, patient_id=patient.id, date=datetime.utcnow().date(), time='11:00', status='Booked')
            db.session.add(appt)
            db.session.commit()
