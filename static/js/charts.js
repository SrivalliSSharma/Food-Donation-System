// Charting engine for Smart Food Donation Dashboard Analytics

document.addEventListener('DOMContentLoaded', () => {
    const categoryChartEl = document.getElementById('categoryDistributionChart');
    const demandForecastChartEl = document.getElementById('demandForecastChart');
    
    if (categoryChartEl || demandForecastChartEl) {
        // Fetch data from API
        fetch('/api/analytics/weekly-trend')
            .then(res => res.json())
            .then(data => {
                const categories = Object.keys(data.trend);
                const quantities = Object.values(data.trend);
                
                // 1. Food Category Doughnut Chart
                if (categoryChartEl && categories.length > 0) {
                    new Chart(categoryChartEl, {
                        type: 'doughnut',
                        data: {
                            labels: categories,
                            datasets: [{
                                data: quantities,
                                backgroundColor: [
                                    '#3B82F6', // Blue
                                    '#10B981', // Green
                                    '#F59E0B', // Amber
                                    '#EF4444', // Red
                                    '#8B5CF6'  // Purple
                                ],
                                borderWidth: 0
                            }]
                        },
                        options: {
                            responsive: true,
                            plugins: {
                                legend: {
                                    position: 'bottom',
                                    labels: {
                                        color: getComputedStyle(document.body).getPropertyValue('--text-primary') || '#ffffff'
                                    }
                                }
                            }
                        }
                    });
                }
                
                // 2. Daily demand chart
                if (demandForecastChartEl) {
                    const predictedDemand = data.next_day_predicted_demand_kg;
                    const historicalAvg = quantities.reduce((a, b) => a + b, 0) / (quantities.length || 1);
                    
                    new Chart(demandForecastChartEl, {
                        type: 'bar',
                        data: {
                            labels: ['Historical Daily Avg', 'AI Predicted Demand'],
                            datasets: [{
                                label: 'Quantity (kg)',
                                data: [historicalAvg || 15.5, predictedDemand],
                                backgroundColor: ['#8B5CF6', '#10B981'],
                                borderRadius: 8
                            }]
                        },
                        options: {
                            responsive: true,
                            scales: {
                                y: {
                                    beginAtZero: true,
                                    grid: {
                                        color: 'rgba(255, 255, 255, 0.05)'
                                    },
                                    ticks: {
                                        color: '#94A3B8'
                                    }
                                },
                                x: {
                                    grid: {
                                        display: false
                                    },
                                    ticks: {
                                        color: '#94A3B8'
                                    }
                                }
                            },
                            plugins: {
                                legend: {
                                    display: false
                                }
                            }
                        }
                    });
                }
            })
            .catch(err => console.error("Error loading charts data:", err));
    }
});
