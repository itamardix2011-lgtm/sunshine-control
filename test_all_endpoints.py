import requests

# Test all major endpoints
token = None

# Login
r = requests.post('http://localhost:8000/api/v1/auth/login', 
                  json={'username': 'ADMIN001', 'password': 'SunshineAdmin2024!'}, 
                  timeout=10)
print(f'POST /login: {r.status_code}')
if r.status_code == 200:
    token = r.json()['access_token']

# Health check
r = requests.get('http://localhost:8000/health', timeout=5)
print(f'GET /health: {r.status_code}')

if token:
    headers = {'Authorization': f'Bearer {token}'}
    auth_endpoints = [
        '/api/v1/auth/me',
        '/api/v1/auth/users',
        '/api/v1/choferes',
        '/api/v1/vehiculos',
        '/api/v1/contenedores',
        '/api/v1/catalogos/tipos-vehiculo',
        '/api/v1/catalogos/categorias-vehiculo',
        '/api/v1/catalogos/navieras',
        '/api/v1/catalogos/tipos-nave',
        '/api/v1/ingresos-vehiculo',
        '/api/v1/salidas-vehiculo',
        '/api/v1/ingresos-contenedor',
        '/api/v1/salidas-contenedor',
        '/api/v1/precintos',
        '/api/v1/guias-remision',
        '/api/v1/fotos',
        '/api/v1/reportes',
        '/api/v1/patio/vehiculos',
        '/api/v1/patio/contenedores',
        '/api/v1/visitantes',
        '/api/v1/visitas',
        '/api/v1/autorizaciones',
        '/api/v1/auditoria',
    ]
    for path in auth_endpoints:
        try:
            r = requests.get(f'http://localhost:8000{path}', headers=headers, timeout=5)
            if r.status_code == 200:
                data = r.json()
                if isinstance(data, list):
                    print(f'GET {path}: {r.status_code} ({len(data)} items)')
                else:
                    print(f'GET {path}: {r.status_code} (object)')
            else:
                print(f'GET {path}: {r.status_code} - {r.text[:100]}')
        except Exception as e:
            print(f'GET {path}: ERROR - {e}')