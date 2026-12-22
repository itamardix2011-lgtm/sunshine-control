"""Pruebas de detección, parseo y validación OCR para múltiples documentos."""

from api.v1.services.ocr_service import (
    detect_document_type,
    parse_carnet_extranjeria_text,
    parse_dni_text,
    parse_licencia_text,
    parse_pasaporte_text,
    validate_carnet_extranjeria,
    validate_dni,
    validate_licencia,
    validate_pasaporte,
)


def test_detect_licencia_prioritizes_over_dni():
    text = (
        "REPUBLICA DEL PERU MINISTERIO DE TRANSPORTES Y COMUNICACIONES "
        "LICENCIA DE CONDUCIR N° Q45678901 APELLIDOS: PEREZ GOMEZ "
        "NOMBRES: CARLOS CLASE Y CATEGORIA: A-IIb "
        "FECHA DE EXPEDICION: 10/01/2022 FECHA DE REVALIDACION: 10/01/2032"
    )
    assert detect_document_type(text) == "LICENCIA"

    parsed = parse_licencia_text(text)
    assert parsed.tipo_documento == "LICENCIA"
    assert parsed.numero_documento == "Q45678901"
    assert parsed.apellidos == "Perez Gomez"
    assert parsed.nombres == "Carlos"
    assert parsed.categoria == "A-IIb"
    assert parsed.fecha_emision == "10/01/2022"
    assert parsed.fecha_vencimiento == "10/01/2032"
    assert validate_licencia(parsed.numero_documento)


def test_detect_and_parse_carnet_extranjeria_ignores_plain_words():
    text = (
        "CARNÉ DE EXTRANJERÍA NACIONALIDAD COLOMBIANA "
        "NUMERO: 001234567 APELLIDOS: LOPEZ DIAZ NOMBRES: ANA "
        "FECHA NAC: 20/07/1990 SEXO: F"
    )
    assert detect_document_type(text) == "CE"

    parsed = parse_carnet_extranjeria_text(text)
    assert parsed.tipo_documento == "CE"
    assert parsed.numero_documento == "001234567"
    assert parsed.apellidos == "Lopez Diaz"
    assert parsed.nombres == "Ana"
    assert parsed.sexo == "F"
    assert validate_carnet_extranjeria(parsed.numero_documento)
    assert not validate_carnet_extranjeria("EXTRANJERIA")


def test_detect_and_parse_dni():
    text = (
        "REPUBLICA DEL PERU DNI 45678901 "
        "APELLIDOS: RIVAS TORRES NOMBRES: LUIS "
        "FECHA NAC: 15/03/1992 SEXO: M"
    )
    assert detect_document_type(text) == "DNI"

    parsed = parse_dni_text(text)
    assert parsed.tipo_documento == "DNI"
    assert parsed.numero_documento == "45678901"
    assert parsed.apellidos == "Rivas Torres"
    assert parsed.nombres == "Luis"
    assert validate_dni(parsed.numero_documento)


def test_detect_and_parse_pasaporte():
    text = (
        "PASAPORTE REPUBLICA DEL PERU NUMERO: PE1234567 "
        "APELLIDOS: SILVA NOMBRES: MARIA "
        "FECHA NAC: 01/05/1995 SEXO: F"
    )
    assert detect_document_type(text) == "PASAPORTE"

    parsed = parse_pasaporte_text(text)
    assert parsed.tipo_documento == "PASAPORTE"
    assert parsed.numero_documento == "PE1234567"
    assert parsed.apellidos == "Silva"
    assert parsed.nombres == "Maria"
    assert validate_pasaporte(parsed.numero_documento)
    assert not validate_pasaporte("PASAPORTE")


def test_detect_unknown_text():
    assert detect_document_type("BOLETA DE VENTA SIN DOCUMENTO") == "DESCONOCIDO"


def test_detect_licencia_by_number_pattern_without_keyword():
    assert detect_document_type("Q45678901 JUAN PEREZ") == "LICENCIA"
