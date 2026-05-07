from flask import Blueprint, render_template, request, flash, redirect, url_for
from .models import User
from . import db
from werkzeug.security import generate_password_hash, check_password_hash
from flask_login import login_user, login_required, logout_user, current_user
import re

auth = Blueprint('auth', __name__)

def is_email(value: str) -> bool:
    return bool(value) and ("@" in value) and ("." in value)

def is_strong_password(pw: str) -> bool:
    # At least 8 chars, 1 uppercase, 1 lowercase, 1 number
    if not pw or len(pw) < 8:
        return False
    if not re.search(r"[A-Z]", pw):
        return False
    if not re.search(r"[a-z]", pw):
        return False
    if not re.search(r"[0-9]", pw):
        return False
    return True


# ===============================
# ADMIN LOGIN (WEB)
# ===============================
@auth.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('views.redirect_dashboard'))

    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '').strip()

        if not is_email(email):
            flash('Admin login requires an email. Students must log in using the mobile app.', category='error')
            return render_template("login.html", user=current_user)

        user = User.query.filter_by(email=email).first()

        if not user:
            flash('Account not found.', category='error')
            return render_template("login.html", user=current_user)

        if user.role != 'admin':
            flash('Students must log in using the mobile app.', category='error')
            return render_template("login.html", user=current_user)

        if not check_password_hash(user.password, password):
            flash('Incorrect password.', category='error')
            return render_template("login.html", user=current_user)

        login_user(user)
        flash('Logged in successfully!', category='success')
        return redirect(url_for('views.redirect_dashboard'))

    return render_template("login.html", user=current_user)


@auth.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('auth.login'))


# ===============================
# ADMIN SIGN UP (WEB) + VALIDATION + KEEP INPUTS
# ===============================
@auth.route('/sign-up', methods=['GET', 'POST'])
def sign_up():
    if current_user.is_authenticated:
        return redirect(url_for('views.redirect_dashboard'))

    errors = {}
    data = {
        "email": "",
        "firstName": "",
        "lastName": ""
    }

    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        first_name = request.form.get('firstName', '').strip()
        last_name = request.form.get('lastName', '').strip()
        password1 = request.form.get('password1', '').strip()
        password2 = request.form.get('password2', '').strip()

        # ✅ keep what user typed
        data["email"] = email
        data["firstName"] = first_name
        data["lastName"] = last_name

        # ✅ validations
        if not is_email(email):
            errors["email"] = "Please enter a valid email address."
        else:
            existing = User.query.filter_by(email=email).first()
            if existing:
                errors["email"] = "Email already exists."

        if len(first_name) < 2:
            errors["firstName"] = "First name must be at least 2 characters."

        if len(last_name) < 2:
            errors["lastName"] = "Last name must be at least 2 characters."

        if not is_strong_password(password1):
            errors["password1"] = "Password must be 8+ chars and include uppercase, lowercase, and a number."

        if password1 != password2:
            errors["password2"] = "Passwords don't match."

        if errors:
            flash("Please fix the errors below.", category="error")
            return render_template("sign_up.html", user=current_user, errors=errors, data=data)

        # ✅ create admin
        new_user = User(
            email=email,
            first_name=first_name,
            last_name=last_name,
            password=generate_password_hash(password1),
            role='admin'
        )
        db.session.add(new_user)
        db.session.commit()

        flash('Admin account created. Please log in.', category='success')
        return redirect(url_for('auth.login'))

    return render_template("sign_up.html", user=current_user, errors=errors, data=data)