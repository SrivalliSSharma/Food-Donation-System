# AI-Powered Smart Food Donation Management System

An intelligent, production-ready full-stack web application designed to connect Food Donors (restaurants, hotels, events, individuals) with NGOs, shelters, orphanages, old age homes, and volunteers. The system integrates 8 different artificial intelligence and machine learning components to predict food spoilage, calculate remaining shelf life, auto-match beneficiaries, and optimize logistics.

---

## 🌟 Key Features

### 1. 🧠 Machine Learning & AI Features
* **Food Freshness Classification (Image CNN / RF Fallback)**: Upload an image of food and classify it into `Fresh`, `Slightly Stale`, or `Unsafe` with confidence scores.
* **Remaining Shelf-Life Estimation**: Regresses the remaining safe hours of food before spoilage using Random Forest regression based on preparation time, temperature, humidity, and category.
* **Donation Priority Classifier**: Predicts urgency levels (`High`, `Medium`, `Low`) based on food weights, nearby recipients count, distance, and decay speeds.
* **KNN NGO Matching**: K-Nearest Neighbors matches donation locations and category requirements with local NGO shelter capacities.
* **Food Demand Forecasting**: Estimates upcoming donor needs using linear regression on historical averages, weekend flags, and calendar event spikes.
* **Volunteer Match Scoring**: Evaluates suitability scores of available couriers based on distance, ratings, vehicle speeds, and completion rates.
* **Isolation Forest Fraud Detection**: Flags anomalous or suspicious donations (impossible quantities, repeat login failures, flood spams).

### 2. 🚛 Logistics & Operations
* **A\* / Dijkstra Routing**: Runs grid pathfinder algorithms to plot optimal delivery paths around city streets, traffic congestions, and building obstacles.
* **QR Handshake verification**: Generates unique encrypted QR-code tokens for donors and volunteers to scan at handover points.
* **Carbon Calculator**: Quantifies ecological footprint offsets (saving 1 kg of food reduces approximately 2.5 kg of CO2 emissions).
* **Automated PDF Reports**: Exports admin dashboards audits, predictions metrics, volunteer logs, and NGO listings.
* **AI FAQ Chatbot**: Floating virtual assistant handles platform guides and donation terms.

---

## 📂 Project Structure

```
AI-Food-Donation-System/
├── app.py                     # Main Flask server engine
├── train.py                   # Model training script (all 7 ML models)
├── predict.py                 # Core ML prediction and inference module
├── config.py                  # Environment config paths and settings
├── requirements.txt           # Python dependency specifications
├── README.md                  # Project instructions
├── LICENSE                    # MIT License
├── .gitignore                 # Version control exclusions
│
├── models/                    # Trained model output directory
│   ├── freshness_rf.joblib
│   ├── shelf_life_rf.joblib
│   └── ...
│
├── datasets/                  # Datasets and synthetic data generator
│   └── generate_synthetic_data.py
│
├── database/                  # Schema definition and initialization
│   ├── schema.sql
│   └── init_db.py
│
├── templates/                 # Glassmorphic HTML templates
│   ├── base.html
│   ├── index.html
│   ├── login.html
│   ├── register.html
│   ├── donor_dashboard.html
│   ├── donor_add.html
│   ├── donor_history.html
│   ├── ngo_dashboard.html
│   ├── volunteer_dashboard.html
│   ├── admin_dashboard.html
│   └── error.html
│
├── static/                    # Frontend styling and scripts
│   ├── css/
│   │   └── style.css
│   └── js/
│       ├── main.js
│       └── charts.js
│
├── utils/                     # Services and helper scripts
│   ├── db.py
│   ├── routing.py
│   ├── notification.py
│   ├── pdf_generator.py
│   └── chatbot_helper.py
│
├── routes/                    # Modular Flask blueprints
│   ├── auth.py
│   ├── donor.py
│   ├── ngo.py
│   ├── volunteer.py
│   ├── admin.py
│   └── api.py
│
├── uploads/                   # Uploaded image directory
└── reports/                   # Generated reports and graphs logs
```

---

## ⚙️ Installation & Setup

### 1. Clone & Set Up Directory
Open your terminal inside the project directory:

```bash
# Create a virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
.\venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```
*(Note: TensorFlow is optional; the system will automatically fall back to robust scikit-learn random forests for image models if it is not supported in your environment.)*

### 3. Generate Datasets and Seed Database
Run the pipeline setup scripts:

```bash
# Generate synthetic datasets & images
python datasets/generate_synthetic_data.py

# Initialize SQLite database and seed profiles
python database/init_db.py
```

### 4. Train AI Models
```bash
python train.py
```
This will compile all models into the `/models` directory and generate analytics graphs in the `/reports` folder.

### 5. Verify the Installation
Run the automated verification suite:
```bash
python verify_system.py
```

---

## 🚀 Running Locally

Launch the Flask development server:
```bash
python app.py
```
Open your browser and navigate to `http://127.0.0.1:5000`.

### Seed Accounts (for testing dashboards):
* **Admin**: Username `admin` / Password `admin123`
* **Donor**: Username `hotel_palace` / Password `donor123`
* **NGO**: Username `ngo_hope` / Password `ngo123`
* **Volunteer**: Username `john_doe` / Password `vol123`

---

## 📄 License
This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
