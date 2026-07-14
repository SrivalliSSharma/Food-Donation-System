import re

# Simple FAQ database for the chatbot
FAQ_RESPONSES = [
    (r'(?:hi|hello|hey|greetings)', 
     "Hello! I am your AI Food Donation assistant. How can I help you save food and reduce hunger today?"),
     
    (r'how (?:does this work|to donate|can i donate)', 
     "To donate, register as a 'Donor', head to your Dashboard, click 'Add Donation', and enter the food details. You can upload an image of the food to run our AI freshness analysis!"),
     
    (r'(?:freshness|cnn|quality|safe|spoilage)', 
     "We use a TensorFlow CNN (Convolutional Neural Network) to analyze food images and classify them into Fresh, Slightly Stale, or Unsafe. We also run Random Forest regression to predict remaining shelf life based on temperature and storage conditions!"),
     
    (r'(?:ngo|shelter|orphanage|matching)', 
     "Our system automatically matches donations with the nearest eligible NGO using a K-Nearest Neighbors (KNN) model. It takes into account location, required food categories, and the NGO's storage capacity."),
     
    (r'(?:volunteer|delivery|driver|pick up)', 
     "Volunteers can view active donations on their dashboard, accept deliveries, and see optimized route paths (calculated using A* and Dijkstra pathfinding) to transport the food quickly and safely."),
     
    (r'(?:priority|urgency)', 
     "Donations are categorized as High, Medium, or Low priority based on the food's remaining shelf life, quantity, and beneficiaries count. High-priority items are marked for immediate volunteer pickup."),
     
    (r'(?:fraud|suspicious|duplicate|isolation forest)', 
     "Our AI runs an Isolation Forest model to detect suspicious entries. For example, duplicate donations, extreme quantities, or unusual login frequencies will flag the item for administrator review."),
     
    (r'(?:carbon|footprint|emissions|environment)', 
     "Every kilogram of food saved prevents approximately 2.5 kg of CO2 emissions. Your donor dashboard will track your carbon footprint reduction dynamically!"),
     
    (r'(?:thank you|thanks)', 
     "You are very welcome! Thank you for being a part of this mission to end food waste and support families in need.")
]

def get_chatbot_response(user_message):
    """Processes user input message and returns matching FAQ response."""
    user_message = user_message.lower().strip()
    
    for pattern, response in FAQ_RESPONSES:
        if re.search(pattern, user_message):
            return response
            
    # Default fallback response
    return "I'm not sure I understand that. You can ask me about: 'how to donate', 'food freshness model', 'NGO recommendations', 'carbon footprint', or 'volunteer delivery routes'."
