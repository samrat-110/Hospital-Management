# controllers/appointment_routes.py
from flask import Blueprint, render_template, request
from models.models import db, Doctor, Appointment, User
from flask_login import login_required, current_user
from functools import wraps
from datetime import datetime

appointments_bp = Blueprint('appointments', __name__, url_prefix='/appointments')

def role_required(role):
    def wrapper(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if not current_user.is_authenticated:
                return render_template('login.html', error='Please login'), 200
            if current_user.role != role:
                return render_template('index.html', error='Unauthorized'), 200
            return f(*args, **kwargs)
        return decorated
    return wrapper

# Patient: view doctors and book
@appointments_bp.route('/doctors', methods=['GET'])
@login_required
@role_required('patient')
def view_doctors_for_patient():
    doctors = Doctor.query.all()
    return render_template('doctor_list_patient.html', doctors=doctors), 200

@appointments_bp.route('/book/<int:doctor_id>', methods=['GET', 'POST'])
@login_required
@role_required('patient')
def book_appointment(doctor_id):
    doc = Doctor.query.get_or_404(doctor_id)
    if request.method == 'POST':
        date_str = request.form.get('date', '').strip()
        time_str = request.form.get('time', '').strip()
        try:
            appt_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except Exception:
            return render_template('appointment_book.html', doctor=doc, error='Invalid date format (YYYY-MM-DD)'), 200

        # Prevent double-booking
        existing = Appointment.query.filter_by(doctor_id=doc.id, date=appt_date, time=time_str, status='Booked').first()
        if existing:
            return render_template('appointment_book.html', doctor=doc, error='Slot already booked'), 200

        try:
            appt = Appointment(doctor_id=doc.id, patient_id=current_user.id, date=appt_date, time=time_str, status='Booked')
            db.session.add(appt)
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            return render_template('appointment_book.html', doctor=doc, error=str(e)), 200

        return render_template('patient_dashboard.html', message='Appointment booked', appointments=Appointment.query.filter_by(patient_id=current_user.id).all()), 200

    return render_template('appointment_book.html', doctor=doc), 200

# Patient: view own appointments
@appointments_bp.route('/my', methods=['GET'])
@login_required
@role_required('patient')
def my_appointments():
    appts = Appointment.query.filter_by(patient_id=current_user.id).order_by(Appointment.date.desc(), Appointment.time).all()
    return render_template('patient_dashboard.html', appointments=appts), 200

# Patient: cancel appointment
@appointments_bp.route('/cancel/<int:appt_id>', methods=['POST'])
@login_required
@role_required('patient')
def cancel_appointment(appt_id):
    appt = Appointment.query.get_or_404(appt_id)
    if appt.patient_id != current_user.id and current_user.role != 'admin':
        return render_template('index.html', error='Unauthorized'), 200
    appt.status = 'Cancelled'
    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        return render_template('patient_dashboard.html', appointments=Appointment.query.filter_by(patient_id=current_user.id).all(), error=str(e)), 200
    return render_template('patient_dashboard.html', appointments=Appointment.query.filter_by(patient_id=current_user.id).all(), message='Cancelled'), 200

# Patient: reschedule (simple implementation)
@appointments_bp.route('/reschedule/<int:appt_id>', methods=['GET', 'POST'])
@login_required
@role_required('patient')
def reschedule_appointment(appt_id):
    appt = Appointment.query.get_or_404(appt_id)
    if appt.patient_id != current_user.id:
        return render_template('index.html', error='Unauthorized'), 200
    if request.method == 'POST':
        date_str = request.form.get('date', '').strip()
        time_str = request.form.get('time', '').strip()
        try:
            new_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except Exception:
            return render_template('reschedule.html', appointment=appt, error='Invalid date format'), 200
        # check double booking for the doctor
        existing = Appointment.query.filter_by(doctor_id=appt.doctor_id, date=new_date, time=time_str, status='Booked').first()
        if existing and existing.id != appt.id:
            return render_template('reschedule.html', appointment=appt, error='Slot already booked'), 200
        appt.date = new_date
        appt.time = time_str
        appt.status = 'Booked'
        try:
            db.session.commit()
        except Exception as e:
            db.session.rollback()
            return render_template('reschedule.html', appointment=appt, error=str(e)), 200
        return render_template('patient_dashboard.html', appointments=Appointment.query.filter_by(patient_id=current_user.id).all(), message='Rescheduled'), 200
    return render_template('reschedule.html', appointment=appt), 200

# Doctor: dashboard - only their appointments (mapped by Doctor.user_id)
@appointments_bp.route('/doctor/dashboard', methods=['GET'])
@login_required
@role_required('doctor')
def doctor_dashboard():
    doc = Doctor.query.filter_by(user_id=current_user.id).first()
    if not doc:
        # If no doctor profile linked, show empty with a message
        return render_template('doctor_dashboard.html', appointments=[], doctor=None, error='No doctor profile linked to this account'), 200
    appts = Appointment.query.filter_by(doctor_id=doc.id).order_by(Appointment.date, Appointment.time).all()
    return render_template('doctor_dashboard.html', appointments=appts, doctor=doc), 200

# Doctor: mark completed + add notes
@appointments_bp.route('/doctor/complete/<int:appt_id>', methods=['POST'])
@login_required
@role_required('doctor')
def doctor_complete(appt_id):
    appt = Appointment.query.get_or_404(appt_id)
    doc = Doctor.query.filter_by(user_id=current_user.id).first()
    if not doc or appt.doctor_id != doc.id:
        return render_template('doctor_dashboard.html', appointments=Appointment.query.filter_by(doctor_id=doc.id).all() if doc else [], doctor=doc, error='Unauthorized'), 200
    appt.status = 'Completed'
    appt.diagnosis = request.form.get('diagnosis', appt.diagnosis)
    appt.prescription = request.form.get('prescription', appt.prescription)
    appt.notes = request.form.get('notes', appt.notes)
    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        return render_template('doctor_dashboard.html', appointments=Appointment.query.filter_by(doctor_id=doc.id).all(), doctor=doc, error=str(e)), 200
    return render_template('doctor_dashboard.html', appointments=Appointment.query.filter_by(doctor_id=doc.id).all(), doctor=doc, message='Updated'), 200

# Admin: view all appointments (kept for convenience)
@appointments_bp.route('/all', methods=['GET'])
@login_required
@role_required('admin')
def all_appointments():
    appts = Appointment.query.order_by(Appointment.date.desc(), Appointment.time).all()
    return render_template('appointments_list.html', appointments=appts), 200
