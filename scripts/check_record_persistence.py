"""Comprueba persistencia inmediata de un movimiento temporal identificado."""
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import create_engine, text
from config import settings

BASE = "http://127.0.0.1:8000/api/v1"
CODE = "MSCU1234567"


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


status, auth = request("POST", "/auth/login", {"username": "qa_salida_2026", "password": "QaSalida2026!"})
assert status == 200, auth
token = auth["access_token"]
status, catalog = request("POST", "/contenedores-carga", {"codigo": CODE}, token)
assert status in (201, 409), catalog
status, last = request("GET", "/registros-contenedores/chofer/74/ultimo", token=token)
assert status == 200, last
status, created = request("POST", "/registros-contenedores", {
    "fecha": "2026-12-03",
    "codigo_contenedor": CODE,
    "hora_ingreso": "23:30",
    "motivo": "EXPORTACIÓN",
    "id_chofer": 74,
    "placa_tracto": last["placa_tracto"],
    "placa_carreta": last["placa_carreta"],
    "marca": last["marca"],
    "empresa_transportista": last["empresa_transportista"],
    "estado": "PATIO",
}, token)
print("CREATED", status, created)
assert status == 201, created

for delay in (0, 3, 8):
    time.sleep(delay)
    engine = create_engine(settings.database_url_sync)
    with engine.connect() as conn:
        rows = conn.execute(text("SELECT id_registro, estado FROM registros_contenedores WHERE codigo_contenedor = :code"), {"code": CODE}).fetchall()
        print(f"AFTER +{delay}s:", [tuple(row) for row in rows])
    engine.dispose()
