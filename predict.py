import os
import sys
import numpy as np
import pandas as pd
import joblib
import cv2
from PIL import Image

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__))))
from config import Config

# Try to import TensorFlow
HAS_TENSORFLOW = False
try:
    import tensorflow as tf
    HAS_TENSORFLOW = True
except ImportError:
    pass

# Global variable cache for models
_models = {}

def get_model(name):
    """Retrieve a model from the cache or load it if not cached yet."""
    global _models
    if name in _models:
        return _models[name]
        
    model_path = os.path.join(Config.MODELS_DIR, name)
    if not os.path.exists(model_path):
        return None
        
    try:
        if name.endswith('.keras'):
            if HAS_TENSORFLOW:
                _models[name] = tf.keras.models.load_model(model_path)
            else:
                return None
        else:
            _models[name] = joblib.load(model_path)
        return _models[name]
    except Exception as e:
        print(f"Error loading model {name}: {e}")
        return None

def predict_food_freshness(image_path):
    """
    Predict food freshness from an uploaded image.
    Classes: 'Fresh', 'Slightly Stale', 'Unsafe'
    Supports Keras CNN (if TensorFlow present) or Scikit-learn RF fallback.
    """
    recommendations = {
        'Fresh': 'Safe for donation. Proceed with quick matching.',
        'Slightly Stale': 'Process urgently! Donate to nearest NGO or orphanages within 2-3 hours.',
        'Unsafe': 'UNSAFE for consumption. Reject donation. Suggest composting/waste management.'
    }
    
    # 1. Check if TensorFlow is available and load CNN
    if HAS_TENSORFLOW:
        model = get_model('freshness_cnn.keras')
        if model is not None:
            try:
                img = cv2.imread(image_path)
                if img is None:
                    pil_img = Image.open(image_path)
                    img = np.array(pil_img)
                    img = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
                img_resized = cv2.resize(img, (64, 64))
                img_normalized = img_resized / 255.0
                img_input = np.expand_dims(img_normalized, axis=0)
                
                preds = model.predict(img_input)
                classes = ['Fresh', 'Slightly Stale', 'Unsafe']
                class_idx = np.argmax(preds[0])
                confidence = float(preds[0][class_idx])
                pred_class = classes[class_idx]
                return pred_class, confidence, recommendations[pred_class]
            except Exception as e:
                print(f"CNN prediction error: {e}")
                
    # 2. Fallback to Scikit-learn Random Forest model
    rf_model = get_model('freshness_rf.joblib')
    if rf_model is not None:
        try:
            img = cv2.imread(image_path)
            if img is None:
                pil_img = Image.open(image_path)
                img = np.array(pil_img)
                img = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
            img_resized = cv2.resize(img, (32, 32))
            img_flattened = img_resized.flatten().reshape(1, -1)
            
            pred_class = rf_model.predict(img_flattened)[0]
            # Random Forest class names are already lowercase 'fresh', 'stale', 'unsafe'
            # Convert to Title case to match schema constraints
            title_classes = {
                'fresh': 'Fresh',
                'stale': 'Slightly Stale',
                'unsafe': 'Unsafe'
            }
            pred_title = title_classes.get(pred_class, 'Fresh')
            
            # Predict probabilities for confidence
            probs = rf_model.predict_proba(img_flattened)[0]
            confidence = float(max(probs))
            
            return pred_title, confidence, recommendations[pred_title]
        except Exception as e:
            print(f"RF Freshness prediction error: {e}")

    # 3. Simple Heuristic Fallback if no models are available
    try:
        img = cv2.imread(image_path)
        if img is None:
            pil_img = Image.open(image_path)
            img = np.array(pil_img)
            img = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
        avg_color = img.mean(axis=(0,1))
        green = avg_color[1]
        red = avg_color[2]
        
        if green > red and green > 100:
            pred = 'Fresh'
        elif green < 60:
            pred = 'Unsafe'
        else:
            pred = 'Slightly Stale'
            
        return pred, 0.75, recommendations[pred] + " (Heuristic Fallback)"
    except Exception:
        return "Fresh", 0.5, recommendations["Fresh"] + " (Hardcoded Fallback)"

def predict_shelf_life(food_type, hours_since_prep, temperature, humidity, storage_method):
    """Predict remaining safe shelf life hours."""
    bundle = get_model('shelf_life_rf.joblib')
    if bundle is None:
        base_life = 48.0
        if food_type == 'Dairy': base_life = 24.0
        elif food_type == 'Cooked Meals': base_life = 12.0
        
        temp_factor = max(0.1, 1.0 - (temperature - 4.0)/40.0)
        remaining = base_life * temp_factor - hours_since_prep
        return max(0.0, round(remaining, 1))

    try:
        preprocessor = bundle['preprocessor']
        model = bundle['model']
        
        input_data = pd.DataFrame([{
            'food_type': food_type,
            'hours_since_prep': float(hours_since_prep),
            'temperature': float(temperature),
            'humidity': float(humidity),
            'storage_method': storage_method
        }])
        
        input_processed = preprocessor.transform(input_data)
        prediction = model.predict(input_processed)[0]
        return max(0.0, round(prediction, 1))
    except Exception as e:
        print(f"Shelf life prediction error: {e}")
        return 6.0

