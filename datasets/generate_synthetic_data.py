import os
import csv
import random
import numpy as np
from PIL import Image, ImageDraw

def create_directory_structure():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    img_dirs = [
        os.path.join(base_dir, 'images', 'train', 'fresh'),
        os.path.join(base_dir, 'images', 'train', 'stale'),
        os.path.join(base_dir, 'images', 'train', 'unsafe'),
        os.path.join(base_dir, 'images', 'val', 'fresh'),
        os.path.join(base_dir, 'images', 'val', 'stale'),
        os.path.join(base_dir, 'images', 'val', 'unsafe')
    ]
    for d in img_dirs:
        os.makedirs(d, exist_ok=True)
    return base_dir

def generate_synthetic_images(base_dir):
    print("Generating synthetic food freshness images...")
    # Settings
    img_size = (64, 64)
    num_train = 80
    num_val = 20
    
    def generate_image(label):
        img = Image.new('RGB', img_size, color=(240, 240, 240))
        draw = ImageDraw.Draw(img)
        
        # Draw some food-like circle in the middle
        center_x, center_y = 32, 32
        radius = 20
        
        if label == 'fresh':
            # Fresh: Greenish/reddish healthy colors
            base_color = (random.randint(180, 255), random.randint(50, 100), 50)  # Red tomato-like
            if random.choice([True, False]):
                base_color = (50, random.randint(180, 255), 50)  # Green apple-like
            draw.ellipse([center_x - radius, center_y - radius, center_x + radius, center_y + radius], fill=base_color)
            # Add a nice little leaf
            draw.polygon([(32, 12), (36, 6), (28, 6)], fill=(34, 139, 34))
            
        elif label == 'stale':
            # Slightly stale: Brownish/yellowish faded colors
            base_color = (random.randint(150, 180), random.randint(130, 160), 80) # Brownish yellow
            draw.ellipse([center_x - radius, center_y - radius, center_x + radius, center_y + radius], fill=base_color)
            # Add some dark specks/spots
            for _ in range(5):
                sx = random.randint(20, 44)
                sy = random.randint(20, 44)
                draw.ellipse([sx-2, sy-2, sx+2, sy+2], fill=(100, 80, 40))
                
        else: # unsafe
            # Unsafe/moldy: Moldy green-grey, lots of black/white spots, irregular shape
            base_color = (random.randint(70, 100), random.randint(80, 110), random.randint(70, 100)) # Dull moldy grey-green
            draw.ellipse([center_x - radius, center_y - radius, center_x + radius, center_y + radius], fill=base_color)
            # Draw mold spots
            for _ in range(8):
                sx = random.randint(20, 44)
                sy = random.randint(20, 44)
                mr = random.randint(2, 5)
                # Blueish-white mold
                draw.ellipse([sx-mr, sy-mr, sx+mr, sy+mr], fill=(135, 160, 150))
            # Black rot spots
            for _ in range(4):
                sx = random.randint(20, 44)
                sy = random.randint(20, 44)
                draw.ellipse([sx-1, sy-1, sx+1, sy+1], fill=(20, 20, 20))
                
        # Convert to numpy and add random gaussian noise to simulate camera grain
        img_arr = np.array(img).astype(np.float32)
        noise = np.random.normal(0, 5.0, img_arr.shape)
        img_arr = np.clip(img_arr + noise, 0, 255).astype(np.uint8)
        return Image.fromarray(img_arr)

    for mode, count in [('train', num_train), ('val', num_val)]:
        for label in ['fresh', 'stale', 'unsafe']:
            for i in range(count):
                img = generate_image(label)
                filename = f"{label}_{i}.jpg"
                path = os.path.join(base_dir, 'images', mode, label, filename)
                img.save(path)
    print("Image generation complete.")

def generate_shelf_life_csv(base_dir):
    print("Generating shelf_life_data.csv...")
    filepath = os.path.join(base_dir, 'shelf_life_data.csv')
    categories = ['Vegetables', 'Fruits', 'Cooked Meals', 'Bakery', 'Dairy']
    storage_methods = ['Refrigerated', 'Room Temp', 'Sealed Container']
    
    with open(filepath, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['food_type', 'hours_since_prep', 'temperature', 'humidity', 'storage_method', 'shelf_life_remaining'])
        
        for _ in range(1000):
            food = random.choice(categories)
            hours_since_prep = round(random.uniform(0.5, 48.0), 1)
            temp = round(random.uniform(2.0, 38.0), 1)
            humidity = round(random.uniform(15.0, 90.0), 1)
            storage = random.choice(storage_methods)
            
            # Formulate logic for shelf life
            base_life = 72.0
            if food == 'Dairy':
                base_life = 36.0
            elif food == 'Cooked Meals':
                base_life = 24.0
            elif food == 'Bakery':
                base_life = 48.0
            elif food == 'Fruits':
                base_life = 96.0
                
            # Temp effect (higher temp lowers shelf life, especially for dairy/cooked)
            temp_factor = 1.0 - (temp - 4.0) / 40.0
            if food in ['Dairy', 'Cooked Meals'] and temp > 10.0:
                temp_factor *= 0.3
                
            # Storage effect
            storage_factor = 1.0
            if storage == 'Refrigerated':
                storage_factor = 1.8
            elif storage == 'Sealed Container':
                storage_factor = 1.2
                
            # Calculation
            remaining = base_life * temp_factor * storage_factor - hours_since_prep
            remaining = max(0.0, round(remaining, 1))
            
            writer.writerow([food, hours_since_prep, temp, humidity, storage, remaining])
    print(f"Saved {filepath}")

