"""
Servicio OCR para extracción de datos de documentos de identidad peruanos.
Soporta DNI (Documento Nacional de Identidad) y Carné de Extranjería.

Las dependencias pesadas (EasyOCR / PyTorch / OpenCV) se importan de forma
diferida para que la API arranque sin cargar cientos de MB en memoria.
"""

from __future__ import annotations

import re
import sys
import logging
from typing import Optional, Dict, Any, Tuple
from dataclasses import dataclass
from io import BytesIO, StringIO
from contextlib import redirect_stdout, redirect_stderr

logger = logging.getLogger(__name__)


class OcrUnavailableError(RuntimeError):
    """El motor OCR no está instalado o no se pudo inicializar."""

# EasyOCR dibuja barras de progreso con caracteres Unicode que no existen en
# consolas Windows (cp1252). Si no se corrige, el proceso lanza
# UnicodeEncodeError y el OCR devuelve "ERROR". Forzamos UTF-8 tolerante.
for _stream in (sys.stdout, sys.stderr):
    try:
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # pragma: no cover - streams exóticos
        pass

# Inicializar reader de EasyOCR (solo una vez)
_reader = None

def get_ocr_reader(languages: list = ['es', 'en']) -> 'easyocr.Reader':
    """Obtiene o crea el reader de EasyOCR (singleton)."""
    global _reader
    if _reader is None:
        try:
            import easyocr  # import diferido: carga PyTorch (~300 MB)
        except ImportError as exc:
            raise OcrUnavailableError(
                "El motor OCR no está instalado en este servidor."
            ) from exc
        logger.info("Inicializando EasyOCR reader...")
        with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            _reader = easyocr.Reader(languages, gpu=False, verbose=False)
    return _reader


@dataclass
class DocumentData:
    """Datos extraídos de un documento de identidad."""
    tipo_documento: str  # "DNI" o "CE" (Carné de Extranjería)
    numero_documento: str
    nombres: Optional[str] = None
    apellidos: Optional[str] = None
    fecha_nacimiento: Optional[str] = None
    sexo: Optional[str] = None
    fecha_emision: Optional[str] = None
    fecha_vencimiento: Optional[str] = None
    domicilio: Optional[str] = None
    restrictivo: Optional[str] = None
    raw_text: Optional[str] = None
    confidence: float = 0.0


# Etiquetas que delimitan el final de un campo cuando EasyOCR une todo en una línea
_FIELD_STOP = (
    r"(?:NOMBRES?|APELLIDOS?|FECHA(?:\s+DE)?\s*(?:NACIMIENTO|NAC|EMISION|EMI|VENCIMIENTO|VEN)?"
    r"|SEXO|DOMICILIO|RESTRICCI[OÓ]N|RESTR|NACIONALIDAD|CATEGOR[IÍ]A|DNI|DOCUMENTO|CARNE|CARNET"
    r"|N[UÚ]MERO|REPUBLICA|FIRMA|HUELLA)"
)


def _extract_labeled_value(text: str, labels: str, stop: str = _FIELD_STOP) -> Optional[str]:
    """Extrae el valor de una etiqueta, deteniéndose en la siguiente etiqueta conocida."""
    pattern = rf"\b(?:{labels})\b\s*[:\-\.]?\s*(.+?)(?=\s+{stop}\b|$)"
    match = re.search(pattern, text, re.IGNORECASE)
    if not match:
        return None
    value = re.sub(r"\s+", " ", match.group(1)).strip(" .,:;-")
    return value or None


def _normalize_person_name(value: Optional[str]) -> Optional[str]:
    """Normaliza nombres en mayúsculas a formato título para mostrarlos en el formulario."""
    if not value:
        return value
    return value.title() if value.isupper() else value


