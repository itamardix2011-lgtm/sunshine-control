import pytest

from schemas.registros_contenedor import (
    FRESH_CONTENT_CANONICAL,
    SAKURA_TRANSPORT_CANONICAL,
    normalize_fresh_content,
    normalize_transport_company,
)


@pytest.mark.parametrize(
    "value",
    ["MANGO FRESCO", "MANGO FRESCO.", "MANGO FRESCOS", "mango fresco"],
)
def test_fresh_content_uses_one_canonical_value(value):
    assert normalize_fresh_content(value) == FRESH_CONTENT_CANONICAL


def test_non_fresh_content_is_preserved():
    assert normalize_fresh_content("MANGO CONGELADO") == "MANGO CONGELADO"


@pytest.mark.parametrize(
    "value",
    ["SAKURA", "Transportes Sakura E.I.R.L", " sakura "],
)
def test_sakura_transport_uses_full_canonical_name(value):
    assert normalize_transport_company(value) == SAKURA_TRANSPORT_CANONICAL


def test_other_transport_company_is_preserved():
    assert normalize_transport_company("TRANSPORTES DEL NORTE EIRL") == "TRANSPORTES DEL NORTE EIRL"
