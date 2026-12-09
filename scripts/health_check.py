import urllib.request
import json

try:
    with urllib.request.urlopen("http://127.0.0.1:8000/health", timeout=3) as resp:
        print("Backend Health:", json.loads(resp.read().decode()))
except Exception as e:
    print("Backend Health Check Failed:", e)
