import os
import sys
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend for server environments
import matplotlib.pyplot as plt
import joblib
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier, IsolationForest
from sklearn.linear_model import LinearRegression
from sklearn.neighbors import KNeighborsClassifier
from sklearn.metrics import (accuracy_score, precision_score, recall_score, f1_score, 
                             confusion_matrix, mean_squared_error, r2_score)

import cv2
from PIL import Image

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__))))
from config import Config

# Try to import TensorFlow for CNN
HAS_TENSORFLOW = False
try:
    import tensorflow as tf
    from tensorflow.keras.models import Sequential
    from tensorflow.keras.layers import Conv2D, MaxPooling2D, Flatten, Dense, Dropout
    from tensorflow.keras.preprocessing.image import ImageDataGenerator
    HAS_TENSORFLOW = True
except ImportError:
    print("[WARNING] TensorFlow/Keras is not installed or supported on this system. Falling back to scikit-learn Random Forest for image freshness classification.")

def load_images_for_sklearn(data_dir, size=(32, 32)):
    """Helper to load image files and flatten them for scikit-learn models."""
    X = []
    y = []
    classes = ['fresh', 'stale', 'unsafe']
    
    for class_idx, class_name in enumerate(classes):
        class_path = os.path.join(data_dir, class_name)
        if not os.path.exists(class_path):
            continue
        for filename in os.listdir(class_path):
            img_path = os.path.join(class_path, filename)
            try:
                img = cv2.imread(img_path)
                if img is None:
                    continue
                img_resized = cv2.resize(img, size)
                # Flatten the image to 1D vector (32*32*3 = 3072 features)
                X.append(img_resized.flatten())
                y.append(class_name)
            except Exception as e:
                print(f"Error loading image {img_path}: {e}")
                
    return np.array(X), np.array(y)

def train_freshness_model():
    base_dir = os.path.join(Config.BASE_DIR, 'datasets', 'images')
    train_dir = os.path.join(base_dir, 'train')
    val_dir = os.path.join(base_dir, 'val')
    
    if not os.path.exists(train_dir):
        print("Dataset images not found. Please run the dataset generator first.")
        return
        
    if HAS_TENSORFLOW:
        print("\n--- Training Food Freshness CNN Model (TensorFlow) ---")
        train_datagen = ImageDataGenerator(
            rescale=1./255,
            rotation_range=20,
            width_shift_range=0.1,
            height_shift_range=0.1,
            shear_range=0.1,
            zoom_range=0.1,
            horizontal_flip=True,
            fill_mode='nearest'
        )
        val_datagen = ImageDataGenerator(rescale=1./255)
        
        train_generator = train_datagen.flow_from_directory(
            train_dir,
            target_size=(64, 64),
            batch_size=16,
            class_mode='categorical'
        )
        val_generator = val_datagen.flow_from_directory(
            val_dir,
            target_size=(64, 64),
            batch_size=16,
            class_mode='categorical'
        )
        
        model = Sequential([
            Conv2D(32, (3, 3), activation='relu', input_shape=(64, 64, 3)),
            MaxPooling2D(2, 2),
            Conv2D(64, (3, 3), activation='relu'),
            MaxPooling2D(2, 2),
            Flatten(),
            Dense(128, activation='relu'),
            Dropout(0.5),
            Dense(3, activation='softmax')
        ])
        
        model.compile(optimizer='adam', loss='categorical_crossentropy', metrics=['accuracy'])
        
        history = model.fit(
            train_generator,
            epochs=5,
            validation_data=val_generator
        )
        
        model_path = os.path.join(Config.MODELS_DIR, 'freshness_cnn.keras')
        model.save(model_path)
        print(f"Freshness CNN saved to {model_path}")
        
        plt.figure(figsize=(10, 4))
        plt.subplot(1, 2, 1)
        plt.plot(history.history['accuracy'], label='Train Acc')
        plt.plot(history.history['val_accuracy'], label='Val Acc')
        plt.title('CNN Accuracy')
        plt.legend()
        plt.subplot(1, 2, 2)
        plt.plot(history.history['loss'], label='Train Loss')
        plt.plot(history.history['val_loss'], label='Val Loss')
        plt.title('CNN Loss')
        plt.legend()
        plt.savefig(os.path.join(Config.BASE_DIR, 'reports', 'cnn_training_performance.png'))
        plt.close()
    else:
        print("\n--- Training Food Freshness RF Model (scikit-learn fallback) ---")
        X_train, y_train = load_images_for_sklearn(train_dir)
        X_val, y_val = load_images_for_sklearn(val_dir)
        
        if len(X_train) == 0:
            print("No training images loaded.")
            return
            
        model = RandomForestClassifier(n_estimators=100, random_state=42)
        model.fit(X_train, y_train)
        
        preds = model.predict(X_val)
        acc = accuracy_score(y_val, preds)
        print(f"Random Forest Image Classifier validation accuracy: {acc:.4f}")
        
        # Save model
        model_path = os.path.join(Config.MODELS_DIR, 'freshness_rf.joblib')
        joblib.dump(model, model_path)
        print(f"Freshness RF saved to {model_path}")
        
        # Generate and save a simple feature importance plot
        plt.figure(figsize=(6, 4))
        plt.bar(range(10), model.feature_importances_[:10])
        plt.title('RF Image Classifier Top 10 Pixels Feature Importance')
        plt.xlabel('Feature Index')
        plt.ylabel('Importance')
        plt.savefig(os.path.join(Config.BASE_DIR, 'reports', 'cnn_training_performance.png'))
        plt.close()

