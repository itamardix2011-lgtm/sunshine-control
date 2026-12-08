#!/usr/bin/env python
"""
Test rápido de validación local de SUNSHINE CONTROL
Ejecuta: python scripts/test_local.py
"""
import asyncio
import sys
import httpx
from datetime import datetime, date, timedelta

BASE_URL = "http://localhost:8000"
API_PREFIX = "/api/v1"

async def test_health():
    """Test health check"""
    async with httpx.AsyncClient() as client:
        resp = await client.get(f"{BASE_URL}/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] in ("ok", "degraded")
        print(f"[OK] Health: {data['status']} - DB: {data['database']}")
        return data


async def test_auth_flow():
    """Test login + token"""
    async with httpx.AsyncClient() as client:
        # Login con admin por defecto (seed)
        resp = await client.post(
            f"{BASE_URL}{API_PREFIX}/auth/login",
            json={"username": "ADMIN001", "password": "SunshineAdmin2024!"}
        )
        if resp.status_code != 200:
            # Intentar con seed data
            resp = await client.post(
                f"{BASE_URL}{API_PREFIX}/auth/login",
                json={"username": "OPER001", "password": "Operador123!"}
            )
        
        if resp.status_code != 200:
            print(f"[WARN] Login falló (¿seed ejecutado?): {resp.status_code} - {resp.text}")
            return None
        
        data = resp.json()
        token = data["access_token"]
        print(f"[OK] Login OK - Token: {token[:20]}... - User: {data['user']['username']}")
        return token


async def test_catalogos(token):
    """Test catálogos"""
    headers = {"Authorization": f"Bearer {token}"}
    async with httpx.AsyncClient() as client:
        resp = await client.get(f"{BASE_URL}{API_PREFIX}/catalogos/tipos-vehiculo", headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) >= 2  # CAMIONETA, CAMION
        print(f"[OK] Catálogos: {len(data)} tipos vehículo")
        
        resp = await client.get(f"{BASE_URL}{API_PREFIX}/catalogos/categorias-vehiculo", headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        assert len(data) >= 3  # PLANTA, INTERNO, EXTERNO
        print(f"[OK] Catálogos: {len(data)} categorías")


async def test_vehiculos_crud(token):
    """Test CRUD vehículos"""
    headers = {"Authorization": f"Bearer {token}"}
    async with httpx.AsyncClient() as client:
        # Crear
        resp = await client.post(
            f"{BASE_URL}{API_PREFIX}/vehiculos",
            headers=headers,
            json={
                "id_tipo_vehiculo": 1,  # CAMIONETA
                "id_categoria": 1,      # PLANTA
                "placa": "TEST-001",
                "marca": "Toyota",
                "modelo": "Hilux"
            }
        )
        if resp.status_code == 409:
            print("[INFO] Vehículo TEST-001 ya existe")
            vehiculo_id = None
        else:
            assert resp.status_code == 201
            vehiculo = resp.json()
            vehiculo_id = vehiculo["id_vehiculo"]
            print(f"[OK] Vehículo creado: {vehiculo['placa']} (ID: {vehiculo_id})")
        
        # Listar
        resp = await client.get(f"{BASE_URL}{API_PREFIX}/vehiculos", headers=headers)
        assert resp.status_code == 200
        print(f"[OK] Listar vehículos: {len(resp.json())} items")
        
        return vehiculo_id


async def test_ingreso_salida_vehiculo(token, vehiculo_id):
    """Test ingreso + salida vehículo"""
    if not vehiculo_id:
        print("⏭️  Saltando ingreso/salida (sin vehículo)")
        return
    
    headers = {"Authorization": f"Bearer {token}"}
    async with httpx.AsyncClient() as client:
        # Ingreso
        resp = await client.post(
            f"{BASE_URL}{API_PREFIX}/ingresos/vehiculo",
            headers=headers,
            json={
                "id_vehiculo": vehiculo_id,
                "id_chofer": 1,
                "ingresado_en": datetime.now().isoformat(),
                "procedencia": "Planta Procesos",
                "observacion_condicion": "Buen estado general"
            }
        )
        if resp.status_code == 409:
            print("[INFO] Vehículo ya tiene ingreso abierto")
            return
        
        assert resp.status_code == 201
        ingreso = resp.json()
        ingreso_id = ingreso["id_ingreso"]
        print(f"[OK] Ingreso creado: ID {ingreso_id} - Estado: {ingreso['estado']}")
        
        # Verificar estado DENTRO
        resp = await client.get(f"{BASE_URL}{API_PREFIX}/vehiculos/{vehiculo_id}/estado", headers=headers)
        assert resp.status_code == 200
        estado = resp.json()
        assert estado["estado"] == "DENTRO"
        print(f"[OK] Estado vehículo: {estado['estado']}")
        
        # Salida
        await asyncio.sleep(0.5)  # Pequeña espera para timestamp
        resp = await client.post(
            f"{BASE_URL}{API_PREFIX}/salidas/vehiculo",
            headers=headers,
            json={
                "id_ingreso": ingreso_id,
                "id_chofer": 1,
                "salido_en": datetime.now().isoformat(),
                "destino": "Campo Norte"
            }
        )
        assert resp.status_code == 201
        salida = resp.json()
        print(f"[OK] Salida creada: ID {salida['id_salida']}")
        
        # Verificar estado FUERA
        resp = await client.get(f"{BASE_URL}{API_PREFIX}/vehiculos/{vehiculo_id}/estado", headers=headers)
        assert resp.status_code == 200
        estado = resp.json()
        assert estado["estado"] == "FUERA"
        print(f"[OK] Estado vehículo tras salida: {estado['estado']}")


async def test_patio_estados(token):
    """Test estados de patio"""
    headers = {"Authorization": f"Bearer {token}"}
    async with httpx.AsyncClient() as client:
        # Dashboard patio
        resp = await client.get(f"{BASE_URL}{API_PREFIX}/patio/dashboard", headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        print(f"[OK] Dashboard Patio: {data['total_en_patio']} en patio, {data['total_retenidos']} retenidos")
        
        # Estados disponibles
        resp = await client.get(f"{BASE_URL}{API_PREFIX}/patio/estados-disponibles", headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        estados = [e["value"] for e in data["estados"]]
        assert "EN_PATIO" in estados
        assert "EN_OBSERVACION" in estados
        assert "RETENIDO" in estados
        assert "DESPACHADO" in estados
        print(f"[OK] Estados patio disponibles: {', '.join(estados)}")


async def test_visitantes_porteria(token):
    """Test flujo portería visitantes"""
    headers = {"Authorization": f"Bearer {token}"}
    async with httpx.AsyncClient() as client:
        # Buscar visitante (creado en seed)
        resp = await client.get(f"{BASE_URL}{API_PREFIX}/visitantes/porteria/buscar/DNI/12345678", headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        print(f"[OK] Búsqueda visitante: {data.get('visitante', {}).get('nombre_completo', 'No encontrado')}")
        
        # Dashboard portería
        resp = await client.get(f"{BASE_URL}{API_PREFIX}/visitantes/porteria/dashboard", headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        print(f"[OK] Dashboard Portería: {data['visitas_programadas_hoy']} programadas, {data['visitas_en_planta']} en planta")


async def test_auditoria(token):
    """Test auditoría"""
    headers = {"Authorization": f"Bearer {token}"}
    async with httpx.AsyncClient() as client:
        resp = await client.get(f"{BASE_URL}{API_PREFIX}/auditoria", headers=headers)
        assert resp.status_code == 200
        data = resp.json()
        print(f"[OK] Auditoría: {len(data)} registros recientes")


async def main():
    print("[TEST] SUNSHINE CONTROL - Test Local")
    print("=" * 50)
    
    try:
        # Health
        await test_health()
        
        # Auth
        token = await test_auth_flow()
        if not token:
            print("\n❌ No se pudo obtener token. ¿Ejecutaste seed?")
            print("   Ejecuta: python scripts/seed.py")
            return 1
        
        # Tests funcionales
        await test_catalogos(token)
        vehiculo_id = await test_vehiculos_crud(token)
        await test_ingreso_salida_vehiculo(token, vehiculo_id)
        await test_patio_estados(token)
        await test_visitantes_porteria(token)
        await test_auditoria(token)
        
        print("\n" + "=" * 50)
        print("[SUCCESS] TODOS LOS TESTS PASARON")
        print("=" * 50)
        return 0
        
    except AssertionError as e:
        print(f"\n[FAIL] TEST FALLÓ: {e}")
        return 1
    except httpx.ConnectError:
        print("\n[FAIL] NO SE PUEDE CONECTAR A LA API")
        print("   ¿Está corriendo? Ejecuta: python -m uvicorn main:app --reload")
        return 1
    except Exception as e:
        print(f"\n[FAIL] ERROR INESPERADO: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))