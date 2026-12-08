"""
Limitador de peticiones en memoria (ventana deslizante).

Pensado para despliegues de una sola instancia, como el servicio web de Render.
Si algún día se ejecutan varias instancias, este límite debe moverse a un
almacén compartido (Redis) para que sea global.
"""
from __future__ import annotations

import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request, status


class SlidingWindowLimiter:
    """Permite como máximo `limit` eventos por clave dentro de `window_seconds`."""

    def __init__(self, limit: int, window_seconds: int):
        if limit < 1 or window_seconds < 1:
            raise ValueError("limit y window_seconds deben ser positivos")
        self.limit = limit
        self.window_seconds = window_seconds
        self._events: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str, *, now: float | None = None) -> None:
        """Registra un intento o lanza 429 si se superó el límite."""
        current = time.monotonic() if now is None else now
        events = self._events[key]
        cutoff = current - self.window_seconds

        while events and events[0] <= cutoff:
            events.popleft()

        if len(events) >= self.limit:
            retry_after = max(1, int(self.window_seconds - (current - events[0])))
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Demasiados intentos. Intente de nuevo más tarde.",
                headers={"Retry-After": str(retry_after)},
            )

        events.append(current)

        # Evita que el diccionario crezca sin control con IPs distintas.
        if len(self._events) > 10_000:
            self._prune(cutoff)

    def reset(self, key: str | None = None) -> None:
        """Limpia una clave (o todo el estado). Útil en pruebas."""
        if key is None:
            self._events.clear()
        else:
            self._events.pop(key, None)

    def _prune(self, cutoff: float) -> None:
        empty = [
            key for key, events in self._events.items()
            if not events or events[-1] <= cutoff
        ]
        for key in empty:
            self._events.pop(key, None)


def client_ip(request: Request) -> str:
    """IP del cliente, respetando el proxy de Render (X-Forwarded-For)."""
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",", 1)[0].strip()
    if request.client:
        return request.client.host
    return "unknown"
