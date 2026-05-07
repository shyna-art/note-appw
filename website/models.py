# models.py
from . import db
from flask_login import UserMixin

class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)

    email = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)

    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)

    address = db.Column(db.String(255))
    contact_number = db.Column(db.String(50))

    role = db.Column(db.String(20), nullable=False)  # 'admin' or 'student'
    student_number = db.Column(db.String(20), unique=True)
    section = db.Column(db.String(50))

    # ✅ ownership: which teacher created / owns this student
    teacher_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)

    # teacher (admin) -> students
    teacher = db.relationship(
        'User',
        remote_side=[id],
        backref=db.backref('students', lazy=True)
    )


class Attendance(db.Model):
    id = db.Column(db.Integer, primary_key=True)

    student_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(20), nullable=False)  # present / late / absent

    student = db.relationship('User', backref='attendance_records')