from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_user, logout_user, login_required, current_user, UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
import os
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from utils.db import get_db_connection

auth_bp = Blueprint('auth', __name__)

class User(UserMixin):
    def __init__(self, id, username, email, role):
        self.id = id
        self.username = username
        self.email = email
        self.role = role

def get_user_by_id(user_id):
    conn = get_db_connection()
    user_row = conn.execute("SELECT id, username, email, role FROM users WHERE id = ?", (user_id,)).fetchone()
    conn.close()
    if user_row:
        return User(user_row['id'], user_row['username'], user_row['email'], user_row['role'])
    return None

def get_user_by_username(username):
    conn = get_db_connection()
    user_row = conn.execute("SELECT id, username, email, role, password FROM users WHERE username = ?", (username,)).fetchone()
    conn.close()
    return user_row

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect_to_dashboard(current_user.role)
        
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user_row = get_user_by_username(username)
        
        # Incremental count of failed logins for fraud prevention analysis
        # (simulate failed attempt checking)
        if user_row:
            if check_password_hash(user_row['password'], password):
                user = User(user_row['id'], user_row['username'], user_row['email'], user_row['role'])
                login_user(user)
                flash('Welcome back! Logged in successfully.', 'success')
                return redirect_to_dashboard(user.role)
            else:
                flash('Incorrect password. Please try again.', 'danger')
        else:
            flash('Username does not exist.', 'danger')
            
    return render_template('login.html')

@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect_to_dashboard(current_user.role)
        
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        role = request.form.get('role')
        
        # Registration extra profile parameters
        name = request.form.get('name')
        contact = request.form.get('contact')
        
        conn = get_db_connection()
        
        # Validate uniqueness
        existing_user = conn.execute("SELECT id FROM users WHERE username = ? OR email = ?", (username, email)).fetchone()
        if existing_user:
            conn.close()
            flash('Username or Email already registered.', 'warning')
            return redirect(url_for('auth.register'))
            
        hashed_pw = generate_password_hash(password)
        
        try:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT INTO users (username, email, password, role) VALUES (?, ?, ?, ?)",
                (username, email, hashed_pw, role)
            )
            user_id = cursor.lastrowid
            
            # Role specific updates
            if role == 'ngo':
                address = request.form.get('address')
                latitude = float(request.form.get('latitude', 40.7128))
                longitude = float(request.form.get('longitude', -74.0060))
                capacity = float(request.form.get('capacity', 100))
                requests_list = request.form.get('requests', '')
                
                cursor.execute(
                    "INSERT INTO ngos (user_id, name, contact, address, latitude, longitude, capacity, current_requests) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (user_id, name, contact, address, latitude, longitude, capacity, requests_list)
                )
            elif role == 'volunteer':
                vehicle = request.form.get('vehicle_type', 'Motorcycle')
                latitude = float(request.form.get('latitude', 40.7128))
                longitude = float(request.form.get('longitude', -74.0060))
                
                cursor.execute(
                    "INSERT INTO volunteers (user_id, name, contact, vehicle_type, current_lat, current_lng) VALUES (?, ?, ?, ?, ?, ?)",
                    (user_id, name, contact, vehicle, latitude, longitude)
                )
                
            conn.commit()
            flash('Registration successful! Please login.', 'success')
            return redirect(url_for('auth.login'))
            
        except Exception as e:
            conn.rollback()
            flash(f"Error during registration: {e}", 'danger')
        finally:
            conn.close()
            
    return render_template('register.html')

@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Logged out successfully.', 'info')
    return redirect(url_for('auth.login'))

def redirect_to_dashboard(role):
    if role == 'donor':
        return redirect(url_for('donor.dashboard'))
    elif role == 'ngo':
        return redirect(url_for('ngo.dashboard'))
    elif role == 'volunteer':
        return redirect(url_for('volunteer.dashboard'))
    elif role == 'admin':
        return redirect(url_for('admin.dashboard'))
    return redirect(url_for('index'))
