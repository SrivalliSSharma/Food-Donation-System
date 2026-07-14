from flask import Blueprint, request, jsonify
from flask_login import login_required, current_user
import os
import sys
from datetime import datetime
from werkzeug.utils import secure_filename

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from utils.db import get_db_connection
from config import Config
from predict import (predict_food_freshness, predict_shelf_life, 
                     predict_donation_priority, recommend_ngo, 
                     predict_food_demand, detect_suspicious_donation, recommend_volunteers)
from utils.routing import generate_optimized_delivery_route
from utils.chatbot_helper import get_chatbot_response

api_bp = Blueprint('api', __name__)

@api_bp.route('/api/predict/freshness', methods=['POST'])
def api_predict_freshness():
    """Endpoint to run CNN food freshness classification on uploaded image."""
    file = request.files.get('food_image')
    if not file or file.filename == '':
        return jsonify({'error': 'No file uploaded'}), 400
        
    filename = secure_filename(f"temp_api_{int(datetime.now().timestamp())}_{file.filename}")
    os.makedirs(Config.UPLOAD_FOLDER, exist_ok=True)
    temp_path = os.path.join(Config.UPLOAD_FOLDER, filename)
    file.save(temp_path)
    
    pred, conf, rec = predict_food_freshness(temp_path)
    
    # Remove temp file
    if os.path.exists(temp_path):
        os.remove(temp_path)
        
    return jsonify({
        'freshness_prediction': pred,
        'confidence': conf,
        'recommendation': rec
    })

@api_bp.route('/api/predict/shelf-life', methods=['POST'])
def api_predict_shelf_life():
    """Predict food shelf life based on temperature and category."""
    data = request.get_json() or {}
    food_type = data.get('food_type')
    hours_since_prep = float(data.get('hours_since_prep', 0.0))
    temperature = float(data.get('temperature', 20.0))
    humidity = float(data.get('humidity', 50.0))
    storage_method = data.get('storage_method', 'Room Temp')
    
    if not food_type:
        return jsonify({'error': 'Missing food_type'}), 400
        
    life = predict_shelf_life(food_type, hours_since_prep, temperature, humidity, storage_method)
    return jsonify({'shelf_life_remaining_hours': life})

@api_bp.route('/api/ngo/match', methods=['POST'])
def api_match_ngo():
    """Recommends nearest NGOs for a donation location coordinate using KNN."""
    data = request.get_json() or {}
    lat = float(data.get('latitude'))
    lng = float(data.get('longitude'))
    category = data.get('category', 'Vegetables')
    
    conn = get_db_connection()
    ngos_list = conn.execute("SELECT * FROM ngos").fetchall()
    db_ngos = [dict(n) for n in ngos_list]
    conn.close()
    
    matches = recommend_ngo(lat, lng, category, db_ngos)
    return jsonify({'ngos': matches})

@api_bp.route('/api/volunteer/recommend', methods=['POST'])
def api_recommend_volunteers():
    """Ranks available volunteers by distance and suitability scores."""
    data = request.get_json() or {}
    donor_lat = float(data.get('donor_lat'))
    donor_lng = float(data.get('donor_lng'))
    
    conn = get_db_connection()
    volunteers_list = conn.execute("SELECT * FROM volunteers WHERE availability = 'Available'").fetchall()
    db_volunteers = [dict(v) for v in volunteers_list]
    conn.close()
    
    recommendations = recommend_volunteers(db_volunteers, donor_lat, donor_lng)
    return jsonify({'volunteers': recommendations})

@api_bp.route('/api/route/optimize', methods=['POST'])
def api_optimize_route():
    """Calculates shortest delivery path using A* routing on a simulated city grid."""
    data = request.get_json() or {}
    donor_lat = float(data.get('donor_lat'))
    donor_lng = float(data.get('donor_lng'))
    ngo_lat = float(data.get('ngo_lat'))
    ngo_lng = float(data.get('ngo_lng'))
    
    route = generate_optimized_delivery_route(donor_lat, donor_lng, ngo_lat, ngo_lng)
    return jsonify(route)

@api_bp.route('/api/chatbot', methods=['POST'])
def api_chatbot():
    """Chatbot conversational response processing."""
    data = request.get_json() or {}
    message = data.get('message', '')
    response = get_chatbot_response(message)
    return jsonify({'response': response})

@api_bp.route('/api/analytics/weekly-trend', methods=['GET'])
def api_weekly_trend():
    """Fetches historical donation quantities aggregated by category for chart rendering."""
    conn = get_db_connection()
    trends = conn.execute(
        """SELECT category, SUM(quantity) as total_kg 
           FROM donations 
           GROUP BY category"""
    ).fetchall()
    
    # Simple projection demand prediction
    # Mocking next-day demand prediction based on historical average
    demand_avg_row = conn.execute("SELECT AVG(quantity) as avg_qty FROM donations").fetchone()
    avg_qty = demand_avg_row['avg_qty'] if demand_avg_row['avg_qty'] else 20.0
    
    # We call our prediction model for a weekend vs event check
    # Day=5 (Saturday), Month=7 (July), Prev=avg_qty, weekend=1, event=0
    predicted_demand = predict_food_demand(5, 7, avg_qty, 1, 0)
    
    conn.close()
    
    result = {
        'trend': {t['category']: t['total_kg'] for t in trends},
        'next_day_predicted_demand_kg': predicted_demand
    }
    return jsonify(result)
