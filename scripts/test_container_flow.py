"""Prueba temporal de ingreso/salida de contenedor con datos QA identificados."""
import json
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8000/api/v1"
CODE = "QATEST9999999"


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


status, auth = request("POST", "/auth/login", {
    "username": "qa_contenedor_2026",
    "password": "QaContenedor2026!",
})
assert status == 200, auth
token = auth["access_token"]

status, last = request("GET", "/registros-contenedores/chofer/74/ultimo", token=token)
print("ULTIMO_CHOFER", status, {key: last.get(key) for key in ("placa_tracto", "placa_carreta", "marca", "empresa_transportista")})

status, catalog = request("POST", "/contenedores-carga", {"codigo": CODE}, token)
print("CATALOGO", status, catalog if status != 201 else catalog.get("codigo"))
assert status in (201, 409), catalog

payload = {
    "fecha": "2026-12-03",
    "codigo_contenedor": CODE,
    "hora_ingreso": "23:10",
    "hora_salida": None,
    "motivo": "EXPORTACIÓN",
    "id_chofer": 74,
    "conductor": None,
    "brevete": None,
    "placa_tracto": last["placa_tracto"],
    "placa_carreta": last["placa_carreta"],
    "marca": last["marca"],
    "empresa_transportista": last["empresa_transportista"],
    "guia_transportista": "GT-QA-999",
    "guia_sunshine": "GS-QA-999",
    "nave": "NAVE QA",
    "precinto_sunshine": "PS-QA-999",
    "precinto_senasa": "PSEN-QA-999",
    "precinto_aphis": "PAPH-QA-999",
    "contenido": "MANGO FRESCO",
    "destino": "PORT HUENEME",
    "observacion": "Registro temporal de validación",
    "estado": "PATIO",
    "nota_estado": None,
}
status, created = request("POST", "/registros-contenedores", payload, token)
print("INGRESO", status, created if status != 201 else {key: created.get(key) for key in ("id_registro", "codigo_contenedor", "estado")})
assert status == 201, created

payload["hora_salida"] = "23:20"
status, updated = request("PUT", f"/registros-contenedores/{created['id_registro']}", payload, token)
print("SALIDA", status, updated if status != 200 else {key: updated.get(key) for key in ("id_registro", "estado", "hora_salida", "guia_sunshine", "contenido", "destino")})
assert status == 200, updated
