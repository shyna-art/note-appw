# views.py
from flask import Blueprint, render_template, abort, request, flash, redirect, url_for, jsonify
from flask_login import login_required, current_user
from .models import User, Attendance
from . import db
from werkzeug.security import generate_password_hash
from datetime import datetime, timedelta, date

views = Blueprint('views', __name__)


def teacher_students_query():
    """Base query for students owned by the logged-in teacher."""
    return User.query.filter_by(role='student', teacher_id=current_user.id)


# ===============================
# DASHBOARD (TEACHER/ADMIN ONLY)
# ===============================
@views.route('/')
@login_required
def redirect_dashboard():
    if current_user.role != 'admin':
        flash("Students must use the mobile app.", "error")
        return redirect(url_for('auth.logout'))

    today = date.today()

    # ✅ only this teacher's students
    total_students = teacher_students_query().count()
    teacher_student_ids = [s.id for s in teacher_students_query().all()]

    # if no students yet, keep everything zero safely
    if not teacher_student_ids:
        daily_counts = {"present": 0, "late": 0, "absent": 0, "total_students": 0}
        weekly_counts = {"present": 0, "late": 0, "absent": 0, "total_students": 0}
        daily_pct = {"present": 0, "late": 0, "absent": 0}
        weekly_pct = {"present": 0, "late": 0, "absent": 0}

        return render_template(
            "admin_dashboard.html",
            user=current_user,
            daily_pct=daily_pct,
            weekly_pct=weekly_pct,
            daily_counts=daily_counts,
            weekly_counts=weekly_counts
        )

    # ---------- DAILY COUNTS (teacher-only) ----------
    daily_present = Attendance.query.filter(
        Attendance.date == today,
        Attendance.status == 'present',
        Attendance.student_id.in_(teacher_student_ids)
    ).count()

    daily_late = Attendance.query.filter(
        Attendance.date == today,
        Attendance.status == 'late',
        Attendance.student_id.in_(teacher_student_ids)
    ).count()

    daily_absent = Attendance.query.filter(
        Attendance.date == today,
        Attendance.status == 'absent',
        Attendance.student_id.in_(teacher_student_ids)
    ).count()

    # ---------- WEEKLY RANGE ----------
    start_of_week = today - timedelta(days=today.weekday())
    end_of_week = start_of_week + timedelta(days=6)

    # ---------- WEEKLY COUNTS (teacher-only) ----------
    weekly_present = Attendance.query.filter(
        Attendance.date.between(start_of_week, end_of_week),
        Attendance.status == 'present',
        Attendance.student_id.in_(teacher_student_ids)
    ).count()

    weekly_late = Attendance.query.filter(
        Attendance.date.between(start_of_week, end_of_week),
        Attendance.status == 'late',
        Attendance.student_id.in_(teacher_student_ids)
    ).count()

    weekly_absent = Attendance.query.filter(
        Attendance.date.between(start_of_week, end_of_week),
        Attendance.status == 'absent',
        Attendance.student_id.in_(teacher_student_ids)
    ).count()

    # ---------- PERCENTAGES ----------
    if total_students > 0:
        daily_pct = {
            "present": round((daily_present / total_students) * 100, 2),
            "late": round((daily_late / total_students) * 100, 2),
            "absent": round((daily_absent / total_students) * 100, 2),
        }
        weekly_pct = {
            "present": round((weekly_present / total_students) * 100, 2),
            "late": round((weekly_late / total_students) * 100, 2),
            "absent": round((weekly_absent / total_students) * 100, 2),
        }
    else:
        daily_pct = weekly_pct = {"present": 0, "late": 0, "absent": 0}

    daily_counts = {
        "present": daily_present,
        "late": daily_late,
        "absent": daily_absent,
        "total_students": total_students
    }

    weekly_counts = {
        "present": weekly_present,
        "late": weekly_late,
        "absent": weekly_absent,
        "total_students": total_students
    }

    return render_template(
        "admin_dashboard.html",
        user=current_user,
        daily_pct=daily_pct,
        weekly_pct=weekly_pct,
        daily_counts=daily_counts,
        weekly_counts=weekly_counts
    )


