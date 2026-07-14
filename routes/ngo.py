from flask import Blueprint, render_template, redirect, url_for, request, flash
from flask_login import login_required, current_user
import sqlite3
import os
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from utils.db import get_db_connection

ngo_bp = Blueprint('ngo', __name__)

@ngo_bp.route('/ngo/dashboard')
@login_required
def dashboard():
    if current_user.role != 'ngo':
        return redirect(url_for('index'))
        
    conn = get_db_connection()
    
    # Get NGO profile details
    ngo_profile = conn.execute("SELECT * FROM ngos WHERE user_id = ?", (current_user.id,)).fetchone()
    if not ngo_profile:
        conn.close()
        flash("NGO Profile not found.", "danger")
        return redirect(url_for('index'))
        
    ngo_id = ngo_profile['id']
    
    # Get assigned deliveries
    deliveries = conn.execute(
        """SELECT d.id as delivery_id, d.status as delivery_status, 
                  don.id as donation_id, don.food_name, don.quantity, don.category, don.shelf_life_hours, don.priority, 
                  vol.name as volunteer_name, vol.contact as volunteer_contact
           FROM deliveries d
           JOIN donations don ON d.donation_id = don.id
           LEFT JOIN volunteers vol ON d.volunteer_id = vol.id
           WHERE d.ngo_id = ? AND d.status != 'Completed'""",
        (ngo_id,)
    ).fetchall()
    
    # Get completed deliveries
    history = conn.execute(
        """SELECT d.id as delivery_id, don.food_name, don.quantity, don.category, d.updated_at,
                  vol.name as volunteer_name
           FROM deliveries d
           JOIN donations don ON d.donation_id = don.id
           LEFT JOIN volunteers vol ON d.volunteer_id = vol.id
           WHERE d.ngo_id = ? AND d.status = 'Completed'
           ORDER BY d.updated_at DESC""",
        (ngo_id,)
    ).fetchall()
    
    # Total food received (kg)
    total_received_row = conn.execute(
        """SELECT SUM(don.quantity) as total 
           FROM deliveries d
           JOIN donations don ON d.donation_id = don.id
           WHERE d.ngo_id = ? AND d.status = 'Completed'""",
        (ngo_id,)
    ).fetchone()
    total_received = total_received_row['total'] if total_received_row['total'] else 0.0
    
    conn.close()
    return render_template(
        'ngo_dashboard.html', 
        profile=ngo_profile, 
        deliveries=deliveries, 
        history=history,
        total_received=total_received
    )

@ngo_bp.route('/ngo/update_requests', methods=['POST'])
@login_required
def update_requests():
    if current_user.role != 'ngo':
        return redirect(url_for('index'))
        
    requests_str = request.form.get('current_requests')
    capacity = float(request.form.get('capacity', 100))
    
    conn = get_db_connection()
    try:
        conn.execute(
            "UPDATE ngos SET current_requests = ?, capacity = ? WHERE user_id = ?",
            (requests_str, capacity, current_user.id)
        )
        conn.commit()
        flash("Food requirements updated successfully.", "success")
    except Exception as e:
        conn.rollback()
        flash(f"Error updating profile: {e}", "danger")
    finally:
        conn.close()
        
    return redirect(url_for('ngo.dashboard'))

@ngo_bp.route('/ngo/feedback/<int:delivery_id>', methods=['POST'])
@login_required
def submit_feedback(delivery_id):
    if current_user.role != 'ngo':
        return redirect(url_for('index'))
        
    rating = int(request.form.get('rating', 5))
    comment = request.form.get('comment', '')
    
    conn = get_db_connection()
    try:
        conn.execute(
            "INSERT INTO feedback (delivery_id, sender_role, rating, comment) VALUES (?, 'ngo', ?, ?)",
            (delivery_id, rating, comment)
        )
        conn.commit()
        flash("Feedback submitted successfully. Thank you!", "success")
    except Exception as e:
        conn.rollback()
        flash(f"Error submitting feedback: {e}", "danger")
    finally:
        conn.close()
        
    return redirect(url_for('ngo.dashboard'))