def preprocess_image(image_bytes: bytes) -> 'np.ndarray':
    """
    Preprocesa la imagen para mejorar la precisión del OCR.
    - Convierte a escala de grises
    - Aumenta contraste
    - Reduce ruido
    """
    import numpy as np
    import cv2
    from PIL import Image

    # Cargar imagen
    img = Image.open(BytesIO(image_bytes))
    
    # Convertir a RGB si es RGBA
    if img.mode == 'RGBA':
        background = Image.new('RGB', img.size, (255, 255, 255))
        background.paste(img, mask=img.split()[3])
        img = background
    elif img.mode != 'RGB':
        img = img.convert('RGB')
    
    # Convertir a array numpy
    img_array = np.array(img)
    
    # Redimensionar si es muy grande (máx 2000px en el lado mayor)
    h, w = img_array.shape[:2]
    if max(h, w) > 2000:
        scale = 2000 / max(h, w)
        new_w, new_h = int(w * scale), int(h * scale)
        img_array = cv2.resize(img_array, (new_w, new_h), interpolation=cv2.INTER_AREA)
    
    return img_array


def extract_text_from_image(image_bytes: bytes) -> Tuple[str, float]:
    """
    Extrae texto de la imagen usando EasyOCR.
    Retorna (texto_completo, confianza_promedio)
    """
    reader = get_ocr_reader()
    img_array = preprocess_image(image_bytes)
    
    # Ejecutar OCR silenciando la salida (barras de progreso Unicode)
    with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
        results = reader.readtext(img_array, detail=1, paragraph=False)
    
    if not results:
        return "", 0.0
    
    # Combinar todo el texto
    texts = []
    confidences = []
    
    for (bbox, text, conf) in results:
        if conf > 0.3:  # Filtrar resultados con baja confianza
            texts.append(text)
            confidences.append(conf)
    
    full_text = " ".join(texts)
    avg_confidence = sum(confidences) / len(confidences) if confidences else 0.0
    
    return full_text, avg_confidence


def parse_dni_text(text: str) -> DocumentData:
    """
    Parsea el texto extraído de un DNI peruano.
    Formato típico:
    REPUBLICA DEL PERU
    DNI
    APELLIDOS: PEREZ GARCIA
    NOMBRES: JUAN CARLOS
    FECHA NAC: 15/03/1990
    SEXO: M
    FECHA EMI: 10/01/2020
    FECHA VEN: 10/01/2030
    DOMICILIO: AV. LOS ANDES 123, LIMA
    RESTR: NINGUNO
    """
    data = DocumentData(tipo_documento="DNI", numero_documento="")
    text_upper = text.upper()
    
    # Patrones para DNI peruano
    patterns = {
        'numero_documento': [
            r'\b(\d{8})\b',  # 8 dígitos
            r'DNI[:\s]*(\d{8})',
            r'DOCUMENTO[:\s]*(\d{8})',
        ],
        'fecha_nacimiento': [
            r'(?:FECHA\s*NAC|NACIMIENTO)[:\s]*(\d{2}[/\-]\d{2}[/\-]\d{4})',
            r'F\.?\s*NAC[:\s]*(\d{2}[/\-]\d{2}[/\-]\d{4})',
        ],
        'sexo': [
            r'SEXO[:\s]*([MF])',
            r'SEXO[:\s]*(MASCULINO|FEMENINO)',
        ],
        'fecha_emision': [
            r'(?:FECHA\s*EMI|EMISION)[:\s]*(\d{2}[/\-]\d{2}[/\-]\d{4})',
            r'F\.?\s*EMI[:\s]*(\d{2}[/\-]\d{2}[/\-]\d{4})',
        ],
        'fecha_vencimiento': [
            r'(?:FECHA\s*VEN|VENCIMIENTO)[:\s]*(\d{2}[/\-]\d{2}[/\-]\d{4})',
            r'F\.?\s*VEN[:\s]*(\d{2}[/\-]\d{2}[/\-]\d{4})',
        ],
    }
    
    # Buscar número de documento (8 dígitos) - el más largo que coincida
    dni_matches = re.findall(r'\b(\d{8})\b', text)
    if dni_matches:
        # Tomar el que parece más un DNI (8 dígitos, no fecha)
        for match in dni_matches:
            if not re.match(r'\d{2}[/\-]\d{2}[/\-]\d{4}', match):
                data.numero_documento = match
                break
    
    # Extraer cada campo
    for field, field_patterns in patterns.items():
        for pattern in field_patterns:
            match = re.search(pattern, text_upper, re.IGNORECASE | re.MULTILINE)
            if match:
                value = match.group(1).strip()
                # Limpiar valor
                value = re.sub(r'\s+', ' ', value)
                value = value.strip(' .,:;')
                if value:
                    setattr(data, field, value)
                break

    # Campos de texto libre: se cortan en la siguiente etiqueta conocida
    data.apellidos = _normalize_person_name(_extract_labeled_value(text, r'APELLIDOS?|APE'))
    data.nombres = _normalize_person_name(_extract_labeled_value(text, r'NOMBRES?|NOM'))
    data.domicilio = _extract_labeled_value(text, r'DOMICILIO|DOM')
    data.restrictivo = _extract_labeled_value(text, r'RESTRICCION|RESTR')

    # Normalizar sexo
    if data.sexo:
        sexo = data.sexo.upper()
        if sexo in ['M', 'MASCULINO']:
            data.sexo = 'M'
        elif sexo in ['F', 'FEMENINO']:
            data.sexo = 'F'
    
    # Normalizar fechas al formato DD/MM/YYYY
    for date_field in ['fecha_nacimiento', 'fecha_emision', 'fecha_vencimiento']:
        value = getattr(data, date_field)
        if value:
            # Convertir separadores a /
            value = value.replace('-', '/')
            # Validar formato DD/MM/YYYY
            if re.match(r'\d{2}/\d{2}/\d{4}', value):
                setattr(data, date_field, value)
            else:
                setattr(data, date_field, None)
    
    data.raw_text = text
    return data


