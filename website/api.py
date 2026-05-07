from flask import Blueprint, request, jsonify
from werkzeug.security import check_password_hash
from .models import User, Attendance

api = Blueprint('api', __name__)

# ===============================
# LAB #5 - STUDENT LOGIN (MOBILE)
# ===============================
@api.route('/api/student/login', methods=['POST'])
def student_login():
    data = request.get_json() or {}

    identifier = (data.get('identifier') or "").strip()
    password = (data.get('password') or "").strip()

    if not identifier or not password:
        return jsonify({
            "success": False,
            "message": "Missing credentials"
        }), 400

    user = User.query.filter(
        (User.email == identifier) |
        (User.student_number == identifier)
    ).first()

    if not user or user.role != 'student':
        return jsonify({
            "success": False,
            "message": "Student not found"
        }), 404

    if not check_password_hash(user.password, password):
        return jsonify({
            "success": False,
            "message": "Incorrect password"
        }), 401

    return jsonify({
        "success": True,
        "student_id": user.id,
        "name": f"{user.first_name} {user.last_name}",
        "section": user.section
    }), 200


# ===============================
# LAB #6 - ATTENDANCE VIEW (MOBILE)
# ===============================
@api.route('/api/student/<int:student_id>/attendance', methods=['GET'])
def student_attendance(student_id):
    records = Attendance.query.filter_by(student_id=student_id) \
        .order_by(Attendance.date.desc()).all()

    attendance_list = []
    for record in records:
        attendance_list.append({
            "date": record.date.strftime("%Y-%m-%d"),
            "status": record.status
        })

    return jsonify({
        "success": True,
        "student_id": student_id,
        "records": attendance_list
    }), 200


# ===============================
# LAB #7 - NOTIFICATIONS (MOBILE)
# ===============================
@api.route('/api/student/<int:student_id>/notifications', methods=['GET'])
def student_notifications(student_id):
    records = Attendance.query.filter(
        Attendance.student_id == student_id,
        Attendance.status.in_(["absent", "late"])
    ).order_by(Attendance.date.desc()).all()

    notifications = []
    for record in records:
        if record.status == "absent":
            msg = f"You were marked ABSENT on {record.date.strftime('%Y-%m-%d')}."
        else:
            msg = f"You were marked LATE on {record.date.strftime('%Y-%m-%d')}."

        notifications.append({
            "date": record.date.strftime("%Y-%m-%d"),
            "status": record.status,
            "message": msg
        })

    return jsonify({
        "success": True,
        "student_id": student_id,
        "notifications": notifications,
        "count": len(notifications)
    }), 200