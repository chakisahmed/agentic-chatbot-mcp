# debug_mcp.py
import subprocess
import json
import time
import threading

import sys
print(f"Python executable: {sys.executable}")
print(f"Python path: {sys.path}")



def debug_server(server_name, command):
    print(f"\n🔍 Debugging {server_name}...")
    
    # Start the server process
    process = subprocess.Popen(
        command,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        bufsize=1,
        universal_newlines=True
    )
    
    # Read stderr in background thread
    def read_stderr():
        while True:
            line = process.stderr.readline()
            if not line:
                break
            print(f"{server_name} stderr: {line.strip()}")
    
    stderr_thread = threading.Thread(target=read_stderr, daemon=True)
    stderr_thread.start()
    
    # Send initialization request
    init_request = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2024-11-05",
            "capabilities": {
                "roots": {"listChanged": True},
                "sampling": {}
            },
            "clientInfo": {
                "name": "DebugClient",
                "version": "1.0.0"
            }
        }
    }
    
    print(f"📤 Sending to {server_name}: {json.dumps(init_request)}")
    process.stdin.write(json.dumps(init_request) + "\n")
    process.stdin.flush()
    
    # Wait for response
    time.sleep(2)
    
    # Try to read response
    print(f"📥 Waiting for response from {server_name}...")
    try:
        # Check if there's any output
        import select
        if select.select([process.stdout], [], [], 1.0)[0]:
            response = process.stdout.readline()
            print(f"✅ {server_name} response: {response.strip()}")
        else:
            print(f"❌ {server_name}: No response received")
    except Exception as e:
        print(f"❌ {server_name} error: {e}")
    
    process.terminate()
    process.wait()

# Test each server
servers = {
    "github_explorer": [sys.executable, "-m", "servers.github_explorer.server"],
    "file_explorer": [sys.executable, "-m","servers.file_explorer.server"],
    "weather": [sys.executable, "-m", "servers.weather_location.server"]
}

for name, command in servers.items():
    debug_server(name, command)