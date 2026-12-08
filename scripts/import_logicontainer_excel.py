"""Import historical LogiContainer movements without inventing container codes.

Run from the project root:
    py -3.14 scripts/import_logicontainer_excel.py path/to/export.xlsx --dry-run
    py -3.14 scripts/import_logicontainer_excel.py path/to/export.xlsx --apply

Run ``alembic upgrade head`` before applying the import.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import unicodedata
from collections import Counter
from datetime import date, datetime, time
from pathlib import Path
from typing import Any

from openpyxl import load_workbook
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from config import settings
from models.registro_contenedor import RegistroContenedor
from schemas.registros_contenedor import (
    normalize_fresh_content,
    normalize_motivo,
    normalize_transport_company,
)


FIELD_MAP = {
    "fecha": "fecha",
    "apellidos y nombres": "conductor",
    "brevete": "brevete",
    "placa tracto": "placa_tracto",
    "placa carreta": "placa_carreta",
    "marca": "marca",
    "hora ingreso": "hora_ingreso",
    "hora salida": "hora_salida",
    "empresa transportista": "empresa_transportista",
    "guia transportista n": "guia_transportista",
    "guia sunshine n": "guia_sunshine",
    "nave": "nave",
    "n precinto sunshine": "precinto_sunshine",
    "n precinto senasa": "precinto_senasa",
    "n precinto aphis": "precinto_aphis",
    "motivo": "motivo",
    "contenido": "contenido",
    "destino": "destino",
    "observacion": "observacion",
    "estado": "estado",
}
REQUIRED_HEADERS = {"fecha", "apellidos y nombres", "estado"}
STATE_MAP = {"en patio": "PATIO", "despachado": "DESPACHADO", "retenido": "RETENIDO"}


def normalize_header(value: Any) -> str:
    ascii_value = unicodedata.normalize("NFKD", str(value or "")).encode("ascii", "ignore").decode()
    normalized = re.sub(r"[^a-z0-9]+", " ", ascii_value.casefold()).strip()
    return re.sub(r"\s+", " ", normalized)


def cell_value(cell: Any) -> Any:
    value = cell.value
    if value is None:
        return None
    if isinstance(value, str):
        cleaned = value.strip()
        return cleaned or None
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    if isinstance(value, int) and re.fullmatch(r"0+", cell.number_format or ""):
        return str(value).zfill(len(cell.number_format))
    return value


def as_date(value: Any) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%m/%d/%Y"):
        try:
            return datetime.strptime(str(value).strip(), fmt).date()
        except ValueError:
            pass
    raise ValueError("fecha no válida")


def as_time(value: Any) -> time | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        return value.time().replace(second=0, microsecond=0)
    if isinstance(value, time):
        return value.replace(second=0, microsecond=0)
    for fmt in ("%H:%M:%S", "%H:%M", "%I:%M %p"):
        try:
            return datetime.strptime(str(value).strip(), fmt).time().replace(second=0, microsecond=0)
        except ValueError:
            pass
    raise ValueError("hora no válida")


def text_value(value: Any, upper: bool = False) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    if isinstance(value, float) and value.is_integer():
        text = str(int(value))
    if not text:
        return None
    return text.upper() if upper else text


def source_records(path: Path) -> list[dict[str, Any]]:
    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        sheet = workbook["CONTENEDORES"] if "CONTENEDORES" in workbook.sheetnames else workbook[workbook.sheetnames[0]]
        rows = sheet.iter_rows()
        header_cells = next(rows, None)
        if not header_cells:
            raise ValueError("El Excel no tiene encabezados.")
        headers = [normalize_header(cell_value(cell)) for cell in header_cells]
        missing = REQUIRED_HEADERS - set(headers)
        if missing:
            raise ValueError(f"Faltan columnas obligatorias: {', '.join(sorted(missing))}.")

        records: list[dict[str, Any]] = []
        for row_number, cells in enumerate(rows, start=2):
            raw = {header: cell_value(cells[index]) for index, header in enumerate(headers) if index < len(cells)}
            if not any(value is not None for value in raw.values()):
                continue
            mapped = {FIELD_MAP[key]: value for key, value in raw.items() if key in FIELD_MAP}
            try:
                mapped["fecha"] = as_date(mapped.get("fecha"))
                mapped["hora_ingreso"] = as_time(mapped.get("hora_ingreso"))
                mapped["hora_salida"] = as_time(mapped.get("hora_salida"))
                for key in set(mapped) - {"fecha", "hora_ingreso", "hora_salida", "estado"}:
                    mapped[key] = text_value(mapped[key], upper=key in {"placa_tracto", "placa_carreta"})
                mapped["contenido"] = normalize_fresh_content(mapped.get("contenido"))
                mapped["motivo"] = normalize_motivo(mapped.get("motivo"))
                mapped["empresa_transportista"] = normalize_transport_company(
                    mapped.get("empresa_transportista")
                )
                state = text_value(mapped.get("estado"))
                mapped["estado"] = STATE_MAP.get((state or "").casefold())
                if not mapped["estado"]:
                    raise ValueError("estado no reconocido")
                if mapped["estado"] == "DESPACHADO" and mapped["hora_salida"] is None:
                    raise ValueError("falta hora de salida para movimiento despachado")
            except (TypeError, ValueError) as exc:
                raise ValueError(f"Fila {row_number}: {exc}") from exc
            mapped["codigo_contenedor"] = None
            records.append(mapped)
        return records
    finally:
        workbook.close()


def fingerprint(values: dict[str, Any]) -> str:
    comparable = {key: value for key, value in values.items() if key != "codigo_contenedor"}
    serialized = {
        key: value.isoformat() if isinstance(value, (date, time, datetime)) else value
        for key, value in sorted(comparable.items())
    }
    return hashlib.sha256(json.dumps(serialized, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def existing_fingerprint(record: RegistroContenedor) -> str:
    return fingerprint({key: getattr(record, key) for key in FIELD_MAP.values()})


def run(path: Path, apply: bool) -> int:
    records = source_records(path)
    engine = create_engine(settings.database_url_sync, connect_args={"connect_timeout": 5})
    with Session(engine) as session:
        counts = Counter(existing_fingerprint(item) for item in session.scalars(select(RegistroContenedor)))
        source_seen: Counter[str] = Counter()
        pending = []
        for values in records:
            key = fingerprint(values)
            source_seen[key] += 1
            if source_seen[key] > counts[key]:
                pending.append(RegistroContenedor(**values))
    if apply and pending:
        with Session(engine) as session, session.begin():
            session.add_all(pending)
            session.flush()
    print(f"Filas válidas: {len(records)}")
    print(f"Movimientos nuevos: {len(pending)}")
    print(f"Códigos de contenedor vacíos: {len(pending)} (se muestran como 'Sin dato')")
    print("Modo:", "importación aplicada" if apply else "simulación; no se guardó nada")
    engine.dispose()
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("excel", type=Path, help="Ruta del Excel exportado desde LogiContainer")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--dry-run", action="store_true", help="Valida y cuenta, sin guardar")
    mode.add_argument("--apply", action="store_true", help="Guarda los movimientos en PostgreSQL")
    args = parser.parse_args()
    if not args.excel.is_file():
        parser.error(f"No existe el archivo: {args.excel}")
    try:
        return run(args.excel, args.apply)
    except Exception as exc:
        print(f"Importación detenida: {exc.__class__.__name__}. Revisa la conexión y migraciones de la base.", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
