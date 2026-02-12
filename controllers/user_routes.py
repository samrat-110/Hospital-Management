from flask import Blueprint, render_template
from models.models import Student, Course

user_bp = Blueprint('user', __name__, url_prefix='/user')

@user_bp.route('/students', methods=['GET'])
def view_students():
    students = Student.query.all()
    return render_template('students_list.html', students=students), 200

@user_bp.route('/courses', methods=['GET'])
def view_courses():
    courses = Course.query.all()
    return render_template('courses_list.html', courses=courses), 200
