#!/usr/bin/env python3
"""
Simple startup script for the Railway Traffic Control Dashboard
"""

import os
import sys
import subprocess
import webbrowser
import time
import signal
import threading

def start_server():
    """Start the Flask web server"""
    try:
        # Start the web server
        process = subprocess.Popen([
            sys.executable, 'web_server.py'
        ], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        
        # Wait a moment for server to start
        time.sleep(3)
        
        # Open browser
        print("🌐 Opening browser...")
        webbrowser.open('http://localhost:8080')
        
        print("🚀 Railway Traffic Control Dashboard is running!")
        print("📱 Dashboard URL: http://localhost:8080")
        print("🛑 Press Ctrl+C to stop the server")
        
        # Keep the script running
        try:
            process.wait()
        except KeyboardInterrupt:
            print("\n🛑 Shutting down server...")
            process.terminate()
            process.wait()
            print("✅ Server stopped")
            
    except Exception as e:
        print(f"❌ Error starting server: {e}")

def check_dependencies():
    """Check if required files exist"""
    required_files = [
        'web_server.py',
        'static/index.html',
        'scenario_enhanced_bottleneck.json'
    ]
    
    missing_files = []
    for file in required_files:
        if not os.path.exists(file):
            missing_files.append(file)
    
    if missing_files:
        print("❌ Missing required files:")
        for file in missing_files:
            print(f"   - {file}")
        return False
    
    return True

def main():
    """Main function"""
    print("🚂 Railway Traffic Control Dashboard")
    print("=" * 50)
    
    # Check dependencies
    if not check_dependencies():
        print("\n❌ Please ensure all required files are present")
        sys.exit(1)
    
    # Check if Flask is installed
    try:
        import flask
        print(f"✅ Flask {flask.__version__} is installed")
    except ImportError:
        print("❌ Flask is not installed")
        print("   Please run: pip3 install Flask")
        sys.exit(1)
    
    print("\n🚀 Starting Railway Traffic Control Dashboard...")
    start_server()

if __name__ == '__main__':
    main()
