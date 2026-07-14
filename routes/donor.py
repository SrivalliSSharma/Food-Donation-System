from flask import Blueprint, render_template, redirect, url_for, request, flash, current_app
from flask_login import login_required, current_user
import sqlite3
import os
import sys
from datetime import datetime
from werkzeug.utils import secure_filename

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from utils.db import get_db_connection
from config import Config
from predict import (predict_food_freshness, predict_shelf_life, 
                     predict_donation_priority, recommend_ngo, detect_suspicious_donation)
from utils.notification import trigger_stale_warning

donor_bp = Blueprint('donor', __name__)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in Config.ALLOWED_EXTENSIONS

@donor_bp.route('/donor/dashboard')
@login_required
def dashboard():
    if current_user.role != 'donor':
        return redirect(url_for('index'))
        
    conn = get_db_connection()
    # Fetch donor's donations
    donations = conn.execute(
        "SELECT * FROM donations WHERE donor_id = ? ORDER BY created_at DESC", 
        (current_user.id,)
    ).fetchall()
    
    # Calculate donor stats
    total_donations = len(donations)
    food_saved_kg = sum(d['quantity'] for d in donations if d['status'] == 'Delivered')
    carbon_reduced_co2 = round(food_saved_kg * 2.5, 1) # Heuristic: 1kg saved = 2.5kg CO2 reduced
    meals_served = int(food_saved_kg / 0.4) # Heuristic: 0.4kg = 1 meal
    
    conn.close()
    return render_template(
        'donor_dashboard.html', 
        donations=donations,
        total_donations=total_donations,
        food_saved_kg=food_saved_kg,
        carbon_reduced_co2=carbon_reduced_co2,
        meals_served=meals_served
    )