def train_shelf_life_regressor():
    print("\n--- Training Shelf-Life Regressor Model ---")
    data_path = os.path.join(Config.BASE_DIR, 'datasets', 'shelf_life_data.csv')
    if not os.path.exists(data_path):
        print("Shelf life data not found.")
        return
        
    df = pd.read_csv(data_path)
    X = df[['food_type', 'hours_since_prep', 'temperature', 'humidity', 'storage_method']]
    y = df['shelf_life_remaining']
    
    categorical_features = ['food_type', 'storage_method']
    numeric_features = ['hours_since_prep', 'temperature', 'humidity']
    
    preprocessor = ColumnTransformer(
        transformers=[
            ('cat', OneHotEncoder(handle_unknown='ignore'), categorical_features),
            ('num', StandardScaler(), numeric_features)
        ])
        
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    X_train_processed = preprocessor.fit_transform(X_train)
    X_test_processed = preprocessor.transform(X_test)
    
    model = RandomForestRegressor(n_estimators=50, random_state=42)
    model.fit(X_train_processed, y_train)
    
    preds = model.predict(X_test_processed)
    mse = mean_squared_error(y_test, preds)
    r2 = r2_score(y_test, preds)
    print(f"Shelf life Regressor MSE: {mse:.4f}, R2 Score: {r2:.4f}")
    
    bundle = {'preprocessor': preprocessor, 'model': model}
    joblib.dump(bundle, os.path.join(Config.MODELS_DIR, 'shelf_life_rf.joblib'))
    
    plt.figure(figsize=(6, 6))
    plt.scatter(y_test, preds, alpha=0.5, color='orange')
    plt.plot([y_test.min(), y_test.max()], [y_test.min(), y_test.max()], 'k--', lw=2)
    plt.xlabel('Measured Remaining Hours')
    plt.ylabel('Predicted Remaining Hours')
    plt.title('Shelf-Life Regressor: True vs Predicted')
    plt.savefig(os.path.join(Config.BASE_DIR, 'reports', 'shelf_life_regression.png'))
    plt.close()

def train_priority_classifier():
    print("\n--- Training Donation Priority Classifier ---")
    data_path = os.path.join(Config.BASE_DIR, 'datasets', 'priority_data.csv')
    if not os.path.exists(data_path):
        return
        
    df = pd.read_csv(data_path)
    X = df[['quantity', 'remaining_shelf_life', 'nearby_beneficiaries', 'distance', 'food_category']]
    y = df['priority']
    
    categorical_features = ['food_category']
    numeric_features = ['quantity', 'remaining_shelf_life', 'nearby_beneficiaries', 'distance']
    
    preprocessor = ColumnTransformer(
        transformers=[
            ('cat', OneHotEncoder(handle_unknown='ignore'), categorical_features),
            ('num', StandardScaler(), numeric_features)
        ])
        
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    X_train_processed = preprocessor.fit_transform(X_train)
    X_test_processed = preprocessor.transform(X_test)
    
    model = RandomForestClassifier(n_estimators=50, random_state=42)
    model.fit(X_train_processed, y_train)
    
    preds = model.predict(X_test_processed)
    acc = accuracy_score(y_test, preds)
    print(f"Priority Classifier Accuracy: {acc:.4f}")
    
    # Confusion Matrix
    cm = confusion_matrix(y_test, preds, labels=['Low', 'Medium', 'High'])
    plt.figure(figsize=(6, 5))
    plt.imshow(cm, interpolation='nearest', cmap=plt.cm.Blues)
    plt.title('Priority Confusion Matrix')
    plt.colorbar()
    plt.ylabel('True Priority')
    plt.xlabel('Predicted Priority')
    plt.savefig(os.path.join(Config.BASE_DIR, 'reports', 'priority_confusion_matrix.png'))
    plt.close()
    
    bundle = {'preprocessor': preprocessor, 'model': model}
    joblib.dump(bundle, os.path.join(Config.MODELS_DIR, 'priority_rf.joblib'))

