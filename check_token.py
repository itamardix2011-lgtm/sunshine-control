import subprocess
import json
import base64

result = subprocess.run([
    'curl', '-X', 'POST', 'http://localhost:8000/api/v1/auth/login',
    '-H', 'Content-Type: application/json',
    '-d', json.dumps({'username': 'ADMIN001', 'password': 'SunshineAdmin2024!'})
], capture_output=True, text=True, timeout=10)

token_data = json.loads(result.stdout)
token = token_data['access_token']
parts = token.split('.')
payload = parts[1]
padding = 4 - len(payload) % 4
payload += '=' * padding
decoded = base64.urlsafe_b64decode(payload)
payload_data = json.loads(decoded)
import base64
print('Permissions:', payload_data.get('permissions', []))
print('Has chofer:read:', 'chofer:read' in payload_data.get('permissions', []))
print('Total perms:', len(payload_data.get('permissions', [])))