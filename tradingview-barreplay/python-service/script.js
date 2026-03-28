// Enhanced TradingView Bar Replay with Python API Integration
class EnhancedBarReplayService {
    constructor() {
        this.chart = null;
        this.data = [];
        this.currentIndex = 0;
        this.isPlaying = false;
        this.speed = 1;
        this.animationFrameId = null;
        this.lastUpdateTime = 0;
        this.currentSymbol = 'BTC/USD';
        this.apiBaseUrl = 'http://localhost:5000/api';
        
        this.init();
    }

    async init() {
        await this.loadSymbols();
        await this.loadInitialData();
        this.setupChart();
        this.setupEventListeners();
        this.updateDataPanel(0);
    }

    async loadSymbols() {
        try {
            const response = await fetch(`${this.apiBaseUrl}/symbols`);
            const data = await response.json();
            
            if (data.symbols && data.symbols.length > 0) {
                this.currentSymbol = data.symbols[0];
                this.updateSymbolSelector(data.symbols);
            }
        } catch (error) {
            console.log('Using local test data');
            this.generateTestData();
        }
    }

    updateSymbolSelector(symbols) {
        const selector = document.getElementById('symbol-selector');
        if (selector) {
            selector.innerHTML = '';
            symbols.forEach(symbol => {
                const option = document.createElement('option');
                option.value = symbol;
                option.textContent = symbol;
                selector.appendChild(option);
            });
            selector.value = this.currentSymbol;
        }
    }

    async loadInitialData() {
        try {
            const response = await fetch(`${this.apiBaseUrl}/data/${this.currentSymbol}?limit=1000`);
            const data = await response.json();
            
            if (data.data && data.data.length > 0) {
                this.data = data.data.map(bar => ({
                    time: new Date(bar.timestamp),
                    open: bar.open,
                    high: bar.high,
                    low: bar.low,
                    close: bar.close,
                    volume: bar.volume
                }));
            } else {
                throw new Error('No data received');
            }
        } catch (error) {
            console.log('Loading test data:', error);
            this.generateTestData();
        }
    }

    generateTestData() {
        // Generate 1000 bars of test data
        const basePrice = 50000;
        let currentPrice = basePrice;
        
        for (let i = 0; i < 1000; i++) {
            const time = new Date(Date.now() - (1000 - i) * 60000); // 1 minute intervals
            const volatility = 0.02; // 2% volatility
            const change = (Math.random() - 0.5) * 2 * volatility * currentPrice;
            currentPrice += change;
            
            // Ensure price doesn't go negative
            if (currentPrice < 0) currentPrice = basePrice;
            
            const open = currentPrice;
            const close = currentPrice + (Math.random() - 0.5) * 100;
            const high = Math.max(open, close) + Math.random() * 200;
            const low = Math.min(open, close) - Math.random() * 200;
            const volume = Math.floor(Math.random() * 1000) + 100;
            
            this.data.push({
                time: time,
                open: open,
                high: high,
                low: low,
                close: close,
                volume: volume
            });
        }
    }

