import subprocess
import time
import requests
import json
import sys
import os

# Set the API key in environment
env = os.environ.copy()
env['GEMINI_API_KEY'] = 'AIzaSyCpUQBcW6bh3GVdTPlZbJ1a7'

# Start the server
print("Starting server...")
proc = subprocess.Popen(
    [sys.executable, "-c", 
     "import os; os.environ['GEMINI_API_KEY'] = 'AIzaSyCpUQBcW6bh3GVdTPlZbJ1a7'; "
     "from backend.main import app; "
     "import uvicorn; uvicorn.run(app, host='127.0.0.1', port=8004, log_level='error')"],
    env=env,
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE
)

# Wait for server to start
time.sleep(5)

try:
    # Test the API
    print("Testing API...")
    url = "http://127.0.0.1:8004/advisor/stream"
    data = {
        "user_profile": {
            "name": "Test",
            "age": 25,
            "income": 200000,
            "state": "Delhi",
            "occupation": "student"
        },
        "query": "schemes for students",
        "session_id": "test"
    }
    
    response = requests.post(url, json=data, stream=True, timeout=60)
    print(f"Status: {response.status_code}")
    
    full_response = ""
    for line in response.iter_lines():
        if line:
            decoded = line.decode('utf-8')
            full_response += decoded + "\n"
            print(decoded)
    
    # Save to file
    with open('api_output.txt', 'w') as f:
        f.write(full_response)
    print("\nResponse saved to api_output.txt")
    
finally:
    proc.terminate()
    proc.wait()
