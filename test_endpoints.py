import subprocess
import json

# First login to get token
result = subprocess.run([
    'curl', '-X', 'POST', 'http://localhost:8000/api/v1/auth/login',
    '-H', 'Content-Type: application/json',
    '-d', json.dumps({'username': 'ADMIN001', 'password': 'SunshineAdmin2024!'})
], capture_output=True, text=True, timeout=10)

token_data = json.loads(result.stdout)
token = token_data['access_token']
print('Token obtained successfully')

# Test protected endpoint
result = subprocess.run([
    'curl', '-X', 'GET', 'http://localhost:8000/api/v1/choferes',
    '-H', 'Content-Type: application/json',
    '-H', f'Authorization: Bearer {token}'
], capture_output=True, text=True, timeout=10)

print('Choferes Status:', result.returncode)
print('Choferes Response:', result.stdout[:500])