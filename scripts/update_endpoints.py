#!/usr/bin/env python
"""
Script para actualizar automáticamente todos los endpoints para usar session_factory
"""
import os
import re
from pathlib import Path

ENDPOINTS_DIR = Path(r"C:\Users\ito_a\Downloads\Control_Sunshine\api\v1\endpoints")

# Patrones de reemplazo
REPLACEMENTS = [
    # Import
    (r'from database import get_async_session\n', 'from database import get_async_session_factory\n'),
    (r'from database import get_async_session, ', 'from database import get_async_session_factory, '),
    (r'from database import (.+), get_async_session\)', r'from database import \1, get_async_session_factory)'),
    
    # Dependency en parámetros
    (r'session: AsyncSession = Depends\(get_async_session\)', 'session_factory = Depends(get_async_session_factory)'),
    (r'session: AsyncSession = Depends\(get_db_session\)', 'session_factory = Depends(get_async_session_factory)'),
    
    # Funciones que usan session directamente -> agregar async with session_factory() as session:
    # Este es más complejo, requiere análisis del cuerpo de la función
]

def update_file(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read()
    
    original = content
    
    # Aplicar reemplazos simples
    for pattern, replacement in REPLACEMENTS:
        content = re.sub(pattern, replacement, content)
    
    # Reemplazos más complejos para funciones
    # Patrón: async def func(..., session: AsyncSession = Depends(get_async_session)):
    # Convertir a: async def func(..., session_factory = Depends(get_async_session_factory)):
    # Y envolver el cuerpo en: async with session_factory() as session:
    
    # Patrón para funciones que usan session directamente
    func_pattern = r'(async def \w+\([^)]*session: AsyncSession = Depends\(get_async_session\)[^)]*\):)'
    
    def replace_func(match):
        func_def = match.group(1)
        # Cambiar la firma
        new_def = func_def.replace(
            'session: AsyncSession = Depends(get_async_session)',
            'session_factory = Depends(get_async_session_factory)'
        )
        return new_def
    
    content = re.sub(func_pattern, replace_func, content)
    
    # Ahora envolver el cuerpo de la función en async with session_factory() as session:
    # Esto es más complejo, requiere parsing del AST
    
    if content != original:
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        return True
    return False

def main():
    updated = 0
    for filepath in ENDPOINTS_DIR.glob('*.py'):
        if update_file(filepath):
            print(f"Updated: {filepath.name}")
            updated += 1
    print(f"Total updated: {updated}")

if __name__ == '__main__':
    main()