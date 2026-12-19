fetch('/bls/chart-data')
    .then(response => response.json())
    .then(datasets => {
        const ctx = document.getElementById('blsMedianIncomeChart').getContext('2d');
        new Chart(ctx, {
            type: 'line',
            data: {
                datasets: datasets.map(dataset => ({
                    ...dataset,
                    radius: 6 
                }))
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    title: {
                        display: true, 
                        text: 'Median Income by Demographic Age',
                        color: '#22262a',
                        font: {size: 18, family: 'Inter'}
                    },
                    legend: {
                        display: true,
                        position: 'top',
                        labels: {
                            font: {size: 13, family: 'Inter'},
                            color: '#22262a',
                            boxWidth: 20,
                            boxHeight: 10,
                            padding: 20,
                            usePointStyle: true, 
                            pointStyle: 'circle' 
                        }
                    },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                const datasetLabel = context.dataset.label || '';
                                const value = context.raw;
                                const xValue = value.x;
                                const yValue = Math.round(value.y);
                                const formattedYValue = '$' + yValue.toLocaleString()
                                return [
                                    `${datasetLabel}`,
                                    `Year: ${xValue}`, 
                                    `Median Income: ${formattedYValue}`
                                ];
                            }
                        }
                    }
                },
                layout: {
                    padding: 0
                },
                scales: {
                    x: {
                        type: 'category',
                        grid: {
                            color: '#e3dfd6', 
                            lineWidth: 0.5,
                        },
                        position: 'bottom', 
                        title: {
                            display: true, 
                            text: 'Year',
                            color: '#22262a',
                            font: {size: 15, family: 'Inter'}, 
                            padding: {top: 15} 
                        },
                        ticks: {
                            color: '#22262a', 
                            font: {size: 13, family: 'Inter'},
                            padding: 10
                        }
                    },
                    y: {
                        title: {
                            display: true, 
                            text: 'Median Income',
                            color: '#22262a',
                            font: {size: 15, family: 'Inter'},
                            padding: {bottom: 15}
                        },
                        grid: {
                            color: '#e3dfd6',
                            lineWidth: 0.5,
                        },
                        ticks: {
                            color: '#22262a',
                            font: {size: 13, family: 'Inter'}, 
                            padding: 10,
                            callback: function(value, index, values) {
                                return '$' + value.toLocaleString();
                            }
                        }
                    }
                }
            }
        });
    })
    .catch(error => console.error('Error fetching chart data:', error));