    setupChart() {
        const ctx = document.getElementById('price-chart').getContext('2d');
        
        this.chart = new Chart(ctx, {
            type: 'candlestick',
            data: {
                datasets: [{
                    label: 'Price',
                    data: this.data.slice(0, 100), // Show first 100 bars initially
                    borderColor: 'rgba(46, 204, 113, 1)',
                    borderWidth: 1,
                    borderSkipped: false,
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                animation: false,
                interaction: {
                    mode: 'index',
                    intersect: false,
                },
                plugins: {
                    legend: {
                        display: false
                    },
                    tooltip: {
                        mode: 'index',
                        intersect: false,
                        callbacks: {
                            title: function(context) {
                                return new Date(context[0].parsed.x).toLocaleString();
                            },
                            label: function(context) {
                                const data = context.raw;
                                return [
                                    `Open: $${data.o.toFixed(2)}`,
                                    `High: $${data.h.toFixed(2)}`,
                                    `Low: $${data.l.toFixed(2)}`,
                                    `Close: $${data.c.toFixed(2)}`,
                                    `Volume: ${data.v}`
                                ];
                            }
                        }
                    }
                },
                scales: {
                    x: {
                        type: 'time',
                        time: {
                            unit: 'minute',
                            displayFormats: {
                                minute: 'HH:mm'
                            }
                        },
                        grid: {
                            color: 'rgba(255, 255, 255, 0.1)'
                        },
                        ticks: {
                            color: '#888888'
                        }
                    },
                    y: {
                        position: 'right',
                        grid: {
                            color: 'rgba(255, 255, 255, 0.1)'
                        },
                        ticks: {
                            color: '#888888',
                            callback: function(value) {
                                return '$' + value.toLocaleString();
                            }
                        }
                    }
                }
            }
        });
    }

    setupEventListeners() {
        // Control buttons
        document.getElementById('play-btn').addEventListener('click', () => this.play());
        document.getElementById('pause-btn').addEventListener('click', () => this.pause());
        document.getElementById('reset-btn').addEventListener('click', () => this.reset());
        
        // Speed controls
        document.getElementById('speed-up-btn').addEventListener('click', () => this.changeSpeed(1));
        document.getElementById('speed-down-btn').addEventListener('click', () => this.changeSpeed(-1));
        
        // Symbol selector
        const symbolSelector = document.getElementById('symbol-selector');
        if (symbolSelector) {
            symbolSelector.addEventListener('change', (e) => this.changeSymbol(e.target.value));
        }
        
        // Timeline slider
        const slider = document.getElementById('timeline-slider');
        slider.max = this.data.length - 1;
        slider.addEventListener('input', (e) => {
            this.pause();
            this.currentIndex = parseInt(e.target.value);
            this.updateChart();
            this.updateDataPanel(this.currentIndex);
        });
        
        // Update time display
        this.updateTimeDisplay();
        
        // Upload CSV functionality
        const fileInput = document.getElementById('csv-file-input');
        if (fileInput) {
            fileInput.addEventListener('change', (e) => this.uploadCSV(e.target.files[0]));
        }
        
        // Generate data button
        const generateBtn = document.getElementById('generate-btn');
        if (generateBtn) {
            generateBtn.addEventListener('click', () => this.generateData());
        }
    }

    async changeSymbol(symbol) {
        this.currentSymbol = symbol;
        await this.loadInitialData();
        this.reset();
    }

    async uploadCSV(file) {
        if (!file) return;
        
        const formData = new FormData();
        formData.append('file', file);
        formData.append('symbol', this.currentSymbol);
        
        try {
            const response = await fetch(`${this.apiBaseUrl}/upload`, {
                method: 'POST',
                body: formData
            });
            
            const result = await response.json();
            if (response.ok) {
                await this.loadInitialData();
                this.reset();
                alert(`Successfully uploaded ${result.count} bars`);
            } else {
                alert(`Error: ${result.error}`);
            }
        } catch (error) {
            alert(`Upload failed: ${error.message}`);
        }
    }

    async generateData() {
        try {
            const response = await fetch(`${this.apiBaseUrl}/generate`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({
                    symbol: this.currentSymbol,
                    periods: 1000,
                    interval: '1min'
                })
            });
            
            const result = await response.json();
            if (response.ok) {
                await this.loadInitialData();
                this.reset();
                alert(`Generated ${result.count} bars for ${result.symbol}`);
            } else {
                alert(`Error: ${result.error}`);
            }
        } catch (error) {
            alert(`Generation failed: ${error.message}`);
        }
    }

    play() {
        if (this.isPlaying) return;
        
        this.isPlaying = true;
        this.lastUpdateTime = performance.now();
        this.animate();
    }

    pause() {
        this.isPlaying = false;
        if (this.animationFrameId) {
            cancelAnimationFrame(this.animationFrameId);
            this.animationFrameId = null;
        }
    }

    reset() {
        this.pause();
        this.currentIndex = 0;
        this.updateChart();
        this.updateDataPanel(this.currentIndex);
        document.getElementById('timeline-slider').value = 0;
    }

    changeSpeed(direction) {
        this.speed = Math.max(0.1, Math.min(10, this.speed + direction * 0.5));
        document.getElementById('speed-display').textContent = this.speed.toFixed(1) + 'x';
    }

    animate(timestamp) {
        if (!this.isPlaying) return;
        
        const deltaTime = timestamp - this.lastUpdateTime;
        this.lastUpdateTime = timestamp;
        
        // Update based on speed and delta time
        const step = this.speed * deltaTime / 1000; // bars per second
        
        this.currentIndex += step;
        
        if (this.currentIndex >= this.data.length - 1) {
            this.currentIndex = this.data.length - 1;
            this.pause();
        }
        
        this.updateChart();
        this.updateDataPanel(Math.floor(this.currentIndex));
        
        // Update slider
        document.getElementById('timeline-slider').value = Math.floor(this.currentIndex);
        
        this.animationFrameId = requestAnimationFrame((t) => this.animate(t));
    }

    updateChart() {
        // Update chart data to show current position
        const visibleRange = 100; // Show last 100 bars
        const startIndex = Math.max(0, Math.floor(this.currentIndex) - visibleRange);
        const endIndex = Math.min(this.data.length, Math.floor(this.currentIndex) + 20);
        
        const chartData = this.data.slice(startIndex, endIndex).map(bar => ({
            x: bar.time,
            o: bar.open,
            h: bar.high,
            l: bar.low,
            c: bar.close
        }));
        
        this.chart.data.datasets[0].data = chartData;
        this.chart.update('none'); // No animation for performance
    }

    updateDataPanel(index) {
        const bar = this.data[index];
        if (!bar) return;
        
        // Update current price (use close price)
        const priceElement = document.getElementById('current-price');
        const isUp = bar.close >= bar.open;
        priceElement.textContent = '$' + bar.close.toFixed(2);
        priceElement.style.color = isUp ? 'var(--green)' : 'var(--red)';
        
        // Update symbol display
        const symbolElement = document.getElementById('current-symbol');
        if (symbolElement) {
            symbolElement.textContent = this.currentSymbol;
        }
        
        // Update data panel
        document.getElementById('data-open').textContent = '$' + bar.open.toFixed(2);
        document.getElementById('data-high').textContent = '$' + bar.high.toFixed(2);
        document.getElementById('data-low').textContent = '$' + bar.low.toFixed(2);
        document.getElementById('data-close').textContent = '$' + bar.close.toFixed(2);
        document.getElementById('data-volume').textContent = bar.volume.toLocaleString();
        
        // Update timeline time display
        const currentTime = new Date(bar.time);
        const startTime = new Date(this.data[0].time);
        const endTime = new Date(this.data[this.data.length - 1].time);
        
        document.getElementById('current-time').textContent = currentTime.toLocaleTimeString();
        document.getElementById('start-time').textContent = startTime.toLocaleTimeString();
        document.getElementById('end-time').textContent = endTime.toLocaleTimeString();
        
        // Update total time
        const totalDuration = endTime - startTime;
        const currentDuration = currentTime - startTime;
        const totalFormatted = this.formatTime(totalDuration);
        const currentFormatted = this.formatTime(currentDuration);
        
        document.getElementById('total-time').textContent = currentFormatted + ' / ' + totalFormatted;
    }

    updateTimeDisplay() {
        setInterval(() => {
            if (this.isPlaying) {
                this.updateDataPanel(Math.floor(this.currentIndex));
            }
        }, 1000);
    }

    formatTime(milliseconds) {
        const totalSeconds = Math.floor(milliseconds / 1000);
        const hours = Math.floor(totalSeconds / 3600);
        const minutes = Math.floor((totalSeconds % 3600) / 60);
        const seconds = totalSeconds % 60;
        
        return `${hours.toString().padStart(2, '0')}:${minutes.toString().padStart(2, '0')}:${seconds.toString().padStart(2, '0')}`;
    }
}

// Initialize the service when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    new EnhancedBarReplayService();
});