# ===============================
# LIST STUDENTS + SAVE ATTENDANCE
# ===============================
@views.route('/admin/list_students', methods=['GET', 'POST'])
@login_required
def list_students():
    if current_user.role != 'admin':
        abort(403)

    section = request.args.get('section')

    students_q = teacher_students_query()
    if section:
        students_q = students_q.filter_by(section=section)

    students = students_q.order_by(User.last_name.asc(), User.first_name.asc()).all()

    today_date = date.today().strftime("%Y-%m-%d")

    if request.method == 'POST':
        attendance_date_str = request.form.get('attendance_date')
        if not attendance_date_str:
            flash('Attendance date is required.', 'error')
            return redirect(url_for('views.list_students'))

        try:
            attendance_date = datetime.strptime(attendance_date_str, "%Y-%m-%d").date()
        except ValueError:
            flash('Invalid date format.', 'error')
            return redirect(url_for('views.list_students'))

        # ✅ build a set of allowed student IDs (teacher-owned)
        allowed_ids = {s.id for s in students}

        for key, value in request.form.items():
            if key.startswith('attendance_'):
                try:
                    student_id = int(key.split('_')[1])
                except ValueError:
                    continue

                # ✅ SECURITY: skip if not your student
                if student_id not in allowed_ids:
                    continue

                record = Attendance.query.filter_by(student_id=student_id, date=attendance_date).first()
                if record:
                    record.status = value
                else:
                    db.session.add(Attendance(student_id=student_id, date=attendance_date, status=value))

        db.session.commit()
        flash('Attendance saved/updated successfully!', 'success')
        return redirect(url_for('views.list_students', section=section) if section else url_for('views.list_students'))

    return render_template(
        "list_students.html",
        students=students,
        user=current_user,
        today_date=today_date
    )


# ===============================
# EDIT STUDENT INFO (teacher-only)
# ===============================
@views.route('/admin/edit-student/<int:student_id>', methods=['GET', 'POST'])
@login_required
def edit_student(student_id):
    if current_user.role != 'admin':
        abort(403)

    # ✅ SECURITY: must be this teacher's student
    student = User.query.filter_by(
        id=student_id,
        role='student',
        teacher_id=current_user.id
    ).first()

    if not student:
        abort(404)

    if request.method == 'POST':
        email = (request.form.get('email') or "").strip()
        first_name = (request.form.get('first_name') or "").strip()
        last_name = (request.form.get('last_name') or "").strip()
        address = (request.form.get('address') or "").strip()
        contact = (request.form.get('contact') or "").strip()
        section = (request.form.get('section') or "").strip()

        # basic validation
        if not first_name or not last_name:
            flash("First name and last name are required.", "error")
            return redirect(url_for('views.edit_student', student_id=student_id))

        if not email:
            flash("Email is required.", "error")
            return redirect(url_for('views.edit_student', student_id=student_id))

        # ✅ prevent duplicate email (allow same if it's the same student)
        existing = User.query.filter(User.email == email, User.id != student.id).first()
        if existing:
            flash("Email already exists. Please use a different email.", "error")
            return redirect(url_for('views.edit_student', student_id=student_id))

        student.email = email
        student.first_name = first_name
        student.last_name = last_name
        student.address = address
        student.contact_number = contact
        student.section = section

        db.session.commit()
        flash("Student info updated successfully!", "success")
        return redirect(url_for('views.list_students'))

    return render_template(
        "edit_student.html",
        user=current_user,
        student=student
    )


# ===============================
# CHECK IF ATTENDANCE EXISTS (teacher-only)
# ===============================
@views.route('/admin/check-attendance')
@login_required
def check_attendance():
    if current_user.role != 'admin':
        abort(403)

    date_str = request.args.get('date')
    if not date_str:
        return jsonify({'exists': False})

    try:
        selected_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    except ValueError:
        return jsonify({'exists': False})

    # ✅ only check attendance for THIS teacher's students
    exists = db.session.query(Attendance.id).join(User, Attendance.student_id == User.id).filter(
        Attendance.date == selected_date,
        User.role == 'student',
        User.teacher_id == current_user.id
    ).first() is not None

    return jsonify({'exists': exists})


# ===============================
# ATTENDANCE REPORTS (teacher-only)
# ===============================
@views.route('/admin/attendance-reports')
@login_required
def attendance_reports():
    if current_user.role != 'admin':
        abort(403)

    selected_date = request.args.get('date')
    week_mode = request.args.get('week')
    section = request.args.get('section')

    if selected_date:
        selected_date = datetime.strptime(selected_date, "%Y-%m-%d").date()
    else:
        selected_date = date.today()

    if week_mode == "true":
        start_of_week = selected_date - timedelta(days=selected_date.weekday())
        end_of_week = start_of_week + timedelta(days=6)
        date_filter = Attendance.date.between(start_of_week, end_of_week)
    else:
        date_filter = Attendance.date == selected_date

    # ✅ join + filter by teacher ownership
    query = db.session.query(Attendance, User).join(User, Attendance.student_id == User.id).filter(
        date_filter,
        User.role == 'student',
        User.teacher_id == current_user.id
    )

    if section:
        query = query.filter(User.section == section)

    records = query.order_by(Attendance.date.desc()).all()

    present, late, absent = [], [], []

    for attendance, student in records:
        item = {
            "id": student.id,
            "name": f"{student.first_name} {student.last_name}",
            "date": attendance.date
        }
        if attendance.status == 'present':
            present.append(item)
        elif attendance.status == 'late':
            late.append(item)
        elif attendance.status == 'absent':
            absent.append(item)

    return render_template(
        "attendance_reports.html",
        present=present,
        late=late,
        absent=absent,
        selected_date=selected_date,
        user=current_user,
        week_mode=week_mode
    )


