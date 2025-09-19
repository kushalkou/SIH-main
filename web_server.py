#!/usr/bin/env python3
"""
Modern Railway Traffic Control Dashboard - Web Server
Serves a beautiful web-based interface for railway traffic simulation
"""

from flask import Flask, render_template, jsonify, request
import json
import os
from datetime import datetime
import threading
import time
try:
    from rl_agent import get_rl_decision
    RL_AVAILABLE = True
except ImportError:
    RL_AVAILABLE = False
    print("⚠️  RL agent not available")

app = Flask(__name__)

# Global variables
current_scenario = None
simulation_state = {
    'running': False,
    'speed': 1.0,
    'current_time': 0
}

class RailwaySimulator:
    def __init__(self):
        self.trains = {}
        self.signals = {}
        self.scenario_data = None
        
    def load_scenario(self, scenario_file):
        """Load scenario data from JSON file"""
        try:
            with open(scenario_file, 'r') as f:
                self.scenario_data = json.load(f)
            
            # Initialize train and signal states
            self.trains = {train['id']: train for train in self.scenario_data.get('trains', [])}
            self.signals = {signal['id']: signal for signal in self.scenario_data.get('signals', [])}
            
            print(f"✅ Loaded scenario: {self.scenario_data.get('scenario_name', 'Unknown')}")
            return True
            
        except Exception as e:
            print(f"❌ Error loading scenario: {e}")
            return False
    
    def get_current_state(self):
        """Get current simulation state"""
        if not self.scenario_data:
            return None
            
        return {
            'scenario_name': self.scenario_data.get('scenario_name', 'Unknown'),
            'description': self.scenario_data.get('description', ''),
            'stations': self.scenario_data.get('stations', []),
            'tracks': self.scenario_data.get('tracks', []),
            'junctions': self.scenario_data.get('junctions', []),
            'trains': list(self.trains.values()),
            'signals': list(self.signals.values()),
            'bottlenecks': self.scenario_data.get('bottlenecks', []),
            'simulation_settings': self.scenario_data.get('simulation_settings', {}),
            'timestamp': datetime.now().isoformat()
        }
    
    def update_simulation(self, dt):
        """Update simulation state with enhanced logic"""
        if not simulation_state['running']:
            return
        
        # Don't auto-start trains - let signals control them
        # Trains should only move when signals are GREEN
            
        # Update train positions with collision detection and signal respect
        for train_id, train in self.trains.items():
            if train.get('state') == 'moving':
                current_pos = train['location']['position']
                track_id = train['location']['track']
                
                # Find track data
                track_data = None
                for track in self.scenario_data.get('tracks', []):
                    if track['id'] == track_id:
                        track_data = track
                        break
                
                if not track_data:
                    continue
                    
                track_length = track_data['length']
                speed_limit = track_data.get('speed_limit', 60)
                
                # Check if train can move based on signals and collisions
                can_move = self._can_train_move(train, track_data)
                
                if can_move:
                    # Calculate movement based on speed and priority
                    base_speed = min(train.get('speed', 40), speed_limit)
                    priority_multiplier = train.get('priority_value', 1) * 0.1 + 0.9
                    effective_speed = base_speed * priority_multiplier / 5  # Better movement speed
                    
                    new_pos = min(current_pos + effective_speed * dt, track_length)
                    train['location']['position'] = new_pos
                    
                    # Debug output
                    if new_pos != current_pos:
                        print(f"🚂 Train {train_id} moved from {current_pos:.2f} to {new_pos:.2f} on track {track_id}")
                    
                    # Check if train reached end of track
                    if new_pos >= track_length:
                        train['state'] = 'arrived'
                        print(f"🏁 Train {train_id} arrived at destination")
                else:
                    # Train stopped by signal or collision - but can start if signal turns GREEN
                    train['state'] = 'waiting'
        
        # Auto-start trains when their entry signals are GREEN
        self._auto_start_trains_on_green_signals()
    
    def _can_train_move(self, train, track_data):
        """Check if train can move based on signals and collisions"""
        track_id = track_data['id']
        train_pos = train['location']['position']
        
        # Check signals on this track - trains must stop at RED signals
        for signal in self.scenario_data.get('signals', []):
            if signal.get('track') == track_id:
                signal_pos = signal.get('position', 0)
                # If train is approaching a RED signal, stop
                if (train_pos <= signal_pos <= train_pos + 3) and signal.get('state') == 'RED':
                    print(f"🚦 Train {train['id']} stopped by RED signal {signal['id']} at position {signal_pos}")
                    return False
        
        # Check for other trains on same track (collision avoidance)
        for other_train_id, other_train in self.trains.items():
            if (other_train_id != train['id'] and 
                other_train['location']['track'] == track_id):
                other_pos = other_train['location']['position']
                # Maintain safe distance between trains
                if abs(train_pos - other_pos) < 2:  # Safety distance
                    print(f"🚑 Train {train['id']} avoiding collision with {other_train_id}")
                    return False
        
        # Check junction capacity
        junction_id = track_data.get('to')
        if junction_id and junction_id in ['J1', 'J2']:
            # Find junction data
            junction_data = None
            for junction in self.scenario_data.get('junctions', []):
                if junction['id'] == junction_id:
                    junction_data = junction
                    break
            
            if junction_data and train_pos > track_data['length'] * 0.8:  # Approaching junction
                # Count trains already at junction
                trains_at_junction = 0
                for other_train_id, other_train in self.trains.items():
                    other_track = other_train['location']['track']
                    other_pos = other_train['location']['position']
                    
                    # Check if other train is at junction
                    for track in self.scenario_data.get('tracks', []):
                        if (track['id'] == other_track and 
                            track.get('to') == junction_id and 
                            other_pos > track['length'] * 0.8):
                            trains_at_junction += 1
                
                if trains_at_junction >= junction_data.get('capacity', 1):
                    print(f"🚧 Train {train['id']} waiting - junction {junction_id} at capacity")
                    return False
        
        return True
    
    def _check_bottleneck_delay(self, train, track_data):
        """Check if train is affected by bottleneck"""
        for bottleneck in self.scenario_data.get('bottlenecks', []):
            if (bottleneck.get('location') == track_data.get('to') or 
                bottleneck.get('location') == track_data.get('from')):
                current_load = bottleneck.get('current_load', 0)
                max_throughput = bottleneck.get('max_throughput', 1)
                if current_load >= max_throughput:
                    return 0.5  # Delay factor
        return 0
    
    def _handle_track_completion(self, train, track_data):
        """Handle when train reaches end of track"""
        destination = track_data.get('to')
        
        # Check if this is the final destination
        if destination == train.get('destination'):
            train['state'] = 'arrived'
        else:
            # Find next track toward destination
            next_track = self._find_next_track(destination, train.get('destination'))
            if next_track:
                train['location']['track'] = next_track['id']
                train['location']['position'] = 0
                train['state'] = 'moving'
            else:
                train['state'] = 'arrived'  # No path found
    
    def _find_next_track(self, current_station, destination):
        """Find next track in route to destination (simplified routing)"""
        for track in self.scenario_data.get('tracks', []):
            if track.get('from') == current_station:
                return track
        return None
    
    def _auto_start_trains_on_green_signals(self):
        """Start waiting trains when their track signals are GREEN"""
        for train_id, train in self.trains.items():
            if train.get('state') == 'waiting':
                track_id = train['location']['track']
                train_pos = train['location']['position']
                
                # Check if there's a GREEN signal on this track that allows movement
                can_start = False
                for signal in self.scenario_data.get('signals', []):
                    if signal.get('track') == track_id and signal.get('state') == 'GREEN':
                        signal_pos = signal.get('position', 0)
                        # If train is before or at the GREEN signal position
                        if train_pos <= signal_pos:
                            can_start = True
                            break
                
                if can_start:
                    train['state'] = 'moving'
                    print(f"🚦 Train {train_id} started - GREEN signal detected on track {track_id}")
    
    def change_signal_state(self, signal_id, new_state):
        """Change signal state"""
        if signal_id in self.signals:
            self.signals[signal_id]['state'] = new_state
            return True
        return False
    
    def start_train(self, train_id):
        """Start a train moving"""
        if train_id in self.trains:
            self.trains[train_id]['state'] = 'moving'
            return True
        return False
    
    def stop_train(self, train_id):
        """Stop a train"""
        if train_id in self.trains:
            self.trains[train_id]['state'] = 'waiting'
            return True
        return False