def generate_priority_csv(base_dir):
    print("Generating priority_data.csv...")
    filepath = os.path.join(base_dir, 'priority_data.csv')
    categories = ['Vegetables', 'Fruits', 'Cooked Meals', 'Bakery', 'Dairy']
    
    with open(filepath, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['quantity', 'remaining_shelf_life', 'nearby_beneficiaries', 'distance', 'food_category', 'priority'])
        
        for _ in range(1000):
            quantity = round(random.uniform(1.0, 100.0), 1)
            shelf_life = round(random.uniform(1.0, 72.0), 1)
            beneficiaries = random.randint(1, 15)
            distance = round(random.uniform(0.5, 20.0), 1)
            category = random.choice(categories)
            
            # Simple priority heuristic
            score = (quantity * 0.3) + (beneficiaries * 1.5) - (shelf_life * 0.8) - (distance * 0.4)
            
            # High priority if remaining shelf life is low but quantity is high
            if shelf_life <= 6.0:
                score += 15
                
            if score > 10:
                priority = 'High'
            elif score > -5:
                priority = 'Medium'
            else:
                priority = 'Low'
                
            writer.writerow([quantity, shelf_life, beneficiaries, distance, category, priority])
    print(f"Saved {filepath}")

def generate_ngo_csv(base_dir):
    print("Generating ngo_data.csv...")
    filepath = os.path.join(base_dir, 'ngo_data.csv')
    
    # We will recommend based on: distance, food requirement, capacity match
    with open(filepath, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['ngo_id', 'latitude', 'longitude', 'capacity', 'accepts_category', 'current_requests_count'])
        
        # Seed 10 stable dummy NGOs for model training
        for ngo_id in range(1, 11):
            lat = 40.7128 + random.uniform(-0.05, 0.05)
            lng = -74.0060 + random.uniform(-0.05, 0.05)
            cap = round(random.uniform(20.0, 200.0), 1)
            category = random.choice(['Vegetables', 'Fruits', 'Cooked Meals', 'Bakery', 'Dairy'])
            req_count = random.randint(1, 5)
            writer.writerow([ngo_id, lat, lng, cap, category, req_count])
    print(f"Saved {filepath}")

def generate_demand_csv(base_dir):
    print("Generating demand_data.csv...")
    filepath = os.path.join(base_dir, 'demand_data.csv')
    
    with open(filepath, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['day_of_week', 'month', 'prev_day_donation', 'is_weekend', 'event_nearby', 'demand_quantity'])
        
        for _ in range(500):
            day = random.randint(0, 6)
            month = random.randint(1, 12)
            prev_donation = round(random.uniform(10.0, 150.0), 1)
            is_weekend = 1 if day >= 5 else 0
            event = 1 if random.random() < 0.15 else 0
            
            # Predict demand
            demand = prev_donation * 0.9 + random.uniform(-10, 10)
            if is_weekend:
                demand += random.uniform(15, 35) # events/parties on weekend
            if event:
                demand += random.uniform(25, 60)
                
            demand = max(5.0, round(demand, 1))
            writer.writerow([day, month, prev_donation, is_weekend, event, demand])
    print(f"Saved {filepath}")

def generate_volunteer_csv(base_dir):
    print("Generating volunteer_data.csv...")
    filepath = os.path.join(base_dir, 'volunteer_data.csv')
    
    with open(filepath, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['distance_to_donor', 'volunteer_rating', 'vehicle_type_score', 'delivery_success_rate', 'suitability_score'])
        
        for _ in range(500):
            dist = round(random.uniform(0.1, 15.0), 1)
            rating = round(random.uniform(3.0, 5.0), 1)
            vehicle_score = random.choice([0.3, 0.6, 0.8, 1.0]) # Walking, Scooter, Car, Motorcycle
            success_rate = round(random.uniform(0.7, 1.0), 2)
            
            # Score
            score = (rating * 2.0) + (vehicle_score * 3.0) + (success_rate * 4.0) - (dist * 0.5)
            # Normalize to 0-100 scale
            score = max(0.0, min(100.0, round((score / 14.0) * 100, 1)))
            writer.writerow([dist, rating, vehicle_score, success_rate, score])
    print(f"Saved {filepath}")

def generate_fraud_csv(base_dir):
    print("Generating fraud_data.csv...")
    filepath = os.path.join(base_dir, 'fraud_data.csv')
    
    with open(filepath, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['quantity', 'hours_since_last_donation', 'failed_login_attempts', 'anomalous_score'])
        
        # 95% Normal data
        for _ in range(950):
            quantity = round(random.uniform(1.0, 50.0), 1)
            hours = round(random.uniform(12.0, 168.0), 1)
            failed_logins = random.randint(0, 1)
            writer.writerow([quantity, hours, failed_logins, 0])
            
        # 5% Anomaly data
        for _ in range(50):
            quantity = round(random.uniform(500.0, 2000.0), 1) # Way too much food
            hours = round(random.uniform(0.1, 1.0), 2) # donating every few mins
            failed_logins = random.randint(3, 10) # security issue
            writer.writerow([quantity, hours, failed_logins, 1])
    print(f"Saved {filepath}")

def main():
    base_dir = create_directory_structure()
    generate_synthetic_images(base_dir)
    generate_shelf_life_csv(base_dir)
    generate_priority_csv(base_dir)
    generate_ngo_csv(base_dir)
    generate_demand_csv(base_dir)
    generate_volunteer_csv(base_dir)
    generate_fraud_csv(base_dir)
    print("All synthetic datasets generated successfully.")

if __name__ == '__main__':
    main()
