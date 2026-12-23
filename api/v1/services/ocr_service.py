"""
Servicio OCR para extracción de datos de documentos de identidad peruanos.
Soporta DNI (Documento Nacional de Identidad) y Carné de Extranjería.

Motor principal: RapidOCR sobre ONNX Runtime (~150 MB de RAM), apto para
planes pequeños. Respaldo: EasyOCR (PyTorch) si RapidOCR no está instalado.

Las dependencias pesadas se importan de forma diferida para que la API
arranque sin cargar cientos de MB en memoria.
"""

from __future__ import annotations

import re
import sys
import unicodedata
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

# Motor OCR (singleton). Se prefiere RapidOCR/ONNX por su bajo consumo de RAM.
_engine = None
_engine_kind: Optional[str] = None


def get_ocr_engine() -> Tuple[str, Any]:
    """
    Devuelve (tipo, motor) inicializando el OCR una sola vez.

    Orden de preferencia:
    1. RapidOCR (ONNX Runtime): ~150 MB de RAM, ideal para planes pequeños.
    2. EasyOCR (PyTorch): respaldo local si RapidOCR no está instalado.
    """
    global _engine, _engine_kind
    if _engine is not None:
        return _engine_kind or "", _engine

    try:
        from rapidocr import RapidOCR

        logging.getLogger("RapidOCR").setLevel(logging.WARNING)
        with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            _engine = RapidOCR()
        logging.getLogger("RapidOCR").setLevel(logging.WARNING)
        _engine_kind = "rapidocr"
        logger.info("Motor OCR iniciado: RapidOCR (ONNX)")
        return _engine_kind, _engine
    except ImportError:
        logger.info("RapidOCR no disponible; probando EasyOCR...")
    except Exception as exc:  # modelos corruptos, onnxruntime roto, etc.
        logger.exception("No se pudo iniciar RapidOCR: %s", exc)
        raise OcrUnavailableError("No se pudo iniciar el motor OCR.") from exc

    try:
        import easyocr  # import diferido: carga PyTorch (~300 MB)

        with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            _engine = easyocr.Reader(["es", "en"], gpu=False, verbose=False)
        _engine_kind = "easyocr"
        logger.info("Motor OCR iniciado: EasyOCR (PyTorch)")
        return _engine_kind, _engine
    except ImportError as exc:
        raise OcrUnavailableError(
            "El motor OCR no está instalado en este servidor."
        ) from exc


def get_ocr_reader(languages: list = ['es', 'en']) -> Any:
    """Compatibilidad: devuelve el motor OCR activo."""
    return get_ocr_engine()[1]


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
    nacionalidad: Optional[str] = None
    categoria: Optional[str] = None
    raw_text: Optional[str] = None
    confidence: float = 0.0


# Etiquetas que delimitan el final de un campo cuando el OCR une todo en una línea
_FIELD_STOP = (
    r"(?:NOMBRES?|APELLIDOS?|FECHA(?:\s+DE)?\s*(?:NACIMIENTO|NAC|EMISION|EMI|EXPEDICION|EXP|REVALIDACION|REV|VENCIMIENTO|VEN)?"
    r"|SEXO|DOMICILIO|RESTRICCI[OÓ]NES?|RESTR|NACIONALIDAD|CLASE|CATEGOR[IÍ]A|DNI|DOCUMENTO|CARNE|CARNET"
    r"|LICENCIA|BREVETE|MINISTERIO|TRANSPORTES|COMUNICACIONES|MTC|PASAPORTE|PASSPORT"
    r"|N[UÚ]MERO|REPUBLICA|FIRMA|HUELLA)"
)