# Initialize simulator
simulator = RailwaySimulator()

@app.route('/')
def index():
    """Serve the main dashboard page"""
    return app.send_static_file('index.html')

@app.route('/api/scenario')
def get_scenario():
    """Get current scenario data"""
    scenario_data = simulator.get_current_state()
    if scenario_data:
        return jsonify(scenario_data)
    else:
        return jsonify({'error': 'No scenario loaded'}), 404

@app.route('/api/scenario', methods=['POST'])
def load_scenario():
    """Load a new scenario"""
    data = request.json
    scenario_file = data.get('scenario_file', 'scenario_enhanced_bottleneck.json')
    
    if simulator.load_scenario(scenario_file):
        return jsonify({'success': True, 'message': 'Scenario loaded successfully'})
    else:
        return jsonify({'success': False, 'message': 'Failed to load scenario'}), 400

@app.route('/api/simulation/start', methods=['POST'])
def start_simulation():
    """Start simulation"""
    global simulation_state
    simulation_state['running'] = True
    
    # Initialize with some signals GREEN to allow initial movement
    simulator.change_signal_state('S1', 'GREEN')  # Allow TR1 to move
    print("🚦 Set S1 to GREEN to allow TR1 to start")
    
    return jsonify({'success': True, 'message': 'Simulation started'})

@app.route('/api/simulation/pause', methods=['POST'])
def pause_simulation():
    """Pause simulation"""
    global simulation_state
    simulation_state['running'] = False
    return jsonify({'success': True, 'message': 'Simulation paused'})