# ===============================
# UPDATE ATTENDANCE VIA AJAX (teacher-only)
# ===============================
@views.route('/admin/update-attendance', methods=['POST'])
@login_required
def update_attendance():
    if current_user.role != 'admin':
        abort(403)

    data = request.get_json() or {}
    student_id = data.get('student_id')
    new_status = data.get('status')
    selected_date = data.get('date')

    if not all([student_id, new_status, selected_date]):
        return jsonify({'success': False, 'message': 'Missing data'}), 400

    try:
        student_id = int(student_id)
    except (TypeError, ValueError):
        return jsonify({'success': False, 'message': 'Invalid student_id'}), 400

    # ✅ SECURITY: confirm student belongs to current teacher
    student = User.query.filter_by(id=student_id, role='student', teacher_id=current_user.id).first()
    if not student:
        return jsonify({'success': False, 'message': 'Not allowed'}), 403

    try:
        selected_date = datetime.strptime(selected_date, "%Y-%m-%d").date()
    except ValueError:
        return jsonify({'success': False, 'message': 'Invalid date'}), 400

    record = Attendance.query.filter_by(student_id=student_id, date=selected_date).first()
    if record:
        record.status = new_status
    else:
        db.session.add(Attendance(student_id=student_id, date=selected_date, status=new_status))

    db.session.commit()
    return jsonify({'success': True, 'status': new_status})


# ===============================
# CREATE STUDENT (teacher-owned)
# ===============================
@views.route('/admin/create-student', methods=['GET', 'POST'])
@login_required
def create_student():
    if current_user.role != 'admin':
        abort(403)

    if request.method == 'POST':
        email = (request.form.get('email') or "").strip()
        first_name = (request.form.get('first_name') or "").strip()
        last_name = (request.form.get('last_name') or "").strip()
        address = (request.form.get('address') or "").strip()
        contact = (request.form.get('contact') or "").strip()
        section = (request.form.get('section') or "").strip()

        # 🚫 REQUIRED FIELD CHECK
        if not email or not first_name or not last_name or not section:
            flash("All required fields must be filled in.", "error")
            return redirect(url_for('views.create_student'))

        # 🚫 DUPLICATE EMAIL CHECK
        if User.query.filter_by(email=email).first():
            flash("Email already exists.", "error")
            return redirect(url_for('views.create_student'))

        year = datetime.now().year

        # student number generator
        base_count = User.query.filter_by(role='student').count() + 1
        while True:
            student_number = f"{year}{base_count:04d}"
            if not User.query.filter_by(student_number=student_number).first():
                break
            base_count += 1

        new_student = User(
            email=email,
            first_name=first_name,
            last_name=last_name,
            address=address,
            contact_number=contact,
            role='student',
            section=section,
            student_number=student_number,
            password=generate_password_hash(student_number),
            teacher_id=current_user.id
        )

        db.session.add(new_student)
        db.session.commit()

        flash(f"Student created successfully. Student ID: {student_number}", "success")
        return redirect(url_for('views.list_students'))

    return render_template("create_student.html", user=current_user)

    # ===============================
# DELETE STUDENT (teacher-only)
# ===============================
@views.route('/admin/delete-student/<int:student_id>', methods=['POST'])
@login_required
def delete_student(student_id):
    if current_user.role != 'admin':
        return jsonify({"success": False, "message": "Forbidden"}), 403

    # ✅ only delete students owned by this teacher
    student = User.query.filter_by(
        id=student_id,
        role='student',
        teacher_id=current_user.id
    ).first()

    if not student:
        return jsonify({"success": False, "message": "Student not found"}), 404

    # ✅ delete attendance records first (important because of foreign key)
    Attendance.query.filter_by(student_id=student.id).delete()

    db.session.delete(student)
    db.session.commit()

    return jsonify({"success": True}), 200