def parse_carnet_extranjeria_text(text: str) -> DocumentData:
    """
    Parsea el texto extraído de un Carné de Extranjería.
    Formato típico:
    CARNE DE EXTRANJERIA
    NUMERO: 12345678
    APELLIDOS: SMITH JONES
    NOMBRES: JOHN MICHAEL
    NACIONALIDAD: ESTADOUNIDENSE
    FECHA NAC: 20/07/1985
    SEXO: M
    FECHA EMI: 05/03/2021
    FECHA VEN: 05/03/2024
    DOMICILIO: AV. SAN MARTIN 456, MIRAFLORES
    CATEGORIA: TRABAJADOR
    """
    data = DocumentData(tipo_documento="CE", numero_documento="")
    text_upper = text.upper()
    
    patterns = {
        'numero_documento': [
            r'(?:NUMERO|NÚMERO|CARNE|CARNET)[:\s]*([A-Z0-9]{8,12})',
            r'\b([A-Z0-9]{8,12})\b',  # Alphanumérico 8-12 chars
        ],
        'fecha_nacimiento': [
            r'(?:FECHA\s*NAC|NACIMIENTO)[:\s]*(\d{2}[/\-]\d{2}[/\-]\d{4})',
        ],
        'sexo': [
            r'SEXO[:\s]*([MF])',
        ],
        'fecha_emision': [
            r'(?:FECHA\s*EMI|EMISION)[:\s]*(\d{2}[/\-]\d{2}[/\-]\d{4})',
        ],
        'fecha_vencimiento': [
            r'(?:FECHA\s*VEN|VENCIMIENTO)[:\s]*(\d{2}[/\-]\d{2}[/\-]\d{4})',
        ],
    }
    
    for field, field_patterns in patterns.items():
        for pattern in field_patterns:
            match = re.search(pattern, text_upper, re.IGNORECASE | re.MULTILINE)
            if match:
                value = match.group(1).strip()
                value = re.sub(r'\s+', ' ', value)
                value = value.strip(' .,:;')
                if value:
                    setattr(data, field, value)
                break

    data.apellidos = _normalize_person_name(_extract_labeled_value(text, r'APELLIDOS?|APE'))
    data.nombres = _normalize_person_name(_extract_labeled_value(text, r'NOMBRES?|NOM'))
    data.nacionalidad = _extract_labeled_value(text, r'NACIONALIDAD')
    data.domicilio = _extract_labeled_value(text, r'DOMICILIO|DOM')
    data.categoria = _extract_labeled_value(text, r'CATEGORIA|CATEGORÍA')

    # Normalizar sexo
    if data.sexo:
        sexo = data.sexo.upper()
        if sexo in ['M', 'MASCULINO']:
            data.sexo = 'M'
        elif sexo in ['F', 'FEMENINO']:
            data.sexo = 'F'
    
    # Normalizar fechas
    for date_field in ['fecha_nacimiento', 'fecha_emision', 'fecha_vencimiento']:
        value = getattr(data, date_field)
        if value:
            value = value.replace('-', '/')
            if re.match(r'\d{2}/\d{2}/\d{4}', value):
                setattr(data, date_field, value)
            else:
                setattr(data, date_field, None)
    
    data.raw_text = text
    return data


