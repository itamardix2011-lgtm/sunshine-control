"""Crea una cuenta y un movimiento temporal para probar el botón Salida."""
import json
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8000/api/v1"
CODE = "QATEST5555555"


def request(method: str, path: str, payload=None, token: str | None = None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    try:
        response = urllib.request.urlopen(req, timeout=90)
        body = response.read().decode()
        return response.status, json.loads(body) if body else None
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read().decode())


status, auth = request("POST", "/auth/register", {
    "username": "qa_salida_2026",
    "email": "qa.salida.2026@example.com",
    "nombre_completo": "QA Salida 2026",
    "password": "QaSalida2026!",
})
assert status in (201, 409), auth
status, auth = request("POST", "/auth/login", {
    "username": "qa_salida_2026",
    "password": "QaSalida2026!",
})
assert status == 200, auth
token = auth["access_token"]

status, catalog = request("POST", "/contenedores-carga", {"codigo": CODE}, token)
assert status in (201, 409), catalog
status, last = request("GET", "/registros-contenedores/chofer/74/ultimo", token=token)
assert status == 200, last

status, created = request("POST", "/registros-contenedores", {
    "fecha": "2026-12-03",
    "codigo_contenedor": CODE,
    "hora_ingreso": "23:25",
    "hora_salida": None,
    "motivo": "EXPORTACIÓN",
    "id_chofer": 74,
    "placa_tracto": last["placa_tracto"],
    "placa_carreta": last["placa_carreta"],
    "marca": last["marca"],
    "empresa_transportista": last["empresa_transportista"],
    "contenido": "MANGO FRESCO",
    "destino": "PORT HUENEME",
    "estado": "PATIO",
}, token)
print(json.dumps({"status": status, "id_registro": created.get("id_registro"), "codigo": created.get("codigo_contenedor"), "estado": created.get("estado")}, ensure_ascii=False))
assert status == 201, created
