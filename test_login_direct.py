#!/usr/bin/env python
"""Test login directly without HTTP server"""
import sys
sys.path.insert(0, r'C:\Users\ito_a\Downloads\Control_Sunshine')

from sqlalchemy import select
from database import init_sync_db, get_sync_session
from models.personas_vehiculos import Chofer
from core.security import verify_password, create_access_token, create_refresh_token
from core.dependencies import get_user_permissions

def test():
    # Use sync for simplicity
    init_sync_db()
    session = get_sync_session()
    
    try:
        # Find user
        stmt = select(Chofer).where(Chofer.brevete == 'ADMIN001')
        result = session.execute(stmt)
        chofer = result.scalar_one_or_none()
        
        if not chofer:
            raise AssertionError("User ADMIN001 not found")
        
        print(f"User found: {chofer.brevete}, activo: {chofer.activo}")
        print(f"Password hash: {chofer.password_hash[:50]}...")
        
        # Verify password
        password_ok = verify_password('SunshineAdmin2024!', chofer.password_hash)
        print(f"Password verification: {password_ok}")
        
        if not password_ok:
            raise AssertionError("Password verification failed")
        
        # Get roles and permissions
        roles = ["chofer"]
        if chofer.brevete == "ADMIN001":
            roles = ["superadmin"]
        permissions = get_user_permissions(roles)
        print(f"Roles: {roles}")
        print(f"Permissions: {permissions}")
        
        # Create tokens
        token_data = {
            "sub": str(chofer.id_chofer),
            "username": chofer.brevete,
            "roles": roles,
            "permissions": permissions,
        }
        
        access_token = create_access_token(token_data)
        refresh_token = create_refresh_token(token_data)
        
        print(f"Access token: {access_token[:50]}...")
        print(f"Refresh token: {refresh_token[:50]}...")
        assert access_token
        assert refresh_token
        print("SUCCESS!")
        
    except Exception:
        raise
    finally:
        session.close()