@donor_bp.route('/donor/add', methods=['GET', 'POST'])
@login_required
def add_donation():
    if current_user.role != 'donor':
        return redirect(url_for('index'))
        
    if request.method == 'POST':
        food_name = request.form.get('food_name')
        category = request.form.get('category')
        quantity = float(request.form.get('quantity', 1.0))
        prep_time_str = request.form.get('prep_time') # YYYY-MM-DDTHH:MM
        storage_temp = float(request.form.get('temperature', 20.0))
        humidity = float(request.form.get('humidity', 50.0))
        storage_method = request.form.get('storage_method')
        
        # Geolocation of donor (mocked or sent by client)
        latitude = float(request.form.get('latitude', 40.7128))
        longitude = float(request.form.get('longitude', -74.0060))
        
        # Secure Image Upload
        file = request.files.get('food_image')
        filename = None
        image_path = None
        
        if file and file.filename != '':
            if allowed_file(file.filename):
                filename = secure_filename(f"{current_user.id}_{int(datetime.now().timestamp())}_{file.filename}")
                os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)
                image_path = os.path.join(Config.UPLOAD_FOLDER, filename)
                file.save(image_path)
            else:
                flash('Invalid file type. Only PNG, JPG, JPEG, and WEBP images are allowed.', 'danger')
                return redirect(url_for('donor.add_donation'))
        
        # --- AI ML Predictions ---
        # 1. Fraud Detection (Isolation Forest)
        # Compute hours since last donation to input to Isolation Forest
        conn = get_db_connection()
        last_donation = conn.execute(
            "SELECT created_at FROM donations WHERE donor_id = ? ORDER BY created_at DESC LIMIT 1",
            (current_user.id,)
        ).fetchone()
        
        hours_since_last = 24.0 # default
        if last_donation:
            last_time = datetime.strptime(last_donation['created_at'], '%Y-%m-%d %H:%M:%S')
            hours_since_last = (datetime.now() - last_time).total_seconds() / 3600.0
            
        fraud_flag = detect_suspicious_donation(quantity, hours_since_last, 0)
        
        # 2. Food Freshness (CNN)
        freshness_pred = 'Fresh'
        freshness_conf = 1.0
        recommendation = "Safe for consumption"
        
        if image_path:
            freshness_pred, freshness_conf, recommendation = predict_food_freshness(image_path)
            
        # If food is unsafe, block donation
        if freshness_pred == 'Unsafe':
            conn.close()
            if image_path and os.path.exists(image_path):
                os.remove(image_path)
            flash('Rejected: Our AI freshness model flagged this food as UNSAFE for human consumption.', 'danger')
            return redirect(url_for('donor.add_donation'))
            
        # 3. Remaining Shelf-Life Prediction (Random Forest Regression)
        prep_time = datetime.strptime(prep_time_str, '%Y-%m-%dT%H:%M')
        hours_since_prep = (datetime.now() - prep_time).total_seconds() / 3600.0
        hours_since_prep = max(0.1, hours_since_prep)
        
        predicted_shelf_life = predict_shelf_life(category, hours_since_prep, storage_temp, humidity, storage_method)
        
        # If predicted shelf life is 0, reject
        if predicted_shelf_life <= 0:
            conn.close()
            if image_path and os.path.exists(image_path):
                os.remove(image_path)
            flash('Rejected: AI models predicted that this food is already spoiled or has 0 shelf life.', 'danger')
            return redirect(url_for('donor.add_donation'))
            
        # 4. Donation Priority Prediction (Decision Tree/Random Forest)
        # Fetch active NGO targets
        ngos_list = conn.execute("SELECT * FROM ngos").fetchall()
        db_ngos = [dict(ngo) for ngo in ngos_list]
        
        # Find closest NGO to compute distance
        closest_ngo_dist = 5.0 # default
        if db_ngos:
            matches = recommend_ngo(latitude, longitude, category, db_ngos)
            if matches:
                closest_ngo_dist = matches[0]['distance_km']
                
        num_beneficiaries = len(db_ngos)
        priority = predict_donation_priority(quantity, predicted_shelf_life, num_beneficiaries, closest_ngo_dist, category)
        
        # Insert Donation
        try:
            cursor = conn.cursor()
            cursor.execute(
                """INSERT INTO donations 
                (donor_id, food_name, category, quantity, prep_time, storage_temp, humidity, storage_method, 
                 shelf_life_hours, priority, image_path, freshness_prediction, freshness_confidence, fraud_flag) 
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (current_user.id, food_name, category, quantity, prep_time.strftime('%Y-%m-%d %H:%M:%S'), 
                 storage_temp, humidity, storage_method, predicted_shelf_life, priority, 
                 filename, freshness_pred, freshness_conf, fraud_flag)
            )
            donation_id = cursor.lastrowid
            conn.commit()
            
            # 5. NGO Auto-matching & Notification Alerts
            # Recommend NGOs using KNN
            matched_ngos = recommend_ngo(latitude, longitude, category, db_ngos)
            
            if matched_ngos:
                best_ngo = matched_ngos[0]
                # Auto-assign NGO to donation
                cursor.execute(
                    "UPDATE donations SET status = 'Accepted' WHERE id = ?",
                    (donation_id,)
                )
                
                # Setup delivery entry
                cursor.execute(
                    "INSERT INTO deliveries (donation_id, ngo_id, status) VALUES (?, ?, 'Assigned')",
                    (donation_id, best_ngo['ngo_id'])
                )
                conn.commit()
                
                # Check for Slightly Stale warnings
                if freshness_pred == 'Slightly Stale':
                    # Send alert to the matched NGO email and SMS
                    ngo_user = conn.execute("SELECT email FROM users WHERE id = (SELECT user_id FROM ngos WHERE id = ?)", (best_ngo['ngo_id'],)).fetchone()
                    if ngo_user:
                        trigger_stale_warning(donation_id, food_name, ngo_user['email'], best_ngo.get('contact'))
            
            if fraud_flag == 1:
                flash('Warning: Your donation was flagged as an anomaly by our AI fraud model. Admin review is pending.', 'warning')
            else:
                flash(f'Success! Food analyzed as {freshness_pred} ({freshness_conf*100:.0f}% confidence). Shelf life: {predicted_shelf_life} hrs. Urgency: {priority} Priority.', 'success')
                
            return redirect(url_for('donor.dashboard'))
            
        except Exception as e:
            conn.rollback()
            flash(f"Error adding donation: {e}", 'danger')
        finally:
            conn.close()
            
    return render_template('donor_add.html')

@donor_bp.route('/donor/history')
@login_required
def history():
    if current_user.role != 'donor':
        return redirect(url_for('index'))
        
    conn = get_db_connection()
    donations = conn.execute(
        """SELECT d.*, n.name as ngo_name 
           FROM donations d 
           LEFT JOIN deliveries del ON d.id = del.donation_id
           LEFT JOIN ngos n ON del.ngo_id = n.id
           WHERE d.donor_id = ? 
           ORDER BY d.created_at DESC""", 
        (current_user.id,)
    ).fetchall()
    conn.close()
    return render_template('donor_history.html', donations=donations)
