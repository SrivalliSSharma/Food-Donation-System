from flask import Blueprint, render_template, redirect, url_for, request, flash, send_file
from flask_login import login_required, current_user
import sqlite3
import os
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from utils.db import get_db_connection
from utils.pdf_generator import generate_donation_pdf

admin_bp = Blueprint('admin', __name__)

@admin_bp.route('/admin/dashboard')
@login_required
def dashboard():
    if current_user.role != 'admin':
        return redirect(url_for('index'))
        
    conn = get_db_connection()
    
    # 1. Total KPI Metrics
    totals = conn.execute(
        """SELECT 
           (SELECT COUNT(*) FROM donations) as total_donations,
           (SELECT COUNT(*) FROM ngos) as total_ngos,
           (SELECT COUNT(*) FROM volunteers) as total_volunteers,
           (SELECT SUM(quantity) FROM donations WHERE status = 'Delivered') as total_saved_food"""
    ).fetchone()
    
    food_saved = totals['total_saved_food'] if totals['total_saved_food'] else 0.0
    carbon_reduced = round(food_saved * 2.5, 1)
    meals_served = int(food_saved / 0.4)
    
    # 2. Recent donations table
    recent_donations = conn.execute(
        """SELECT d.*, u.username as donor_name 
           FROM donations d
           JOIN users u ON d.donor_id = u.id
           ORDER BY d.created_at DESC LIMIT 10"""
    ).fetchall()
    
    # 3. Fraud Monitoring (isolation forest flags)
    fraud_donations = conn.execute(
        """SELECT d.*, u.username as donor_name 
           FROM donations d
           JOIN users u ON d.donor_id = u.id
           WHERE d.fraud_flag = 1 
           ORDER BY d.created_at DESC"""
    ).fetchall()
    
    # 4. Donor Leaderboard
    leaderboard = conn.execute(
        """SELECT u.username, SUM(d.quantity) as total_kg, COUNT(d.id) as donations_count
           FROM donations d
           JOIN users u ON d.donor_id = u.id
           WHERE d.status = 'Delivered'
           GROUP BY u.id
           ORDER BY total_kg DESC LIMIT 5"""
    ).fetchall()
    
    # 5. AI Predictions statistics
    predictions_stats = conn.execute(
        """SELECT 
           (SELECT COUNT(*) FROM donations WHERE freshness_prediction = 'Fresh') as fresh_count,
           (SELECT COUNT(*) FROM donations WHERE freshness_prediction = 'Slightly Stale') as stale_count,
           (SELECT COUNT(*) FROM donations WHERE freshness_prediction = 'Unsafe') as unsafe_count,
           (SELECT AVG(freshness_confidence) FROM donations) as avg_confidence"""
    ).fetchone()
    
    conn.close()
    return render_template(
        'admin_dashboard.html',
        totals=totals,
        food_saved=food_saved,
        carbon_reduced=carbon_reduced,
        meals_served=meals_served,
        recent_donations=recent_donations,
        fraud_donations=fraud_donations,
        leaderboard=leaderboard,
        predictions_stats=predictions_stats
    )

@admin_bp.route('/admin/generate_report', methods=['POST'])
@login_required
def generate_report():
    if current_user.role != 'admin':
        return redirect(url_for('index'))
        
    report_type = request.form.get('report_type') # Donations, NGOs, Volunteers, Predictions
    
    conn = get_db_connection()
    data_list = []
    
    if report_type == 'Donations':
        rows = conn.execute("SELECT * FROM donations ORDER BY created_at DESC").fetchall()
        data_list = [dict(r) for r in rows]
    elif report_type == 'NGOs':
        rows = conn.execute("SELECT * FROM ngos").fetchall()
        data_list = [dict(r) for r in rows]
    elif report_type == 'Volunteers':
        rows = conn.execute("SELECT * FROM volunteers").fetchall()
        data_list = [dict(r) for r in rows]
    elif report_type == 'Predictions':
        rows = conn.execute("SELECT id, food_name, freshness_prediction, freshness_confidence, shelf_life_hours, fraud_flag FROM donations ORDER BY created_at DESC").fetchall()
        data_list = [dict(r) for r in rows]
        
    conn.close()
    
    # Generate the PDF file
    filename = f"{report_type.lower()}_report.pdf"
    pdf_path = generate_donation_pdf(report_type, data_list, filename)
    
    try:
        return send_file(pdf_path, as_attachment=True)
    except Exception as e:
        flash(f"Error generating download file: {e}", "danger")
        return redirect(url_for('admin.dashboard'))
