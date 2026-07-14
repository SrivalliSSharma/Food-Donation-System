// Main JS client script for Smart Food Donation System

document.addEventListener('DOMContentLoaded', () => {
    // 1. Dark Mode / Light Mode Theme Toggle
    const themeToggleBtn = document.getElementById('theme-toggle');
    if (themeToggleBtn) {
        // Check local storage
        if (localStorage.getItem('theme') === 'light') {
            document.body.classList.add('light-theme');
            themeToggleBtn.innerHTML = '🌙 Dark Mode';
        }
        
        themeToggleBtn.addEventListener('click', () => {
            document.body.classList.toggle('light-theme');
            if (document.body.classList.contains('light-theme')) {
                localStorage.setItem('theme', 'light');
                themeToggleBtn.innerHTML = '🌙 Dark Mode';
            } else {
                localStorage.setItem('theme', 'dark');
                themeToggleBtn.innerHTML = '☀️ Light Mode';
            }
        });
    }

    // 2. Real-Time Shelf-Life Predictor Client Sliders
    const foodTypeSelect = document.getElementById('category');
    const prepTimeInput = document.getElementById('prep_time');
    const tempSlider = document.getElementById('temperature');
    const tempValueText = document.getElementById('temp_value');
    const humSlider = document.getElementById('humidity');
    const humValueText = document.getElementById('hum_value');
    const shelfLifePredictorOutput = document.getElementById('shelf_life_predict_output');

    if (tempSlider && humSlider) {
        const updateShelfLifeEstimate = () => {
            // Update text values
            if (tempValueText) tempValueText.innerText = tempSlider.value;
            if (humValueText) humValueText.innerText = humSlider.value;
            
            if (!foodTypeSelect || !prepTimeInput) return;
            const foodType = foodTypeSelect.value;
            const prepTimeVal = prepTimeInput.value;
            if (!prepTimeVal) return;
            
            // Calculate hours since prep
            const prepDate = new Date(prepTimeVal);
            const now = new Date();
            const hoursSincePrep = Math.max(0.1, (now - prepDate) / (1000 * 60 * 60));
            
            // Call API endpoint for online ML shelf life prediction
            fetch('/api/predict/shelf-life', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    food_type: foodType,
                    hours_since_prep: hoursSincePrep,
                    temperature: tempSlider.value,
                    humidity: humSlider.value,
                    storage_method: document.getElementById('storage_method')?.value || 'Room Temp'
                })
            })
            .then(res => res.json())
            .then(data => {
                if (data.shelf_life_remaining_hours !== undefined) {
                    if (shelfLifePredictorOutput) {
                        shelfLifePredictorOutput.innerText = `${data.shelf_life_remaining_hours} Hours`;
                    }
                }
            })
            .catch(err => console.log('Predict error:', err));
        };

        // Listen for change events on sliders
        tempSlider.addEventListener('input', updateShelfLifeEstimate);
        humSlider.addEventListener('input', updateShelfLifeEstimate);
        foodTypeSelect.addEventListener('change', updateShelfLifeEstimate);
        prepTimeInput.addEventListener('change', updateShelfLifeEstimate);
    }

    // 3. Floating Chatbot Logic
    const chatbotBubble = document.getElementById('chatbot-bubble');
    const chatbotWindow = document.getElementById('chatbot-window');
    const chatbotClose = document.getElementById('chatbot-close');
    const chatbotInput = document.getElementById('chatbot-input');
    const chatbotSend = document.getElementById('chatbot-send');
    const chatbotMessages = document.getElementById('chatbot-messages');

    if (chatbotBubble && chatbotWindow) {
        chatbotBubble.addEventListener('click', () => {
            chatbotWindow.style.display = chatbotWindow.style.display === 'flex' ? 'none' : 'flex';
        });
        
        if (chatbotClose) {
            chatbotClose.addEventListener('click', () => {
                chatbotWindow.style.display = 'none';
            });
        }
        
        const appendMessage = (text, sender) => {
            const msgDiv = document.createElement('div');
            msgDiv.className = `p-2 rounded mb-2 ${sender === 'user' ? 'bg-primary text-white text-end ms-auto' : 'bg-light text-dark text-start'}`;
            msgDiv.style.maxWidth = '80%';
            msgDiv.innerText = text;
            chatbotMessages.appendChild(msgDiv);
            chatbotMessages.scrollTop = chatbotMessages.scrollHeight;
        };
        
        const handleSend = () => {
            const text = chatbotInput.value.trim();
            if (!text) return;
            appendMessage(text, 'user');
            chatbotInput.value = '';
            
            // Call API
            fetch('/api/chatbot', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ message: text })
            })
            .then(res => res.json())
            .then(data => {
                appendMessage(data.response, 'bot');
            })
            .catch(() => {
                appendMessage("Sorry, I am facing connectivity issues.", 'bot');
            });
        };
        
        chatbotSend.addEventListener('click', handleSend);
        chatbotInput.addEventListener('keypress', (e) => {
            if (e.key === 'Enter') handleSend();
        });
    }
});

// 4. A* Grid Pathfinder Renderer
window.renderGridRoute = (gridSelector, routeDataJsonString) => {
    const container = document.querySelector(gridSelector);
    if (!container) return;
    
    let routeInfo;
    try {
        routeInfo = JSON.parse(routeDataJsonString);
    } catch(e) {
        console.error("Invalid route details JSON:", e);
        return;
    }
    
    container.innerHTML = '';
    const obstacles = new Set(routeInfo.obstacles.map(o => `${o[0]},${o[1]}`));
    const start = `${routeInfo.grid_start[0]},${routeInfo.grid_start[1]}`;
    const goal = `${routeInfo.grid_goal[0]},${routeInfo.grid_goal[1]}`;
    const path = new Set(routeInfo.grid_path.map(p => `${p[0]},${p[1]}`));
    
    for (let r = 0; r < 10; r++) {
        for (let c = 0; c < 10; c++) {
            const cell = document.createElement('div');
            cell.className = 'grid-cell';
            const coord = `${r},${c}`;
            
            if (coord === start) {
                cell.classList.add('start');
                cell.title = "Donor location";
            } else if (coord === goal) {
                cell.classList.add('goal');
                cell.title = "NGO location";
            } else if (path.has(coord)) {
                cell.classList.add('path');
            } else if (obstacles.has(coord)) {
                cell.classList.add('obstacle');
            }
            
            container.appendChild(cell);
        }
    }
};