def predict_donation_priority(quantity, remaining_shelf_life, nearby_beneficiaries, distance, food_category):
    """Predict donation urgency: Low, Medium, High."""
    bundle = get_model('priority_rf.joblib')
    if bundle is None:
        if remaining_shelf_life <= 6.0:
            return 'High'
        elif remaining_shelf_life <= 18.0 or quantity > 50:
            return 'Medium'
        return 'Low'

    try:
        preprocessor = bundle['preprocessor']
        model = bundle['model']
        
        input_data = pd.DataFrame([{
            'quantity': float(quantity),
            'remaining_shelf_life': float(remaining_shelf_life),
            'nearby_beneficiaries': int(nearby_beneficiaries),
            'distance': float(distance),
            'food_category': food_category
        }])
        
        input_processed = preprocessor.transform(input_data)
        prediction = model.predict(input_processed)[0]
        return prediction
    except Exception as e:
        print(f"Priority prediction error: {e}")
        return 'Medium'

def recommend_ngo(lat, lng, category, db_ngos):
    """Recommend nearest NGO using KNN or simple distance heuristics."""
    if not db_ngos:
        return []
        
    results = []
    for ngo in db_ngos:
        dist = float(np.sqrt((ngo['latitude'] - lat)**2 + (ngo['longitude'] - lng)**2) * 111.0)
        reqs = (ngo['current_requests'] or "").lower()
        cat_match = 1.2 if category.lower() in reqs else 0.8
        cap_factor = 1.0 if ngo['capacity'] > 10 else 0.5
        
        score = dist / (cat_match * cap_factor)
        results.append({
            'ngo_id': ngo['id'],
            'name': ngo['name'],
            'latitude': ngo['latitude'],
            'longitude': ngo['longitude'],
            'distance_km': round(dist, 2),
            'score': score,
            'capacity': ngo['capacity'],
            'requests': ngo['current_requests']
        })
        
    results = sorted(results, key=lambda x: x['score'])
    return results

def predict_food_demand(day_of_week, month, prev_day_donation, is_weekend, event_nearby):
    """Predict daily demand in kg."""
    bundle = get_model('demand_lr.joblib')
    if bundle is None:
        base_demand = prev_day_donation * 0.95
        if is_weekend: base_demand += 20.0
        if event_nearby: base_demand += 40.0
        return round(base_demand, 1)

    try:
        model = bundle['model']
        input_data = np.array([[day_of_week, month, float(prev_day_donation), int(is_weekend), int(event_nearby)]])
        prediction = model.predict(input_data)[0]
        return max(5.0, round(prediction, 1))
    except Exception as e:
        print(f"Demand prediction error: {e}")
        return round(prev_day_donation, 1)

def detect_suspicious_donation(quantity, hours_since_last_donation, failed_login_attempts):
    """Detect suspicious donations using Isolation Forest."""
    model = get_model('fraud_detector.joblib')
    if model is None:
        if quantity > 500.0 or failed_login_attempts >= 3 or hours_since_last_donation < 0.05:
            return 1
        return 0

    try:
        input_data = pd.DataFrame([{
            'quantity': float(quantity),
            'hours_since_last_donation': float(hours_since_last_donation),
            'failed_login_attempts': int(failed_login_attempts)
        }])
        
        pred = model.predict(input_data)[0]
        return 1 if pred == -1 else 0
    except Exception as e:
        print(f"Anomaly detection error: {e}")
        return 0

def recommend_volunteers(volunteers_list, donor_lat, donor_lng):
    """Score volunteers suitability."""
    model_bundle = get_model('volunteer_rf.joblib')
    
    vehicle_weights = {
        'Motorcycle': 1.0,
        'Car': 0.8,
        'Electric Scooter': 0.7,
        'Scooter': 0.6,
        'Bicycle': 0.4,
        'Walking': 0.2
    }
    
    scored_volunteers = []
    for v in volunteers_list:
        v_lat = float(v['current_lat'])
        v_lng = float(v['current_lng'])
        dist = float(np.sqrt((v_lat - donor_lat)**2 + (v_lng - donor_lng)**2) * 111.0)
        
        v_rating = float(v.get('rating', 5.0))
        success_rate = float(v.get('delivery_success_rate', 1.0))
        vehicle_type = v.get('vehicle_type', 'Motorcycle')
        vehicle_score = vehicle_weights.get(vehicle_type, 0.5)
        
        if model_bundle is not None:
            try:
                model = model_bundle['model']
                features = np.array([[dist, v_rating, vehicle_score, success_rate]])
                suitability = float(model.predict(features)[0])
            except Exception as e:
                print(f"Volunteer model scoring error: {e}")
                suitability = 50.0
        else:
            suitability = (v_rating * 2.0) + (vehicle_score * 3.0) + (success_rate * 4.0) - (dist * 0.5)
            suitability = max(0.0, min(100.0, (suitability / 14.0) * 100))
            
        scored_volunteers.append({
            'volunteer_id': v['id'],
            'name': v['name'],
            'contact': v['contact'],
            'vehicle_type': vehicle_type,
            'distance_km': round(dist, 2),
            'suitability_score': round(suitability, 1),
            'rating': v_rating
        })
        
    scored_volunteers = sorted(scored_volunteers, key=lambda x: x['suitability_score'], reverse=True)
    return scored_volunteers
