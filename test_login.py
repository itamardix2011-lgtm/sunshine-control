import requests

try:
    response = requests.post('http://localhost:8000/api/v1/auth/login', 
                            json={'username': 'ADMIN001', 'password': 'SunshineAdmin2024!'}, 
                            timeout=10)
    print(f'Login: {response.status_code}')
    if response.status_code == 200:
        print('Login successful!')
        data = response.json()
        print(f'User: {data["user"]["nombre_completo"]}')
        print(f'Roles: {data["user"]["roles"]}')
        print(f'Permissions: {data["user"]["permissions"]}')
        print(f'Access token: {data["access_token"][:50]}...')
    else:
        print(response.text)
except Exception as e:
    print(f'Error: {e}')