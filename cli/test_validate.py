"""python -m pytest cli/  — tests the deterministic checks, no API call needed."""
from extract_invoice import parse, validate

BASE = {
    "kalemler": [{"tutar": 1000.00}, {"tutar": 500.50}],
    "ara_toplam": 1500.50,
    "iskonto": 75.03,
    "kdv": 285.09,
    "genel_toplam": 1710.56,
}


def test_consistent_invoice_is_ok():
    assert validate(BASE)["durum"] == "OK"


def test_wrong_line_item_is_flagged():
    bad = {**BASE, "kalemler": [{"tutar": 1000.00}, {"tutar": 550.50}]}
    r = validate(bad)
    assert r["ara_toplam_tutuyor"] is False
    assert r["durum"] == "KONTROL ET"


def test_wrong_grand_total_is_flagged():
    assert validate({**BASE, "genel_toplam": 1800.00})["durum"] == "KONTROL ET"


def test_missing_discount_counts_as_zero():
    no_disc = {**BASE, "iskonto": None, "genel_toplam": 1785.59}
    assert validate(no_disc)["durum"] == "OK"


def test_rounding_tolerance():
    assert validate({**BASE, "genel_toplam": 1710.60})["durum"] == "OK"


def test_parse_strips_code_fences():
    assert parse('```json\n{"a": 1}\n```') == {"a": 1}
