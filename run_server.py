#!/usr/bin/env python
"""
Script para ejecutar el servidor FastAPI con el event loop correcto en Windows
"""
import sys
import asyncio

# Configurar event loop policy ANTES de importar uvicorn
if sys.platform == "win32":
    try:
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    except Exception:
        pass

import uvicorn

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info",
        loop="asyncio"  # Usar el event loop de asyncio configurado arriba
    )