def detect_document_type(text: str) -> str:
    """Detecta si es DNI o Carné de Extranjería basándose en el texto."""
    text_upper = text.upper()
    
    if any(keyword in text_upper for keyword in ['CARNE DE EXTRANJERIA', 'CARNET DE EXTRANJERIA', 'EXTRANJERIA', 'CARNE DE EXT', 'CARNET DE EXT']):
        return "CE"
    if any(keyword in text_upper for keyword in ['REPUBLICA DEL PERU', 'DNI', 'DOCUMENTO NACIONAL']):
        return "DNI"
    
    # Por defecto DNI
    return "DNI"


def process_document_image(image_bytes: bytes) -> DocumentData:
    """
    Procesa una imagen de documento y extrae los datos.
    Pipeline completo: preprocesamiento -> OCR -> Parseo.
    """
    try:
        # Extraer texto
        text, confidence = extract_text_from_image(image_bytes)
        
        if not text.strip():
            return DocumentData(
                tipo_documento="DESCONOCIDO",
                numero_documento="",
                raw_text="",
                confidence=0.0
            )
        
        # Detectar tipo de documento
        doc_type = detect_document_type(text)
        
        # Parsear según tipo
        if doc_type == "CE":
            data = parse_carnet_extranjeria_text(text)
        else:
            data = parse_dni_text(text)
        
        data.confidence = confidence
        return data
        
    except OcrUnavailableError:
        raise
    except Exception as e:
        logger.exception("Error procesando imagen: %s", e)
        return DocumentData(
            tipo_documento="ERROR",
            numero_documento="",
            raw_text=str(e),
            confidence=0.0
        )


# ============================================================
# VALIDACIONES ADICIONALES
# ============================================================

def validate_dni(numero: str) -> bool:
    """Valida formato de DNI peruano (8 dígitos)."""
    return bool(re.match(r'^\d{8}$', numero))


def validate_carnet_extranjeria(numero: str) -> bool:
    """Valida formato de Carné de Extranjería (8-12 alfanumérico)."""
    return bool(re.match(r'^[A-Z0-9]{8,12}$', numero.upper()))


def calculate_dni_check_digit(dni: str) -> int:
    """Calcula dígito de verificación de DNI (algoritmo M11)."""
    if len(dni) != 8 or not dni.isdigit():
        return -1
    
    weights = [2, 3, 4, 5, 6, 7, 2, 3]  # Pesos M11
    total = sum(int(d) * w for d, w in zip(dni, weights))
    remainder = total % 11
    return 11 - remainder if remainder > 1 else remainder


def validate_dni_with_check_digit(dni: str) -> bool:
    """Valida DNI incluyendo dígito de verificación."""
    if not validate_dni(dni):
        return False
    check_digit = calculate_dni_check_digit(dni[:7])
    return check_digit == int(dni[7])