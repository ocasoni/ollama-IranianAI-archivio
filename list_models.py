import httpx
import json

response = httpx.get('http://localhost:11434/api/tags')
data = response.json()
print("Available models:")
for model in data.get('models', []):
    print(f"  - {model['name']} (size: {model['size'] / 1e9:.1f} GB)")
