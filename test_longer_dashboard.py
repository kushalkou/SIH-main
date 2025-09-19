#!/usr/bin/env python3
"""
Extended test to see if all trains get a chance to move
"""

import subprocess
import time
import requests
import sys

def test_extended_dashboard():
    """Test the dashboard for longer to see if all trains move"""
    print("🚂 Testing Railway Dashboard - EXTENDED")
    print("=" * 50)
    
    # Start the web server
    print("🚀 Starting web server...")
    server_process = subprocess.Popen([
        sys.executable, 'web_server.py'
    ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    
    # Wait for server to start
    time.sleep(3)
    
    try:
        # Load scenario
        response = requests.get('http://localhost:8080/api/scenario')
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Scenario loaded: {len(data.get('trains', []))} trains")
        
        # Start simulation
        response = requests.post('http://localhost:8080/api/simulation/start')
        if response.status_code == 200:
            print("✅ Simulation started")
        
        # Monitor for 30 seconds to see train progression
        print("\n⏳ Monitoring trains for 30 seconds...")
        for i in range(6):  # Check every 5 seconds for 30 seconds
            time.sleep(5)
            
            response = requests.get('http://localhost:8080/api/scenario')
            if response.status_code == 200:
                data = response.json()
                
                print(f"\n📊 Time: {(i+1)*5}s")
                moving_count = 0
                for train in data.get('trains', []):
                    state = train.get('state', 'unknown')
                    position = train['location'].get('position', 0)
                    track = train['location'].get('track', 'unknown')
                    
                    if state == 'moving':
                        moving_count += 1
                    
                    status_icon = "🚂" if state == 'moving' else "🛑" if state == 'waiting' else "🏁"
                    print(f"   {status_icon} {train['id']}: {state} at {position:.1f} on {track}")
                
                print(f"   Total moving: {moving_count}/5 trains")
        
        print(f"\n✅ Extended test completed!")
        return True
        
    except Exception as e:
        print(f"❌ Error during testing: {e}")
        return False
    finally:
        # Stop the server
        print("\n🛑 Stopping server...")
        server_process.terminate()
        server_process.wait()

if __name__ == "__main__":
    success = test_extended_dashboard()
    sys.exit(0 if success else 1)