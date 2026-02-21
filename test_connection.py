#!/usr/bin/env python3
"""
Simple connection test for N8N API
"""

import os
import requests
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv('N8N_API_KEY')
base_url = os.getenv('N8N_BASE_URL')

print(f"API Key: {api_key[:20]}..." if api_key else "API Key: None")
print(f"Base URL: {base_url}")

# Ensure base URL has proper format
if not base_url.startswith('http'):
    base_url = f"https://{base_url}"
if not base_url.endswith('/api/v1'):
    base_url = f"{base_url.rstrip('/')}/api/v1"

print(f"Full API URL: {base_url}/workflows")

headers = {
    'X-N8N-API-KEY': api_key,
    'Content-Type': 'application/json'
}

print("\n--- Testing connection ---")
try:
    response = requests.get(
        f"{base_url}/workflows",
        headers=headers,
        timeout=10
    )
    print(f"Status Code: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        count = len(data.get('data', []))
        print(f"✅ SUCCESS! Found {count} workflows.")
    else:
        print(f"Response: {response.text[:200]}")
except Exception as e:
    print(f"❌ Error: {e}")
