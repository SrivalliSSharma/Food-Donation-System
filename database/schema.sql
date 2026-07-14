-- Schema for Smart Food Donation Management System

DROP TABLE IF EXISTS logs;
DROP TABLE IF EXISTS feedback;
DROP TABLE IF EXISTS deliveries;
DROP TABLE IF EXISTS volunteers;
DROP TABLE IF EXISTS ngos;
DROP TABLE IF EXISTS donations;
DROP TABLE IF EXISTS users;
DROP TABLE IF EXISTS reports;

-- Users table
CREATE TABLE users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('donor', 'ngo', 'volunteer', 'admin')),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Donations table
CREATE TABLE donations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    donor_id INTEGER NOT NULL,
    food_name TEXT NOT NULL,
    category TEXT NOT NULL,
    quantity REAL NOT NULL, -- in kg
    prep_time TIMESTAMP NOT NULL,
    storage_temp REAL NOT NULL, -- in Celsius
    humidity REAL NOT NULL, -- in %
    storage_method TEXT NOT NULL,
    shelf_life_hours REAL,
    priority TEXT, -- Low, Medium, High
    status TEXT DEFAULT 'Pending' CHECK(status IN ('Pending', 'Accepted', 'In Transit', 'Delivered')),
    image_path TEXT,
    freshness_prediction TEXT, -- Fresh, Slightly Stale, Unsafe
    freshness_confidence REAL,
    fraud_flag INTEGER DEFAULT 0, -- 0 = safe, 1 = anomalous
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(donor_id) REFERENCES users(id)
);

-- NGOs table
CREATE TABLE ngos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER UNIQUE NOT NULL,
    name TEXT NOT NULL,
    contact TEXT NOT NULL,
    address TEXT NOT NULL,
    latitude REAL NOT NULL,
    longitude REAL NOT NULL,
    capacity REAL NOT NULL, -- max capacity in kg
    current_requests TEXT, -- food type requests
    FOREIGN KEY(user_id) REFERENCES users(id)
);

-- Volunteers table
CREATE TABLE volunteers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER UNIQUE NOT NULL,
    name TEXT NOT NULL,
    contact TEXT NOT NULL,
    vehicle_type TEXT NOT NULL,
    availability TEXT DEFAULT 'Available' CHECK(availability IN ('Available', 'Busy')),
    current_lat REAL NOT NULL,
    current_lng REAL NOT NULL,
    rating REAL DEFAULT 5.0,
    delivery_success_rate REAL DEFAULT 1.0, -- percentage
    FOREIGN KEY(user_id) REFERENCES users(id)
);

-- Deliveries table
CREATE TABLE deliveries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    donation_id INTEGER NOT NULL,
    ngo_id INTEGER NOT NULL,
    volunteer_id INTEGER,
    route_details TEXT, -- JSON representation of path/directions
    status TEXT DEFAULT 'Assigned' CHECK(status IN ('Assigned', 'In Transit', 'Completed')),
    qr_code_data TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(donation_id) REFERENCES donations(id),
    FOREIGN KEY(ngo_id) REFERENCES ngos(id),
    FOREIGN KEY(volunteer_id) REFERENCES volunteers(id)
);

-- Feedback table
CREATE TABLE feedback (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    delivery_id INTEGER NOT NULL,
    sender_role TEXT NOT NULL CHECK(sender_role IN ('donor', 'ngo', 'volunteer')),
    rating INTEGER NOT NULL,
    comment TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(delivery_id) REFERENCES deliveries(id)
);

-- Reports table
CREATE TABLE reports (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    type TEXT NOT NULL, -- donation, ngo, volunteer, prediction
    file_path TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Logs table
CREATE TABLE logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    level TEXT NOT NULL,
    message TEXT NOT NULL,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