def train_ngo_recommender():
    print("\n--- Training NGO KNN Recommender Model ---")
    data_path = os.path.join(Config.BASE_DIR, 'datasets', 'ngo_data.csv')
    if not os.path.exists(data_path):
        return
    df = pd.read_csv(data_path)
    X = df[['latitude', 'longitude', 'capacity']]
    y = df['ngo_id']
    
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    
    knn = KNeighborsClassifier(n_neighbors=2)
    knn.fit(X_scaled, y)
    
    bundle = {'scaler': scaler, 'model': knn, 'ngos_data': df.to_dict('records')}
    joblib.dump(bundle, os.path.join(Config.MODELS_DIR, 'ngo_knn.joblib'))

def train_demand_forecaster():
    print("\n--- Training Food Demand Forecast Model ---")
    data_path = os.path.join(Config.BASE_DIR, 'datasets', 'demand_data.csv')
    if not os.path.exists(data_path):
        return
    df = pd.read_csv(data_path)
    X = df[['day_of_week', 'month', 'prev_day_donation', 'is_weekend', 'event_nearby']]
    y = df['demand_quantity']
    
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    model = LinearRegression()
    model.fit(X_train, y_train)
    
    preds = model.predict(X_test)
    print(f"Demand Forecaster MSE: {mean_squared_error(y_test, preds):.4f}")
    
    joblib.dump({'model': model}, os.path.join(Config.MODELS_DIR, 'demand_lr.joblib'))
    
    plt.figure(figsize=(8, 4))
    plt.plot(y_test.values[:40], label='Actual')
    plt.plot(preds[:40], label='Predicted', linestyle='--')
    plt.title('Daily Demand Forecast')
    plt.legend()
    plt.savefig(os.path.join(Config.BASE_DIR, 'reports', 'demand_forecasting.png'))
    plt.close()

def train_fraud_detector():
    print("\n--- Training Fraud Detector (Isolation Forest) ---")
    data_path = os.path.join(Config.BASE_DIR, 'datasets', 'fraud_data.csv')
    if not os.path.exists(data_path):
        return
    df = pd.read_csv(data_path)
    X = df[['quantity', 'hours_since_last_donation', 'failed_login_attempts']]
    
    model = IsolationForest(contamination=0.05, random_state=42)
    model.fit(X)
    
    joblib.dump(model, os.path.join(Config.MODELS_DIR, 'fraud_detector.joblib'))

def train_volunteer_recommender():
    print("\n--- Training Volunteer Recommender ---")
    data_path = os.path.join(Config.BASE_DIR, 'datasets', 'volunteer_data.csv')
    if not os.path.exists(data_path):
        return
    df = pd.read_csv(data_path)
    X = df[['distance_to_donor', 'volunteer_rating', 'vehicle_type_score', 'delivery_success_rate']]
    y = df['suitability_score']
    
    model = RandomForestRegressor(n_estimators=50, random_state=42)
    model.fit(X, y)
    
    joblib.dump({'model': model}, os.path.join(Config.MODELS_DIR, 'volunteer_rf.joblib'))

def main():
    os.makedirs(Config.MODELS_DIR, exist_ok=True)
    os.makedirs(os.path.join(Config.BASE_DIR, 'reports'), exist_ok=True)
    
    train_freshness_model()
    train_shelf_life_regressor()
    train_priority_classifier()
    train_ngo_recommender()
    train_demand_forecaster()
    train_fraud_detector()
    train_volunteer_recommender()
    
    print("\n==============================================")
    print("All Smart Food Donation System models trained successfully!")
    print("==============================================")

if __name__ == '__main__':
    main()
