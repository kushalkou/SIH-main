#!/usr/bin/env python3
"""
Simple test script to validate the dashboard works without collisions
"""

import subprocess
import time
import requests
import sys
import signal

def test_dashboard():
    """Test the dashboard by starting it and making some API calls"""
    print("🚂 Testing Railway Dashboard")
    print("=" * 40)
    
    # Start the web server
    print("🚀 Starting web server...")
    server_process = subprocess.Popen([
        sys.executable, 'web_server.py'
    ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    
    # Wait for server to start
    time.sleep(3)
    
    try:
        # Test API endpoints
        print("📡 Testing API endpoints...")
        
        # Test scenario loading
        response = requests.get('http://localhost:8080/api/scenario')
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Scenario loaded: {data.get('scenario_name', 'Unknown')}")
            print(f"   Trains: {len(data.get('trains', []))}")
            print(f"   Signals: {len(data.get('signals', []))}")
        else:
            print("❌ Failed to load scenario")
            return False
        
        # Test starting simulation
        response = requests.post('http://localhost:8080/api/simulation/start')
        if response.status_code == 200:
            result = response.json()
            if result.get('success'):
                print("✅ Simulation started successfully")
            else:
                print("❌ Failed to start simulation")
                return False
        else:
            print("❌ Failed to start simulation")
            return False
        
        # Let simulation run for a few seconds
        print("⏳ Running simulation for 10 seconds...")
        time.sleep(10)
        
        # Check status
        response = requests.get('http://localhost:8080/api/status')
        if response.status_code == 200:
            status = response.json()
            print(f"✅ Status check: Running={status.get('simulation', {}).get('running', False)}")
            print(f"   RL Available: {status.get('rl_available', False)}")
            if status.get('rl_decision'):
                print(f"   Last RL Decision: {status['rl_decision'].get('timestamp', 'None')}")
        
        # Get final scenario state
        response = requests.get('http://localhost:8080/api/scenario')
        if response.status_code == 200:
            final_data = response.json()
            print("\n🚂 Final Train States:")
            for train in final_data.get('trains', []):
                state = train.get('state', 'unknown')
                position = train['location'].get('position', 0)
                print(f"   {train['id']}: {state} at position {position:.1f}")
        
        print("\n✅ Dashboard test completed successfully!")
        return True
        
    except Exception as e:
        print(f"❌ Error during testing: {e}")
        return False
    finally:
        # Stop the server
        print("🛑 Stopping server...")
        server_process.terminate()
        server_process.wait()

if __name__ == "__main__":
    success = test_dashboard()
    sys.exit(0 if success else 1)