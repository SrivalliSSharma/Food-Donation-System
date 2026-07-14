import sqlite3
import os
import sys
from werkzeug.security import generate_password_hash

# Adjust path to import config
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from config import Config

def init_db():
    db_dir = os.path.dirname(Config.DATABASE_PATH)
    if not os.path.exists(db_dir):
        os.makedirs(db_dir)
        print(f"Created database directory: {db_dir}")
        
    uploads_dir = Config.UPLOAD_FOLDER
    if not os.path.exists(uploads_dir):
        os.makedirs(uploads_dir)
        # Create a .gitkeep file to track the folder in git
        with open(os.path.join(uploads_dir, '.gitkeep'), 'w') as f:
            f.write('')
        print(f"Created uploads directory: {uploads_dir}")
        
    models_dir = Config.MODELS_DIR
    if not os.path.exists(models_dir):
        os.makedirs(models_dir)
        print(f"Created models directory: {models_dir}")

    reports_dir = os.path.join(os.path.dirname(Config.DATABASE_PATH), '..', 'reports')
    if not os.path.exists(reports_dir):
        os.makedirs(reports_dir)
        print(f"Created reports directory: {reports_dir}")

    conn = sqlite3.connect(Config.DATABASE_PATH)
    cursor = conn.cursor()
    
    schema_path = os.path.join(os.path.dirname(__file__), 'schema.sql')
    print(f"Reading schema from {schema_path}...")
    with open(schema_path, 'r') as f:
        schema_sql = f.read()
        
    cursor.executescript(schema_sql)
    conn.commit()
    print("Database tables created successfully.")
    
    # Seeding test users
    users_to_seed = [
        ('admin', 'admin@fooddonation.org', 'admin123', 'admin'),
        ('hotel_palace', 'donor@hotelpalace.com', 'donor123', 'donor'),
        ('ngo_hope', 'info@ngohope.org', 'ngo123', 'ngo'),
        ('john_doe', 'john@volunteer.com', 'vol123', 'volunteer')
    ]
    
    for username, email, password, role in users_to_seed:
        hashed_pw = generate_password_hash(password)
        try:
            cursor.execute(
                "INSERT INTO users (username, email, password, role) VALUES (?, ?, ?, ?)",
                (username, email, hashed_pw, role)
            )
            user_id = cursor.lastrowid
            
            # Seeding role-specific profile details
            if role == 'ngo':
                cursor.execute(
                    "INSERT INTO ngos (user_id, name, contact, address, latitude, longitude, capacity, current_requests) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (user_id, 'Hope Shelter & Orphanage', '+1-555-0199', '123 Care Street, Cityville', 40.7128, -74.0060, 50.0, 'Rice, Bread, Vegetables')
                )
            elif role == 'volunteer':
                cursor.execute(
                    "INSERT INTO volunteers (user_id, name, contact, vehicle_type, availability, current_lat, current_lng) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (user_id, 'John Doe', '+1-555-0144', 'Motorcycle', 'Available', 40.7150, -74.0090)
                )
        except sqlite3.IntegrityError:
            print(f"User {username} already exists.")
            
    # Seed mock NGOs
    mock_ngos = [
        ('Grace Food Bank', '+1-555-0211', '456 Giving Ave, Townsville', 40.7200, -74.0100, 150.0, 'Dairy, Meals, Fruits'),
        ('Youth Haven Orphanage', '+1-555-0222', '789 Hope Road, Metrocity', 40.7090, -74.0010, 80.0, 'Sandwiches, Milk, Cooked Rice')
    ]
    for idx, (name, contact, address, lat, lng, cap, reqs) in enumerate(mock_ngos):
        username = f"ngo_test_{idx}"
        email = f"test_{idx}@ngo.org"
        hashed_pw = generate_password_hash("ngo123")
        try:
            cursor.execute("INSERT INTO users (username, email, password, role) VALUES (?, ?, ?, ?)", (username, email, hashed_pw, 'ngo'))
            uid = cursor.lastrowid
            cursor.execute(
                "INSERT INTO ngos (user_id, name, contact, address, latitude, longitude, capacity, current_requests) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (uid, name, contact, address, lat, lng, cap, reqs)
            )
        except sqlite3.IntegrityError:
            pass

    # Seed mock Volunteers
    mock_volunteers = [
        ('Alice Smith', '+1-555-0233', 'Car', 'Available', 40.7110, -74.0040, 4.8, 0.95),
        ('Bob Miller', '+1-555-0244', 'Electric Scooter', 'Available', 40.7180, -74.0080, 4.9, 0.98)
    ]
    for idx, (name, contact, vehicle, avail, lat, lng, rating, rate) in enumerate(mock_volunteers):
        username = f"volunteer_test_{idx}"
        email = f"test_{idx}@volunteer.org"
        hashed_pw = generate_password_hash("vol123")
        try:
            cursor.execute("INSERT INTO users (username, email, password, role) VALUES (?, ?, ?, ?)", (username, email, hashed_pw, 'volunteer'))
            uid = cursor.lastrowid
            cursor.execute(
                "INSERT INTO volunteers (user_id, name, contact, vehicle_type, availability, current_lat, current_lng, rating, delivery_success_rate) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (uid, name, contact, vehicle, avail, lat, lng, rating, rate)
            )
        except sqlite3.IntegrityError:
            pass
            
    conn.commit()
    conn.close()
    print("Database seeding completed.")

if __name__ == '__main__':
    init_db()
