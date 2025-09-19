# 🚂 Railway Traffic Control Dashboard

A modern, web-based railway traffic simulation dashboard with beautiful visualizations and real-time control capabilities.

## ✨ Features

- **🎨 Beautiful Web Interface**: Modern, responsive design with smooth animations
- **🚂 Real-time Train Tracking**: Live visualization of train positions and status
- **⭐ Priority-based System**: Visual indicators for train priorities (1-3 stars)
- **🚦 Signal Control**: Interactive traffic signal management
- **🚧 Bottleneck Visualization**: Real-time bottleneck monitoring
- **📊 Live Statistics**: Comprehensive traffic status panel
- **🎮 Interactive Controls**: Start/stop trains, change signals, control simulation

## 🚀 Quick Start

### Option 1: Easy Start (Recommended)
```bash
python3 start_dashboard.py
```
This will:
- Check dependencies
- Start the web server
- Automatically open your browser to the dashboard

### Option 2: Manual Start
```bash
# Install dependencies
pip3 install Flask

# Start the server
python3 web_server.py
```
Then open your browser to: http://localhost:8080

## 📁 Project Structure

```
├── static/
│   └── index.html          # Beautiful web interface
├── scenario_enhanced_bottleneck.json  # Railway scenario data
├── web_server.py           # Flask web server
├── start_dashboard.py      # Easy startup script
├── dashboard.py            # Legacy pygame version
└── README.md              # This file
```

## 🎯 Scenario Features

The enhanced scenario includes:
- **5 Trains** with different priority levels:
  - 🚛 Goods trains (1-star priority)
  - 🚌 Passenger trains (2-star priority)  
  - 🚄 Express/Ultrafast trains (3-star priority)
- **7 Tracks** with realistic connections
- **2 Major Junctions** creating bottlenecks
- **7 Traffic Signals** for control decisions
- **8 Stations** for origins and destinations

## 🎮 Dashboard Controls

### Main Controls
- **▶️ Start Simulation**: Begin train movement
- **⏸️ Pause**: Pause the simulation
- **🔄 Reset**: Reset to initial state
- **📁 Load Scenario**: Reload scenario data

### Train Management
- View all trains with priority indicators
- See train types, destinations, and locations
- Monitor train status (waiting/moving/arrived)

### Signal Control
- Real-time signal status (RED/GREEN)
- Visual signal indicators on tracks
- Signal ID labels for easy identification

### Bottleneck Monitoring
- Live capacity indicators
- Current load vs. maximum throughput
- Visual bottleneck warnings

## 🔧 API Endpoints

The dashboard provides REST API endpoints for integration:

- `GET /api/scenario` - Get current scenario data
- `POST /api/simulation/start` - Start simulation
- `POST /api/simulation/pause` - Pause simulation
- `POST /api/simulation/reset` - Reset simulation
- `POST /api/trains/{id}/start` - Start specific train
- `POST /api/trains/{id}/stop` - Stop specific train
- `POST /api/signals/{id}/{state}` - Change signal state
- `GET /api/status` - Get simulation status

## 🎨 Visual Design

- **Modern Gradient Backgrounds**: Professional blue railway theme
- **Smooth Animations**: Fluid train movements and transitions
- **Color-coded Elements**: 
  - Gray: 1-star trains (goods)
  - Blue: 2-star trains (passenger)
  - Orange: 3-star trains (express/ultrafast)
- **Interactive Elements**: Hover effects and smooth transitions
- **Real-time Updates**: Live data refresh without page reload

## 🔄 Integration with RL Agent

The dashboard is designed to work seamlessly with your RL agent:

1. **Input**: Load scenario JSON with train priorities and bottlenecks
2. **Simulation**: Visualize current traffic state
3. **RL Agent**: Make decisions on signal changes and train priorities
4. **Optimizer**: Generate decisions with accept/override options
5. **Output**: Return optimized traffic flow

## 🛠️ Technical Details

- **Frontend**: HTML5, CSS3, JavaScript (ES6+)
- **Backend**: Python Flask
- **Data Format**: JSON
- **Real-time Updates**: WebSocket-ready architecture
- **Responsive Design**: Works on desktop and tablet

## 📱 Browser Compatibility

- Chrome/Chromium (recommended)
- Firefox
- Safari
- Edge

## 🚧 Troubleshooting

### Server won't start
```bash
# Check if Flask is installed
pip3 install Flask

# Check if port 8080 is available
lsof -i :8080
```

### Dashboard not loading
- Ensure all files are in the correct directories
- Check browser console for JavaScript errors
- Verify scenario JSON file exists and is valid

### Performance issues
- Close other browser tabs
- Use Chrome for best performance
- Check system resources

## 🎯 Next Steps

This dashboard is ready for integration with:
- **RL Agent**: Train decision-making algorithms
- **Optimizer**: Traffic flow optimization
- **Machine Learning**: Predictive traffic management
- **Real-time Control**: Live railway operations

---

**Enjoy your beautiful, modern railway traffic control dashboard! 🚂✨**
