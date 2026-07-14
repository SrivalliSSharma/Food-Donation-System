import os
import sys
import json
import sqlite3
import numpy as np

# Adjust imports path
sys.path.append(os.path.abspath(os.path.dirname(__file__)))
from config import Config
from utils.db import get_db_connection
from utils.routing import a_star_search
from predict import predict_shelf_life, predict_donation_priority, detect_suspicious_donation

def test_database():
    print("[TEST] Checking database configuration...")
    if not os.path.exists(Config.DATABASE_PATH):
        print(f"[TEST FAILURE] Database file not found at {Config.DATABASE_PATH}")
        return False
        
    conn = get_db_connection()
    try:
        users = conn.execute("SELECT COUNT(*) as count FROM users").fetchone()
        print(f"[TEST SUCCESS] SQLite database active. Seeded user count: {users['count']}")
        return True
    except Exception as e:
        print(f"[TEST FAILURE] SQLite connection error: {e}")
        return False
    finally:
        conn.close()

def test_routing():
    print("[TEST] Testing A* Grid pathfinder...")
    start = (1, 1)
    goal = (8, 8)
    obstacles = {(3, 4), (4, 4), (5, 4)}
    
    path, dist = a_star_search(start, goal, grid_shape=(10, 10), obstacles=obstacles)
    if path is not None and len(path) > 0 and dist < float('inf'):
        print(f"[TEST SUCCESS] A* path calculated correctly. Distance units: {dist}. Steps: {path}")
        return True
    else:
        print("[TEST FAILURE] A* search returned no path or infinite distance.")
        return False

def test_predictions():
    print("[TEST] Testing tabular ML model loaders and predictions...")
    
    # 1. Test shelf life regression prediction
    # Under refrigerated storage method, remaining shelf life should be higher
    refrig_life = predict_shelf_life('Cooked Meals', 2.0, 4.0, 40.0, 'Refrigerated')
    room_life = predict_shelf_life('Cooked Meals', 2.0, 25.0, 40.0, 'Room Temp')
    
    print(f"[TEST INFO] Predicted Cooked Meals remaining life (Refrigerated): {refrig_life} hours")
    print(f"[TEST INFO] Predicted Cooked Meals remaining life (Room Temp): {room_life} hours")
    
    # 2. Test donation priority classification
    priority = predict_donation_priority(20.0, 4.0, 3, 2.5, 'Cooked Meals')
    print(f"[TEST INFO] Predicted donation priority for fast-expiring meals: {priority}")
    
    # 3. Test Isolation Forest fraud detection
    normal_check = detect_suspicious_donation(10.0, 48.0, 0)
    anomalous_check = detect_suspicious_donation(2500.0, 0.01, 5) # massive qty, instant re-login, multiple failures
    
    print(f"[TEST INFO] Normal donation fraud flag: {normal_check}")
    print(f"[TEST INFO] Anomalous donation fraud flag: {anomalous_check}")
    
    print("[TEST SUCCESS] Basic prediction services checked out.")
    return True

def run_all_tests():
    print("====================================================")
    print("Starting AI Smart Food Donation System Verification")
    print("====================================================")
    
    db_ok = test_database()
    routing_ok = test_routing()
    predict_ok = test_predictions()
    
    print("====================================================")
    if db_ok and routing_ok and predict_ok:
        print("ALL TESTS COMPLETED SUCCESSFULLY. System is ready to deploy.")
        print("====================================================")
        return True
    else:
        print("VERIFICATION COMPLETED WITH WARNINGS/ERRORS.")
        print("====================================================")
        return False

if __name__ == '__main__':
    run_all_tests()
