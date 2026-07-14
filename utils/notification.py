import os
import json
import sys

# Adjust path to import config
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from config import Config

def send_email_alert(recipient_email, subject, body):
    """Simulates sending an email by writing to log files and print outputs."""
    log_message = f"[EMAIL ALERT] To: {recipient_email}\nSubject: {subject}\nBody: {body}\n{'-'*50}\n"
    print(log_message)
    
    # Save to a text notification log
    log_dir = os.path.join(Config.BASE_DIR, 'reports')
    os.makedirs(log_dir, exist_ok=True)
    with open(os.path.join(log_dir, 'notifications_sent.log'), 'a') as f:
        f.write(log_message)
    return True

def send_sms_alert(phone_number, message):
    """Simulates sending an SMS message to a mobile number."""
    log_message = f"[SMS ALERT] To: {phone_number}\nMessage: {message}\n{'-'*50}\n"
    print(log_message)
    
    # Save to log
    log_dir = os.path.join(Config.BASE_DIR, 'reports')
    os.makedirs(log_dir, exist_ok=True)
    with open(os.path.join(log_dir, 'notifications_sent.log'), 'a') as f:
        f.write(log_message)
        
    # Placeholder for SMS API gateway call
    try:
        # payload = {"to": phone_number, "message": message}
        # requests.post(Config.SMS_API_URL, json=payload, timeout=2)
        pass
    except Exception:
        pass # Silently fail since the endpoint is a mock placeholder
        
    return True

def trigger_stale_warning(donation_id, food_name, recipient_email, phone_number):
    """Triggers an alert for donation items flagged as stale or requiring immediate delivery."""
    subject = f"Urgent: Food Donation Action Required - {food_name}"
    body = f"Hello, donation #{donation_id} for '{food_name}' has been flagged as 'Slightly Stale' by our AI quality inspection system. Please expedite delivery to the assigned shelter to prevent food waste."
    
    send_email_alert(recipient_email, subject, body)
    if phone_number:
        send_sms_alert(phone_number, f"URGENT: Food donation '{food_name}' is nearing expiry. Please coordinate pickup immediately.")
