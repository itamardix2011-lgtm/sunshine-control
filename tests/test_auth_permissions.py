from types import SimpleNamespace

from api.v1.endpoints.auth import RegisterRequest, get_user_roles_and_permissions
from core.dependencies import ROLE_PERMISSIONS, Permissions, get_user_permissions


def test_primary_admin_receives_all_permissions():
    roles, permissions = get_user_roles_and_permissions(
        SimpleNamespace(brevete="ADMIN001")
    )

    assert roles == ["superadmin"]
    expected_permissions = {
        value for name, value in vars(Permissions).items()
        if not name.startswith("_") and isinstance(value, str)
    }
    assert set(permissions) == expected_permissions


def test_regular_driver_does_not_receive_admin_permissions():
    roles, permissions = get_user_roles_and_permissions(
        SimpleNamespace(brevete="DRIVER001")
    )

    assert roles == ["chofer"]
    assert Permissions.USER_MANAGE not in permissions


NEW_OPERATIONAL_PERMISSIONS = [
    "audit:delete",
    "guia:update",
    "guia:delete",
    "ingreso_vehiculo:update",
    "ingreso_vehiculo:delete",
    "salida_vehiculo:update",
    "salida_vehiculo:delete",
    "ingreso_contenedor:update",
    "ingreso_contenedor:delete",
    "salida_contenedor:update",
    "salida_contenedor:delete",
    "precinto:update",
    "precinto:delete",
]


def test_new_operational_permissions_are_defined_for_admin_and_superadmin():
    defined = {
        value for name, value in vars(Permissions).items()
        if not name.startswith("_") and isinstance(value, str)
    }

    for permission in NEW_OPERATIONAL_PERMISSIONS:
        assert permission in defined
        assert permission in ROLE_PERMISSIONS["superadmin"]
        assert permission in ROLE_PERMISSIONS["admin"]
        assert permission in get_user_permissions(["admin"])


def test_public_register_request_ignores_client_role():
    payload = RegisterRequest(
        username="VIGILANTE01",
        email="vigilante@example.com",
        nombre_completo="Vigilante Uno",
        password="ClaveSegura123",
        rol="operador",
    )

    assert not hasattr(payload, "rol")

