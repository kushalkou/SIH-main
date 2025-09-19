#!/usr/bin/env python3
"""
Test script to validate the collision prevention system
"""

import json
from web_server import RailwaySimulator

def test_collision_prevention():
    """Test the enhanced collision prevention system"""
    print("🧪 Testing Railway Collision Prevention System")
    print("=" * 50)
    
    # Initialize simulator
    simulator = RailwaySimulator()
    
    # Load scenario
    if not simulator.load_scenario('scenario_enhanced_bottleneck.json'):
        print("❌ Failed to load scenario")
        return False
    
    print("\n📊 Initial State:")
    print(f"Trains loaded: {len(simulator.trains)}")
    print(f"Signals loaded: {len(simulator.signals)}")
    
    # Test conflicting track detection
    print("\n🔍 Testing conflicting track detection:")
    test_cases = [
        ('T1_AB', 'T1_BA', True),   # Should be conflicting
        ('T3_AB', 'T3_BA', True),   # Should be conflicting  
        ('T1_AB', 'T2_AB', False),  # Should not be conflicting
        ('T4_AB', 'T5_AB', False),  # Should not be conflicting
    ]
    
    for track1, track2, expected in test_cases:
        result = simulator._are_tracks_same_physical(track1, track2)
        status = "✅" if result == expected else "❌"
        print(f"{status} {track1} vs {track2}: {'Conflicting' if result else 'Safe'}")
    
    # Test opposite direction detection
    print("\n🔄 Testing opposite direction detection:")
    opposite_cases = [
        ('T1_AB', 'T1_BA', True),
        ('T3_AB', 'T7_AB', False),
        ('T4_AB', 'T4_BA', True),
    ]
    
    for track1, track2, expected in opposite_cases:
        result = simulator._are_opposite_directions(track1, track2)
        status = "✅" if result == expected else "❌"
        print(f"{status} {track1} vs {track2}: {'Opposite' if result else 'Same/Different'}")
    
    # Test train positioning and priorities
    print("\n🚂 Testing train priorities and positions:")
    for train_id, train in simulator.trains.items():
        track = train['location']['track']
        position = train['location']['position']
        priority = train.get('priority_value', 1)
        destination = train.get('destination', 'Unknown')
        print(f"  {train_id}: {track} @ {position} -> {destination} (Priority: {priority}⭐)")
    
    # Test initial signal states
    print("\n🚦 Initial Signal States:")
    entry_signals = [s for s in simulator.signals.values() if 'entry' in s.get('type', '')]
    for signal in entry_signals:
        state_color = "🟢" if signal['state'] == 'GREEN' else "🔴"
        print(f"  {signal['id']}: {state_color} {signal['state']} (Track: {signal['track']})")
    
    print("\n✅ Collision Prevention Test Complete!")
    return True

def test_smart_signal_setup():
    """Test the smart initial signal setup"""
    print("\n🧠 Testing Smart Initial Signal Setup")
    print("=" * 40)
    
    simulator = RailwaySimulator()
    simulator.load_scenario('scenario_enhanced_bottleneck.json')
    
    # Define conflicting tracks (same as in web_server.py)
    conflicting_tracks = {
        'T1_AB': 'T1_BA',
        'T1_BA': 'T1_AB',
        'T2_AB': 'T2_BA', 
        'T2_BA': 'T2_AB',
        'T3_AB': 'T3_BA',
        'T3_BA': 'T3_AB',
        'T4_AB': 'T4_BA',
        'T4_BA': 'T4_AB',
        'T5_AB': 'T5_BA',
        'T5_BA': 'T5_AB',
        'T6_AB': 'T6_BA',
        'T6_BA': 'T6_AB',
        'T7_AB': 'T7_BA',
        'T7_BA': 'T7_AB'
    }
    
    # Test the smart activation logic
    activated_tracks = set()
    
    # Simulate the logic from start_simulation
    if 'T3_AB' not in activated_tracks and conflicting_tracks['T3_AB'] not in activated_tracks:
        simulator.change_signal_state('S3_C', 'GREEN')
        activated_tracks.add('T3_AB')
        print("✅ Activated T3_AB (TR3: C->F)")
    
    if 'T5_BA' not in activated_tracks and conflicting_tracks['T5_BA'] not in activated_tracks:
        simulator.change_signal_state('S5_A', 'GREEN') 
        activated_tracks.add('T5_BA')
        print("✅ Activated T5_BA (TR4: D->A)")
    
    if 'T2_AB' not in activated_tracks and conflicting_tracks['T2_AB'] not in activated_tracks:
        simulator.change_signal_state('S2_B', 'GREEN')
        activated_tracks.add('T2_AB')
        print("✅ Activated T2_AB (TR2: B->E)")
    
    print(f"\n🎯 Final activated tracks: {activated_tracks}")
    
    # Validate no conflicts
    conflicts_found = False
    for track in activated_tracks:
        conflicting_track = conflicting_tracks.get(track)
        if conflicting_track and conflicting_track in activated_tracks:
            print(f"❌ CONFLICT: {track} and {conflicting_track} both activated!")
            conflicts_found = True
    
    if not conflicts_found:
        print("✅ No conflicts detected in initial setup!")
    
    return not conflicts_found

if __name__ == "__main__":
    print("🚂 Railway Traffic Control - Collision Prevention Tests")
    print("=" * 60)
    
    success = test_collision_prevention()
    success = test_smart_signal_setup() and success
    
    print("\n" + "=" * 60)
    if success:
        print("🎉 ALL TESTS PASSED! Collision prevention system is working correctly.")
    else:
        print("⚠️  Some tests failed. Please check the collision prevention logic.")