@app.route('/api/simulation/reset', methods=['POST'])
def reset_simulation():
    """Reset simulation"""
    global simulation_state
    simulation_state['running'] = False
    simulation_state['current_time'] = 0
    
    # Reload scenario to reset train positions
    simulator.load_scenario('scenario_enhanced_bottleneck.json')
    return jsonify({'success': True, 'message': 'Simulation reset'})

@app.route('/api/trains/<train_id>/start', methods=['POST'])
def start_train(train_id):
    """Start a specific train"""
    if simulator.start_train(train_id):
        return jsonify({'success': True, 'message': f'Train {train_id} started'})
    else:
        return jsonify({'success': False, 'message': f'Train {train_id} not found'}), 404

@app.route('/api/trains/<train_id>/stop', methods=['POST'])
def stop_train(train_id):
    """Stop a specific train"""
    if simulator.stop_train(train_id):
        return jsonify({'success': True, 'message': f'Train {train_id} stopped'})
    else:
        return jsonify({'success': False, 'message': f'Train {train_id} not found'}), 404

@app.route('/api/signals/<signal_id>/<new_state>', methods=['POST'])
def change_signal(signal_id, new_state):
    """Change signal state"""
    if new_state not in ['RED', 'GREEN', 'YELLOW']:
        return jsonify({'success': False, 'message': 'Invalid signal state'}), 400
    
    if simulator.change_signal_state(signal_id, new_state):
        return jsonify({'success': True, 'message': f'Signal {signal_id} changed to {new_state}'})
    else:
        return jsonify({'success': False, 'message': f'Signal {signal_id} not found'}), 404

@app.route('/api/status')
def get_status():
    """Get current simulation status"""
    return jsonify({
        'simulation': simulation_state,
        'scenario_loaded': simulator.scenario_data is not None,
        'rl_available': RL_AVAILABLE,
        'timestamp': datetime.now().isoformat()
    })

@app.route('/api/rl/decision', methods=['POST'])
def get_rl_optimization():
    """Get RL agent optimization decision"""
    if not RL_AVAILABLE:
        return jsonify({'error': 'RL agent not available'}), 503
        
    scenario_data = simulator.get_current_state()
    if not scenario_data:
        return jsonify({'error': 'No scenario loaded'}), 400
        
    try:
        decision = get_rl_decision(scenario_data)
        return jsonify({
            'success': True,
            'decision': decision,
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'RL decision error: {str(e)}'
        }), 500

@app.route('/api/rl/execute', methods=['POST'])
def execute_rl_decision():
    """Execute an RL agent decision"""
    data = request.json
    decision = data.get('decision')
    
    if not decision:
        return jsonify({'success': False, 'message': 'No decision provided'}), 400
        
    try:
        action = decision.get('decision', {})
        action_type = action.get('type')
        
        if action_type == 'signal_change':
            signal_id = action.get('signal_id')
            new_state = action.get('new_state')
            if simulator.change_signal_state(signal_id, new_state):
                return jsonify({'success': True, 'message': f'Signal {signal_id} changed to {new_state}'})
            else:
                return jsonify({'success': False, 'message': f'Failed to change signal {signal_id}'}), 400
                
        elif action_type == 'train_start':
            train_id = action.get('train_id')
            if simulator.start_train(train_id):
                return jsonify({'success': True, 'message': f'Train {train_id} started'})
            else:
                return jsonify({'success': False, 'message': f'Failed to start train {train_id}'}), 400
                
        elif action_type == 'train_stop':
            train_id = action.get('train_id')
            if simulator.stop_train(train_id):
                return jsonify({'success': True, 'message': f'Train {train_id} stopped'})
            else:
                return jsonify({'success': False, 'message': f'Failed to stop train {train_id}'}), 400
                
        elif action_type == 'no_action':
            return jsonify({'success': True, 'message': 'No action taken as recommended'})
            
        else:
            return jsonify({'success': False, 'message': f'Unknown action type: {action_type}'}), 400
            
    except Exception as e:
        return jsonify({'success': False, 'message': f'Error executing decision: {str(e)}'}), 500

def simulation_loop():
    """Background simulation loop"""
    last_time = time.time()
    
    while True:
        current_time = time.time()
        dt = current_time - last_time
        last_time = current_time
        
        if simulation_state['running']:
            simulator.update_simulation(dt)
            simulation_state['current_time'] += dt
        
        time.sleep(0.1)  # 10 FPS update rate

def main():
    """Main function to start the web server"""
    # Load default scenario
    scenario_file = 'scenario_enhanced_bottleneck.json'
    if os.path.exists(scenario_file):
        simulator.load_scenario(scenario_file)
        print(f"✅ Loaded default scenario: {scenario_file}")
    else:
        print(f"⚠️  Scenario file not found: {scenario_file}")
    
    # Start simulation loop in background thread
    simulation_thread = threading.Thread(target=simulation_loop, daemon=True)
    simulation_thread.start()
    
    # Start Flask server
    print("🚀 Starting Railway Traffic Control Dashboard...")
    print("📱 Open your browser and go to: http://localhost:8080")
    print("🛑 Press Ctrl+C to stop the server")
    
    app.run(host='0.0.0.0', port=8080, debug=True)

if __name__ == '__main__':
    main()
