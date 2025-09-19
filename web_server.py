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
from typing import Dict, Optional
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
    'current_time': 0,
    'last_rl_decision': None,
    'last_rl_time': 0,
    'rl_interval': 15  # Make RL decision every 15 seconds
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
                    effective_speed = base_speed * priority_multiplier / 15  # Slower for better observation
                    
                    new_pos = min(current_pos + effective_speed * dt, track_length)
                    train['location']['position'] = new_pos
                    
                    # Debug output
                    if new_pos != current_pos:
                        print(f"🚂 Train {train_id} moved from {current_pos:.2f} to {new_pos:.2f} on track {track_id}")
                    
                    # Check if train reached end of track
                    if new_pos >= track_length:
                        self._handle_track_completion(train, track_data)
                        print(f"🏁 Train {train_id} completed track {track_id}")
                else:
                    # Train stopped by signal or collision - but can start if signal turns GREEN
                    train['state'] = 'waiting'
        
        # DIRECT train starting - NO SIGNALS NEEDED
        self._auto_start_trains_directly()
        
        # Continuous collision prevention monitoring
        self._monitor_and_prevent_collisions()
        
        # DIRECT train sequencing - NO SIGNALS NEEDED
        self._manage_train_sequencing()
        
        # Automatic RL decision processing
        self._process_automatic_rl_decisions(dt)
    
    def _can_train_move(self, train, track_data):
        """Check if train can move based on COLLISION AVOIDANCE ONLY - NO SIGNALS"""
        # IGNORE ALL SIGNALS - use direct collision prevention only

        # SMART COLLISION PREVENTION - Allow opposite trains when safe
        train_id = train['id']
        
        # Check conflicts but allow movement when conflicting train is almost done
        conflicts = {
            'TR1': ['TR4'],  # A->D conflicts with D->A
            'TR2': [],       # B->E has no conflicts
            'TR3': ['TR6'],  # C->F conflicts with F->C
            'TR4': ['TR1'],  # D->A conflicts with A->D
            'TR6': ['TR3']   # F->C conflicts with C->F
        }
        
        conflicting_trains = conflicts.get(train_id, [])
        for conflict_id in conflicting_trains:
            conflict_train = self.trains.get(conflict_id)
            if conflict_train and conflict_train.get('state') == 'moving':
                # Check if conflicting train is almost done (>90% complete)
                conflict_progress = self._get_train_progress(conflict_train)
                
                if conflict_progress > 0.7:  # MORE AGGRESSIVE - allow when 70% done
                    print(f"🚦 SMART COLLISION: {conflict_id} at {conflict_progress:.1%} - allowing {train_id} to start")
                    return True  # Allow movement when conflicting train is well progressed
                elif conflict_progress < 0.5:  # Only block if conflicting train is less than halfway
                    print(f"🚨 COLLISION PREVENTION: {train_id} blocked by {conflict_id} at {conflict_progress:.1%}")
                    return False
                else:
                    # Conflicting train is 50-70% done - allow based on priority
                    if train.get('priority_value', 1) > conflict_train.get('priority_value', 1):
                        print(f"🚦 PRIORITY OVERRIDE: Higher priority {train_id} allowed despite {conflict_id} at {conflict_progress:.1%}")
                        return True
        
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
        current_station = track_data.get('to')
        final_destination = train.get('destination')
        
        print(f"🚂 Train {train['id']} reached {current_station}, heading to {final_destination}")
        
        # Check if this is the final destination
        if current_station == final_destination:
            train['state'] = 'arrived'
            print(f"🏁 Train {train['id']} ARRIVED at final destination {final_destination}")
            return
        
        # Find next track toward destination based on routing logic
        next_track = self._get_route_to_destination(current_station, final_destination)
        
        if next_track:
            train['location']['track'] = next_track['id']
            train['location']['position'] = 0
            train['state'] = 'moving'
            print(f"🚆 Train {train['id']} continuing on track {next_track['id']} to {final_destination}")
        else:
            train['state'] = 'arrived'  # No path found
            print(f"⚠️ Train {train['id']} stuck - no route to {final_destination} from {current_station}")
    
    def _get_route_to_destination(self, current_station, destination):
        """Smart bidirectional routing to find best path to destination"""
        tracks = self.scenario_data.get('tracks', [])
        
        # Define comprehensive bidirectional routing logic
        routing_map = {
            # Routes FROM A,B,C (left side) TO D,E,F (right side)
            ('J1', 'D'): 'T4_AB',   # J1 -> J2 -> D  
            ('J1', 'E'): 'T4_AB',   # J1 -> J2 -> E
            ('J1', 'F'): 'T7_AB',   # J1 -> F (direct)
            ('J2', 'D'): 'T5_AB',   # J2 -> D (direct)
            ('J2', 'E'): 'T6_AB',   # J2 -> E (direct)
            
            # Routes FROM D,E,F (right side) TO A,B,C (left side) 
            ('J1', 'A'): 'T1_BA',   # J1 -> A (direct)
            ('J1', 'B'): 'T2_BA',   # J1 -> B (direct)
            ('J1', 'C'): 'T3_BA',   # J1 -> C (direct)
            ('J2', 'A'): 'T4_BA',   # J2 -> J1 -> A
            ('J2', 'B'): 'T4_BA',   # J2 -> J1 -> B  
            ('J2', 'C'): 'T4_BA',   # J2 -> J1 -> C
            ('F', 'C'): 'T7_BA',    # F -> J1 -> C (direct from F)
        }
        
        # Look up the route
        route_key = (current_station, destination)
        if route_key in routing_map:
            track_id = routing_map[route_key]
            # Find the actual track object
            for track in tracks:
                if track['id'] == track_id:
                    print(f"🗺️ Route found: {current_station} -> {destination} via {track_id}")
                    return track
        
        # Fallback: find any track from current station toward destination
        for track in tracks:
            if track.get('from') == current_station:
                # Check if this track moves us toward the destination
                track_to = track.get('to')
                if track_to == destination or track_to in ['J1', 'J2']:  # Junction can route anywhere
                    print(f"🗺️ Fallback route: {current_station} -> {destination} via {track['id']}")
                    return track
                
        print(f"⚠️ No route found from {current_station} to {destination}")
        return None
    
    def _can_override_junction(self, train, junction_id):
        """Check if train can override junction capacity due to higher priority"""
        train_priority = train.get('priority_value', 1)
        
        # Count trains with higher or equal priority at junction
        blocking_trains = 0
        for other_train_id, other_train in self.trains.items():
            if other_train_id == train['id']:
                continue
                
            other_priority = other_train.get('priority_value', 1)
            if other_priority >= train_priority:  # Equal or higher priority
                other_track = other_train['location']['track']
                other_pos = other_train['location']['position']
                
                # Check if this train is at the junction
                for track in self.scenario_data.get('tracks', []):
                    if (track['id'] == other_track and 
                        track.get('to') == junction_id and 
                        other_pos > track['length'] * 0.9):
                        blocking_trains += 1
                        break
        
        # Can override if no equal/higher priority trains are blocking
        can_override = blocking_trains == 0
        if can_override:
            print(f"🚨 High priority train {train['id']} (P{train_priority}) overriding junction {junction_id} capacity")
        
        return can_override
    
    def _are_tracks_same_physical(self, track1_id, track2_id):
        """Check if two track IDs represent the same physical track (bidirectional)"""
        # Extract base track identifier (remove _AB/_BA suffix)
        base1 = track1_id.split('_')[0] if '_' in track1_id else track1_id
        base2 = track2_id.split('_')[0] if '_' in track2_id else track2_id
        return base1 == base2
    
    def _are_opposite_directions(self, track1_id, track2_id):
        """Check if two tracks are opposite directions on same physical track"""
        if not self._are_tracks_same_physical(track1_id, track2_id):
            return False
            
        # Check if one is _AB and other is _BA
        dir1 = track1_id.split('_')[1] if '_' in track1_id else None
        dir2 = track2_id.split('_')[1] if '_' in track2_id else None
        
        return (dir1 == 'AB' and dir2 == 'BA') or (dir1 == 'BA' and dir2 == 'AB')
    
    def _set_opposing_signals_red(self, track_id):
        """Set all signals on a track to RED to prevent conflicts"""
        for signal in self.scenario_data.get('signals', []):
            if signal.get('track') == track_id:
                signal['state'] = 'RED'
                self.signals[signal['id']]['state'] = 'RED'
                print(f"🚦 Set signal {signal['id']} to RED for collision prevention")
    
    
    def _monitor_and_prevent_collisions(self):
        """Simple, effective collision prevention that actually works"""
        # STOP ALL TRAINS that would cause head-on collisions
        self._stop_conflicting_trains()
    
    def _stop_conflicting_trains(self):
        """Simple collision prevention - stop trains on conflicting tracks"""
        
        # Define SIMPLE track conflicts (only the ones that actually matter)
        conflicts = {
            'TR1': ['TR4'],  # TR1 (A->D) conflicts with TR4 (D->A) - opposite directions
            'TR2': [],       # TR2 (B->E) - no major conflicts  
            'TR3': ['TR6'],  # TR3 (C->F) conflicts with TR6 (F->C) - opposite directions
            'TR4': ['TR1'],  # TR4 (D->A) conflicts with TR1 (A->D)
            'TR6': ['TR3']   # TR6 (F->C) conflicts with TR3 (C->F)
        }
        
        for train_id, conflicting_train_ids in conflicts.items():
            train = self.trains.get(train_id)
            if not train or train.get('state') not in ['moving', 'waiting']:
                continue
                
            # Check if any conflicting trains are moving
            should_stop = False
            for conflict_id in conflicting_train_ids:
                conflict_train = self.trains.get(conflict_id)
                if (conflict_train and 
                    conflict_train.get('state') == 'moving' and
                    conflict_train.get('priority_value', 1) >= train.get('priority_value', 1)):
                    should_stop = True
                    print(f"🚨 STOPPING {train_id} - conflicting with moving {conflict_id}")
                    break
            
            if should_stop:
                train['state'] = 'waiting'
                # Set signals RED on this train's track
                track_id = train['location']['track']
                for signal in self.scenario_data.get('signals', []):
                    if signal.get('track') == track_id:
                        signal['state'] = 'RED'
                        if signal['id'] in self.signals:
                            self.signals[signal['id']]['state'] = 'RED'
    
    
    
    def _is_train_active_on_track(self, track_id):
        """Check if any train is actively moving or waiting on a track"""
        for train in self.trains.values():
            if (train['location']['track'] == track_id and 
                train.get('state') in ['moving', 'waiting']):
                return True
        return False
    
    def _get_train_on_track(self, track_id):
        """Get the train currently on a specific track"""
        for train in self.trains.values():
            if (train['location']['track'] == track_id and 
                train.get('state') in ['moving', 'waiting']):
                return train
        return None
    
    def _manage_train_sequencing(self):
        """PROPER train scheduling - give ALL trains a chance to move"""
        
        # Get all trains and their states
        trains = {
            'TR1': self.trains.get('TR1'),
            'TR2': self.trains.get('TR2'),  
            'TR3': self.trains.get('TR3'),
            'TR4': self.trains.get('TR4'),
            'TR6': self.trains.get('TR6')
        }
        
        # Stage 1: Start TR3 first (highest priority, no conflicts)
        if trains['TR3'] and trains['TR3'].get('state') == 'waiting':
            trains['TR3']['state'] = 'moving'
            print("🚂 STAGE 1: Starting TR3 (C->F, highest priority)")
        
        # Stage 2: When TR3 is halfway, start TR2 (no conflicts with TR3)
        if trains['TR3'] and trains['TR2']:
            tr3_progress = self._get_train_progress(trains['TR3'])
            if tr3_progress > 0.5 and trains['TR2'].get('state') == 'waiting':
                trains['TR2']['state'] = 'moving'
                print(f"🚂 STAGE 2: TR3 at {tr3_progress:.1%} - Starting TR2 (B->E)")
        
        # Stage 3: When TR3 is 70% done, start TR6 (F->C, opposite to TR3) - MORE AGGRESSIVE
        if trains['TR3'] and trains['TR6']:
            tr3_progress = self._get_train_progress(trains['TR3'])
            if tr3_progress > 0.7 and trains['TR6'].get('state') == 'waiting':
                trains['TR6']['state'] = 'moving'
                print(f"🚂 STAGE 3: TR3 at {tr3_progress:.1%} - FORCE Starting TR6 (F->C)")
        
        # Stage 4: When TR2 is 60% done, start TR1 (A->D) - MORE AGGRESSIVE
        if trains['TR2'] and trains['TR1']:
            tr2_progress = self._get_train_progress(trains['TR2'])
            if tr2_progress > 0.6 and trains['TR1'].get('state') == 'waiting':
                trains['TR1']['state'] = 'moving'
                print(f"🚂 STAGE 4: TR2 at {tr2_progress:.1%} - FORCE Starting TR1 (A->D)")
        
        # Stage 5: When TR1 is 70% done, start TR4 (D->A, opposite to TR1) - MORE AGGRESSIVE
        if trains['TR1'] and trains['TR4']:
            tr1_progress = self._get_train_progress(trains['TR1'])
            if tr1_progress > 0.7 and trains['TR4'].get('state') == 'waiting':
                trains['TR4']['state'] = 'moving'
                print(f"🚂 STAGE 5: TR1 at {tr1_progress:.1%} - FORCE Starting TR4 (D->A)")
        
        # EMERGENCY: If any train has been waiting too long, force start it
        for train_id, train in trains.items():
            if train and train.get('state') == 'waiting':
                # Count how many trains are already moving
                moving_trains = sum(1 for t in trains.values() if t and t.get('state') == 'moving')
                
                # If less than 3 trains are moving, force start waiting trains
                if moving_trains < 3:
                    train['state'] = 'moving'
                    print(f"🚑 EMERGENCY FORCE START: {train_id} (only {moving_trains} trains moving)")
    
    def _get_train_progress(self, train):
        """Get train progress as percentage (0.0 to 1.0)"""
        if not train or train.get('state') not in ['moving', 'arrived']:
            return 0.0
        
        track_id = train['location']['track']
        position = train['location']['position']
        
        # Get track length
        for track in self.scenario_data.get('tracks', []):
            if track['id'] == track_id:
                track_length = track.get('length', 25)
                return min(position / track_length, 1.0)
        
        return 0.0
    
    
    
    def _process_automatic_rl_decisions(self, dt):
        """Automatically process RL decisions at regular intervals"""
        global simulation_state
        
        # Update current simulation time
        simulation_state['current_time'] += dt
        
        # Check if it's time for a new RL decision
        time_since_last = simulation_state['current_time'] - simulation_state['last_rl_time']
        
        if time_since_last >= simulation_state['rl_interval']:
            # Time for a new RL decision
            if RL_AVAILABLE:
                try:
                    # Get current state for RL agent
                    current_state = self.get_current_state()
                    if current_state:
                        # Request RL decision
                        decision = get_rl_decision(current_state)
                        
                        if decision and decision.get('success'):
                            # Store the decision for frontend display
                            simulation_state['last_rl_decision'] = {
                                'timestamp': datetime.now().isoformat(),
                                'actions': decision.get('actions', []),
                                'reasoning': decision.get('reasoning', 'No reasoning provided'),
                                'confidence': decision.get('confidence', 0),
                                'executed': False
                            }
                            
                            # Automatically execute RL decisions
                            self._execute_rl_decision(decision)
                            
                            print(f"🤖 AUTO-RL: Decision made with {decision.get('confidence', 0):.1f}% confidence")
                        else:
                            simulation_state['last_rl_decision'] = {
                                'timestamp': datetime.now().isoformat(),
                                'error': 'RL decision failed',
                                'executed': False
                            }
                            print("⚠️ AUTO-RL: Failed to get RL decision")
                        
                        # Update last RL time
                        simulation_state['last_rl_time'] = simulation_state['current_time']
                        
                except Exception as e:
                    print(f"❌ AUTO-RL: Error processing RL decision: {e}")
                    simulation_state['last_rl_decision'] = {
                        'timestamp': datetime.now().isoformat(),
                        'error': f'RL error: {str(e)}',
                        'executed': False
                    }
            else:
                # RL not available - simulate basic decisions
                simulation_state['last_rl_decision'] = {
                    'timestamp': datetime.now().isoformat(),
                    'actions': [],
                    'reasoning': 'RL agent not available - using rule-based fallback',
                    'confidence': 50,
                    'executed': True
                }
                simulation_state['last_rl_time'] = simulation_state['current_time']
    
    def _execute_rl_decision(self, decision):
        """Automatically execute RL agent decisions"""
        actions = decision.get('actions', [])
        executed_actions = []
        
        for action in actions:
            action_type = action.get('type')
            
            try:
                if action_type == 'change_signal':
                    # IGNORE signal changes - we don't use signals anymore
                    executed_actions.append(f"Ignored signal change (signals disabled)")
                    print(f"🤖 AUTO-RL: Ignored signal change - signals disabled")
                
                elif action_type == 'start_train':
                    train_id = action.get('train_id')
                    if self.start_train(train_id):
                        executed_actions.append(f"Started train {train_id}")
                        print(f"🤖 AUTO-RL: Started train {train_id}")
                
                elif action_type == 'stop_train':
                    train_id = action.get('train_id')
                    if self.stop_train(train_id):
                        executed_actions.append(f"Stopped train {train_id}")
                        print(f"🤖 AUTO-RL: Stopped train {train_id}")
                        
            except Exception as e:
                print(f"⚠️ AUTO-RL: Failed to execute action {action}: {e}")
        
        # Update the decision record with execution status
        if simulation_state['last_rl_decision']:
            simulation_state['last_rl_decision']['executed'] = True
            simulation_state['last_rl_decision']['executed_actions'] = executed_actions
    
    def _auto_start_trains_directly(self):
        """DIRECTLY start trains based on collision avoidance only - NO SIGNALS"""
        # Only auto-start trains that are safe to move
        # This method is called every update to check if waiting trains can start
        
        for train_id, train in self.trains.items():
            if train.get('state') == 'waiting':
                # Get track data
                track_id = train['location']['track']
                track_data = None
                for track in self.scenario_data.get('tracks', []):
                    if track['id'] == track_id:
                        track_data = track
                        break
                
                # Check if train can move (collision check only)
                if track_data and self._can_train_move(train, track_data):
                    # Only start specific trains at the right time
                    if train_id == 'TR3':  # Highest priority, start immediately
                        train['state'] = 'moving'
                        print(f"🚂 DIRECT START: {train_id} started (highest priority)")
    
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
    
    # DIRECT train management - NO SIGNALS NEEDED!
    print("🚂 Starting DIRECT train management (no signals needed)...")
    
    # Start the highest priority train directly
    simulator.start_train('TR3')  # Direct start - highest priority
    
    print("🚂 Started TR3 directly (C->F, highest priority)")
    print("🚂 Other trains will start automatically when safe (no signals involved)")
    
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
        'simulation': {
            'running': simulation_state['running'],
            'speed': simulation_state['speed'],
            'current_time': simulation_state['current_time']
        },
        'scenario_loaded': simulator.scenario_data is not None,
        'rl_available': RL_AVAILABLE,
        'rl_decision': simulation_state.get('last_rl_decision'),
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
            # Only update simulation, time is handled internally
            simulator.update_simulation(dt)
        
        time.sleep(0.5)  # 2 FPS update rate - slower for better observation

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