def _strip_accents(text: str) -> str:
    """Elimina tildes/diacríticos para facilitar la detección de palabras clave OCR."""
    return "".join(
        ch for ch in unicodedata.normalize("NFKD", text) if not unicodedata.combining(ch)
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
    Preprocesa la imagen para el OCR.
    - Corrige el canal alfa sobre fondo blanco
    - Reduce el tamaño si supera los 2000 px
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
    
    # Redimensionar si es muy grande (máx 1280px para reducir RAM/tiempo en planes de 512 MB)
    h, w = img_array.shape[:2]
    if max(h, w) > 1280:
        scale = 1280 / max(h, w)
        new_w, new_h = int(w * scale), int(h * scale)
        img_array = cv2.resize(img_array, (new_w, new_h), interpolation=cv2.INTER_AREA)
    
    return img_array


def _prepare_bgr(image_bytes: bytes) -> 'np.ndarray':
    """Imagen en formato BGR (el que espera RapidOCR/PaddleOCR)."""
    import cv2

    return cv2.cvtColor(preprocess_image(image_bytes), cv2.COLOR_RGB2BGR)


def extract_text_from_image(image_bytes: bytes) -> Tuple[str, float]:
    """
    Extrae texto de la imagen con el motor OCR disponible.
    Retorna (texto_completo, confianza_promedio)
    """
    kind, engine = get_ocr_engine()
    texts = []
    confidences = []

    with redirect_stdout(StringIO()), redirect_stderr(StringIO()):
        if kind == "rapidocr":
            result = engine(_prepare_bgr(image_bytes))
            raw_texts = getattr(result, "txts", None) or ()
            raw_scores = getattr(result, "scores", None) or ()
            for text, score in zip(raw_texts, raw_scores):
                score = float(score or 0.0)
                if text and score > 0.3:
                    texts.append(str(text))
                    confidences.append(score)
        else:
            results = engine.readtext(preprocess_image(image_bytes), detail=1, paragraph=False)
            for (_bbox, text, conf) in results:
                if conf > 0.3:
                    texts.append(text)
                    confidences.append(float(conf))

    if not texts:
        return "", 0.0

    full_text = " ".join(texts)
    avg_confidence = sum(confidences) / len(confidences)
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

    # Fallback: si no se detectaron etiquetas claras pero hay texto entre el DNI y la fecha de nacimiento,
    # intentar extraer apellidos/nombres por posición (formato típico DNI: DNI -> APELLIDOS -> NOMBRES -> FECHA NAC)
    if not data.apellidos or not data.nombres:
        _extract_names_by_position(text, data)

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


def _extract_names_by_position(text: str, data: DocumentData) -> None:
    """
    Fallback para extraer apellidos y nombres cuando las etiquetas no se detectan.
    Busca el texto entre el número de documento y la fecha de nacimiento.
    Formato esperado: ... DNI <apellidos> <nombres> FECHA NAC ...
    """
    import re
    text_upper = text.upper()
    
    # Encontrar posición del número de documento
    dni_match = re.search(r'\b(\d{8})\b', text_upper)
    if not dni_match:
        return
    dni_pos = dni_match.end()
    
    # Encontrar posición de la fecha de nacimiento
    fecha_match = re.search(r'(?:FECHA\s*NAC|NACIMIENTO|F\.?\s*NAC)', text_upper)
    if not fecha_match:
        return
    fecha_pos = fecha_match.start()
    
    # Texto entre DNI y fecha de nacimiento
    middle_text = text_upper[dni_pos:fecha_pos].strip()
    if not middle_text:
        return
    
    # Dividir en palabras y filtrar las que parecen etiquetas o ruido
    words = middle_text.split()
    # Filtrar palabras clave que no son parte del nombre
    noise_words = {'F', 'M', 'SEXO', 'DNI', 'PERU', 'REPUBLICA', 'DEL', 'DOCUMENTO', 'NACIONAL', 'DE', 'IDENTIDAD', 'FECHA', 'NAC', 'NACIMIENTO', 'F.', 'NAC.'}
    name_words = [w for w in words if w not in noise_words and len(w) > 1]
    
    if not name_words:
        return
    
    # Heurística: la primera mitad son apellidos, la segunda son nombres
    # En DNI peruano típico: APELLIDOS (1-2 palabras) + NOMBRES (1-3 palabras)
    mid = max(1, len(name_words) // 2)
    
    if not data.apellidos:
        data.apellidos = _normalize_person_name(" ".join(name_words[:mid]))
    if not data.nombres:
        data.nombres = _normalize_person_name(" ".join(name_words[mid:]))


def parse_carnet_extranjeria_text(text: str) -> DocumentData:
    """
    Parsea el texto extraído de un Carné de Extranjería.
    Formato típico:
    CARNE DE EXTRANJERIA
    NUMERO: 001234567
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
    text_upper = _strip_accents(text).upper()

    patterns = {
        'numero_documento': [
            r'(?:NUMERO|NRO\.?|N[°º]|CARNE|CARNET)[:\s]*((?=[A-Z0-9]*\d)[A-Z0-9]{8,12})\b',
            r'\b((?=[A-Z0-9]*\d)[A-Z0-9]{8,12})\b',  # Alfanumérico 8-12 chars con al menos un dígito
        ],
        'fecha_nacimiento': [
            r'(?:FECHA\s*(?:DE\s*)?NAC(?:IMIENTO)?|F\.?\s*NAC)[:\s]*(\d{2}[/\-]\d{2}[/\-]\d{4})',
        ],
        'sexo': [
            r'SEXO[:\s]*(MASCULINO|FEMENINO|[MF])\b',
        ],
        'fecha_emision': [
            r'(?:FECHA\s*(?:DE\s*)?EMI(?:SION)?|F\.?\s*EMI)[:\s]*(\d{2}[/\-]\d{2}[/\-]\d{4})',
        ],
        'fecha_vencimiento': [
            r'(?:FECHA\s*(?:DE\s*)?VEN(?:CIMIENTO)?|F\.?\s*VEN)[:\s]*(\d{2}[/\-]\d{2}[/\-]\d{4})',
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


def _normalize_common_fields(data: DocumentData) -> None:
    """Normaliza sexo y fechas DD/MM/YYYY en los datos extraídos."""
    if data.sexo:
        sexo = data.sexo.upper()
        if sexo in ['M', 'MASCULINO']:
            data.sexo = 'M'
        elif sexo in ['F', 'FEMENINO']:
            data.sexo = 'F'

    for date_field in ['fecha_nacimiento', 'fecha_emision', 'fecha_vencimiento']:
        value = getattr(data, date_field)
        if value:
            value = value.replace('-', '/')
            if re.match(r'\d{2}/\d{2}/\d{4}', value):
                setattr(data, date_field, value)
            else:
                setattr(data, date_field, None)


def parse_licencia_text(text: str) -> DocumentData:
    """
    Parsea el texto extraído de una licencia de conducir (brevete MTC) peruana.
    """
    data = DocumentData(tipo_documento="LICENCIA", numero_documento="")
    text_upper = _strip_accents(text).upper()

    patterns = {
        'numero_documento': [
            r'(?:N[°º]\s*(?:DE\s*)?LICENCIA|LICENCIA(?:\s+DE\s+CONDUCIR)?|BREVETE|NUMERO|NRO\.?)[:\s\-]*([A-Z]{1,2}\s*[-]?\s*\d{7,9}|\d{8})\b',
            r'\b([A-Z]\d{8})\b',
            r'\b([A-Z]{1,2}\d{7,9})\b',
            r'\b(\d{8})\b',
        ],
        'fecha_nacimiento': [
            r'(?:FECHA\s*(?:DE\s*)?NAC(?:IMIENTO)?|F\.?\s*NAC)[:\s]*(\d{2}[/\-]\d{2}[/\-]\d{4})',
        ],
        'sexo': [
            r'SEXO[:\s]*(MASCULINO|FEMENINO|[MF])\b',
        ],
        'fecha_emision': [
            r'(?:FECHA\s*(?:DE\s*)?(?:EXPEDICION|EXP|EMISION|EMI)|F\.?\s*(?:EXP|EMI))[:\s]*(\d{2}[/\-]\d{2}[/\-]\d{4})',
        ],
        'fecha_vencimiento': [
            r'(?:FECHA\s*(?:DE\s*)?(?:REVALIDACION|REV|VENCIMIENTO|VEN)|F\.?\s*(?:REV|VEN))[:\s]*(\d{2}[/\-]\d{2}[/\-]\d{4})',
        ],
    }

    for field, field_patterns in patterns.items():
        for pattern in field_patterns:
            match = re.search(pattern, text_upper, re.IGNORECASE | re.MULTILINE)
            if match:
                value = re.sub(r'\s+', '', match.group(1)) if field == 'numero_documento' else re.sub(r'\s+', ' ', match.group(1))
                value = value.strip(' .,:;-')
                if value:
                    setattr(data, field, value)
                break

    data.apellidos = _normalize_person_name(_extract_labeled_value(text, r'APELLIDOS?|APE'))
    data.nombres = _normalize_person_name(_extract_labeled_value(text, r'NOMBRES?|NOM'))
    data.categoria = _extract_labeled_value(text, r'CLASE\s+Y\s+CATEGOR[IÍ]A|CATEGOR[IÍ]A')
    data.domicilio = _extract_labeled_value(text, r'DOMICILIO|DOM')
    data.restrictivo = _extract_labeled_value(text, r'RESTRICCI[OÓ]NES?|RESTR')

    _normalize_common_fields(data)
    data.raw_text = text
    return data


def parse_pasaporte_text(text: str) -> DocumentData:
    """Parsea el texto básico extraído de un pasaporte."""
    data = DocumentData(tipo_documento="PASAPORTE", numero_documento="")
    text_upper = _strip_accents(text).upper()

    patterns = {
        'numero_documento': [
            r'(?:PASAPORTE|PASSPORT|NUMERO|NRO\.?|N[°º])[:\s\-]*((?=[A-Z0-9]*\d)[A-Z0-9]{6,12})\b',
            r'\b((?=[A-Z0-9]*\d)[A-Z0-9]{7,10})\b',
        ],
        'fecha_nacimiento': [
            r'(?:FECHA\s*(?:DE\s*)?NAC(?:IMIENTO)?|DATE\s+OF\s+BIRTH|F\.?\s*NAC)[:\s]*(\d{2}[/\-]\d{2}[/\-]\d{4})',
        ],
        'sexo': [
            r'(?:SEXO|SEX)[:\s]*(MASCULINO|FEMENINO|[MF])\b',
        ],
        'fecha_emision': [
            r'(?:FECHA\s*(?:DE\s*)?EMI(?:SION)?|DATE\s+OF\s+ISSUE)[:\s]*(\d{2}[/\-]\d{2}[/\-]\d{4})',
        ],
        'fecha_vencimiento': [
            r'(?:FECHA\s*(?:DE\s*)?VEN(?:CIMIENTO)?|DATE\s+OF\s+EXPIRY|EXPIRY)[:\s]*(\d{2}[/\-]\d{2}[/\-]\d{4})',
        ],
    }

    for field, field_patterns in patterns.items():
        for pattern in field_patterns:
            match = re.search(pattern, text_upper, re.IGNORECASE | re.MULTILINE)
            if match:
                value = re.sub(r'\s+', ' ', match.group(1)).strip(' .,:;')
                if value:
                    setattr(data, field, value)
                break

    data.apellidos = _normalize_person_name(_extract_labeled_value(text, r'APELLIDOS?|SURNAME'))
    data.nombres = _normalize_person_name(_extract_labeled_value(text, r'NOMBRES?|GIVEN\s+NAMES?'))
    data.nacionalidad = _extract_labeled_value(text, r'NACIONALIDAD|NATIONALITY')

    _normalize_common_fields(data)
    data.raw_text = text
    return data


def detect_document_type(text: str) -> str:
    """Detecta el tipo de documento (LICENCIA, CE, PASAPORTE, DNI o DESCONOCIDO)."""
    text_upper = _strip_accents(text).upper()

    # Verificar licencia antes que DNI porque la licencia peruana también indica "REPUBLICA DEL PERU".
    if (
        any(keyword in text_upper for keyword in [
            'LICENCIA DE CONDUCIR',
            'LICENCIA',
            'BREVETE',
            'MINISTERIO DE TRANSPORTES',
            'CLASE Y CATEGORIA',
            'REVALIDACION',
        ])
        or re.search(r'\bMTC\b', text_upper)
    ):
        return "LICENCIA"

    if any(keyword in text_upper for keyword in [
        'CARNE DE EXTRANJERIA',
        'CARNET DE EXTRANJERIA',
        'EXTRANJERIA',
        'CARNE DE EXT',
        'CARNET DE EXT',
        'MIGRACIONES',
    ]):
        return "CE"

    if any(keyword in text_upper for keyword in ['PASAPORTE', 'PASSPORT']):
        return "PASAPORTE"

    if (
        any(keyword in text_upper for keyword in ['REPUBLICA DEL PERU', 'DOCUMENTO NACIONAL'])
        or re.search(r'\bDNI\b', text_upper)
    ):
        return "DNI"

    if re.search(r'\b[A-Z]\d{8}\b', text_upper):
        return "LICENCIA"

    if re.search(r'\b\d{8}\b', text_upper):
        return "DNI"

    return "DESCONOCIDO"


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
        elif doc_type == "LICENCIA":
            data = parse_licencia_text(text)
        elif doc_type == "PASAPORTE":
            data = parse_pasaporte_text(text)
        elif doc_type == "DNI":
            data = parse_dni_text(text)
        else:
            data = DocumentData(
                tipo_documento="DESCONOCIDO",
                numero_documento="",
                raw_text=text,
            )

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
    """Valida formato de Carné de Extranjería (8-12 alfanumérico con al menos un dígito)."""
    cleaned = numero.strip().upper()
    return bool(re.match(r'^(?=[A-Z0-9]*\d)[A-Z0-9]{8,12}$', cleaned))


def validate_licencia(numero: str) -> bool:
    """Valida formato de licencia de conducir / brevete (6-15 alfanumérico/guion con al menos un dígito)."""
    cleaned = re.sub(r'\s+', '', numero).upper()
    return bool(re.match(r'^(?=[A-Z0-9\-]*\d)[A-Z0-9\-]{6,15}$', cleaned))


def validate_pasaporte(numero: str) -> bool:
    """Valida formato básico de pasaporte (6-12 alfanumérico con al menos un dígito)."""
    cleaned = numero.strip().upper()
    return bool(re.match(r'^(?=[A-Z0-9]*\d)[A-Z0-9]{6,12}$', cleaned))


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