import requests

# Test login
response = requests.post('http://localhost:8000/api/v1/auth/login', 
                        json={'username': 'ADMIN001', 'password': 'SunshineAdmin2024!'}, 
                        timeout=10)
print(f'Login: {response.status_code}')
data = response.json()
token = data['access_token']
print(f'User: {data["user"]["nombre_completo"]}')
print(f'Roles: {data["user"]["roles"]}')
print(f'Permissions count: {len(data["user"]["permissions"])}')

# Test /me endpoint
headers = {'Authorization': f'Bearer {token}'}
response = requests.get('http://localhost:8000/api/v1/auth/me', headers=headers, timeout=10)
print(f'Me: {response.status_code}')
print(f'User info: {response.json()}')

# Test list users
response = requests.get('http://localhost:8000/api/v1/auth/users', headers=headers, timeout=10)
print(f'Users: {response.status_code}')
print(f'Count: {len(response.json())}')