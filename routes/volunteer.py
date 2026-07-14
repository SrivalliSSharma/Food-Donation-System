from flask import Blueprint, render_template, redirect, url_for, request, flash, jsonify
from flask_login import login_required, current_user
import sqlite3
import os
import sys
import json

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from utils.db import get_db_connection
from utils.routing import generate_optimized_delivery_route

volunteer_bp = Blueprint('volunteer', __name__)

@volunteer_bp.route('/volunteer/dashboard')
@login_required
def dashboard():
    if current_user.role != 'volunteer':
        return redirect(url_for('index'))
        
    conn = get_db_connection()
    
    # Get volunteer profile
    vol_profile = conn.execute("SELECT * FROM volunteers WHERE user_id = ?", (current_user.id,)).fetchone()
    if not vol_profile:
        conn.close()
        flash("Volunteer Profile not found.", "danger")
        return redirect(url_for('index'))
        
    vol_id = vol_profile['id']
    
    # Fetch volunteer's active deliveries
    active_deliveries = conn.execute(
        """SELECT d.id as delivery_id, d.status as delivery_status, d.route_details, d.qr_code_data,
                  don.id as donation_id, don.food_name, don.quantity, don.category, don.priority, don.image_path,
                  u.email as donor_email,
                  n.name as ngo_name, n.address as ngo_address, n.latitude as ngo_lat, n.longitude as ngo_lng
           FROM deliveries d
           JOIN donations don ON d.donation_id = don.id
           JOIN users u ON don.donor_id = u.id
           JOIN ngos n ON d.ngo_id = n.id
           WHERE d.volunteer_id = ? AND d.status != 'Completed'""",
        (vol_id,)
    ).fetchall()
    
    # Fetch available unassigned deliveries
    # NGO Lat/Lng and Donor Lat/Lng (mock donor lat/lng from profile or defaults)
    available_deliveries = conn.execute(
        """SELECT d.id as delivery_id, d.status as delivery_status,
                  don.id as donation_id, don.food_name, don.quantity, don.category, don.priority, don.shelf_life_hours,
                  n.name as ngo_name, n.address as ngo_address
           FROM deliveries d
           JOIN donations don ON d.donation_id = don.id
           JOIN ngos n ON d.ngo_id = n.id
           WHERE d.volunteer_id IS NULL AND d.status = 'Assigned'"""
    ).fetchall()
    
    # Completed count
    completed_count = conn.execute(
        "SELECT COUNT(*) as count FROM deliveries WHERE volunteer_id = ? AND status = 'Completed'",
        (vol_id,)
    ).fetchone()['count']
    
    conn.close()
    return render_template(
        'volunteer_dashboard.html',
        profile=vol_profile,
        active_deliveries=active_deliveries,
        available_deliveries=available_deliveries,
        completed_count=completed_count
    )

@volunteer_bp.route('/volunteer/accept/<int:delivery_id>', methods=['POST'])
@login_required
def accept_delivery(delivery_id):
    if current_user.role != 'volunteer':
        return redirect(url_for('index'))
        
    conn = get_db_connection()
    vol_profile = conn.execute("SELECT * FROM volunteers WHERE user_id = ?", (current_user.id,)).fetchone()
    if not vol_profile:
        conn.close()
        return redirect(url_for('index'))
        
    vol_id = vol_profile['id']
    
    # Get delivery + associated donation/NGO coordinates to run A* routing
    delivery_data = conn.execute(
        """SELECT d.id, n.latitude as ngo_lat, n.longitude as ngo_lng
           FROM deliveries d
           JOIN ngos n ON d.ngo_id = n.id
           WHERE d.id = ?""",
        (delivery_id,)
    ).fetchone()
    
    if not delivery_data:
        conn.close()
        flash("Delivery record not found.", "danger")
        return redirect(url_for('volunteer.dashboard'))
        
    # Run route optimization A* algorithm
    donor_lat = 40.7128 # default/mock donor coords
    donor_lng = -74.0060
    ngo_lat = delivery_data['ngo_lat']
    ngo_lng = delivery_data['ngo_lng']
    
    route_info = generate_optimized_delivery_route(donor_lat, donor_lng, ngo_lat, ngo_lng)
    
    # Generate unique QR code payload for tracking
    qr_data = f"DONATION-DELIVERY-{delivery_id}-VOL-{vol_id}-{int(route_info['distance_km']*100)}"
    
    try:
        cursor = conn.cursor()
        # Accept delivery
        cursor.execute(
            """UPDATE deliveries 
               SET volunteer_id = ?, status = 'In Transit', route_details = ?, qr_code_data = ?, updated_at = CURRENT_TIMESTAMP 
               WHERE id = ?""",
            (vol_id, json.dumps(route_info), qr_data, delivery_id)
        )
        
        # Update donation status
        cursor.execute(
            """UPDATE donations 
               SET status = 'In Transit' 
               WHERE id = (SELECT donation_id FROM deliveries WHERE id = ?)""",
            (delivery_id,)
        )
        
        # Mark volunteer as Busy
        cursor.execute(
            "UPDATE volunteers SET availability = 'Busy' WHERE id = ?",
            (vol_id,)
        )
        
        conn.commit()
        flash("Delivery accepted! Optimized route generated via A* algorithm.", "success")
    except Exception as e:
        conn.rollback()
        flash(f"Error accepting delivery: {e}", "danger")
    finally:
        conn.close()
        
    return redirect(url_for('volunteer.dashboard'))

@volunteer_bp.route('/volunteer/complete/<int:delivery_id>', methods=['POST'])
@login_required
def complete_delivery(delivery_id):
    if current_user.role != 'volunteer':
        return redirect(url_for('index'))
        
    conn = get_db_connection()
    vol_profile = conn.execute("SELECT * FROM volunteers WHERE user_id = ?", (current_user.id,)).fetchone()
    if not vol_profile:
        conn.close()
        return redirect(url_for('index'))
        
    vol_id = vol_profile['id']
    
    try:
        cursor = conn.cursor()
        # Complete delivery
        cursor.execute(
            "UPDATE deliveries SET status = 'Completed', updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (delivery_id,)
        )
        
        # Complete donation
        cursor.execute(
            """UPDATE donations 
               SET status = 'Delivered' 
               WHERE id = (SELECT donation_id FROM deliveries WHERE id = ?)""",
            (delivery_id,)
        )
        
        # Mark volunteer as Available
        cursor.execute(
            "UPDATE volunteers SET availability = 'Available' WHERE id = ?",
            (vol_id,)
        )
        
        # Update success rate slightly
        cursor.execute(
            "UPDATE volunteers SET delivery_success_rate = MIN(1.0, delivery_success_rate + 0.01) WHERE id = ?",
            (vol_id,)
        )
        
        conn.commit()
        flash("Delivery completed! Thank you for your service.", "success")
    except Exception as e:
        conn.rollback()
        flash(f"Error completing delivery: {e}", "danger")
    finally:
        conn.close()
        
    return redirect(url_for('volunteer.dashboard'))
