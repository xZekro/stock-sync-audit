from sync_audit import audit, load_pos, load_web, render_report
from sync_audit.core import norm_sku

POS = load_pos("data/pos_stock.csv")
WEB = load_web("data/web_catalog.csv")
F = audit(POS, WEB)


def kinds(kind):
    return [f for f in F if f.kind == kind]


def test_norm_sku_handles_spreadsheet_format():
    assert norm_sku('="00101"') == norm_sku("101") == "101"


def test_stock_difference_detected():
    assert any(f.sku == "101" and "web 20 vs POS 24" in f.detail for f in kinds("stock_distinto"))


def test_price_difference_detected():
    assert [f.sku for f in kinds("precio_distinto")] == ["102"]


def test_active_with_zero_stock_is_flagged_for_hiding():
    f = kinds("activa_sin_stock_o_precio")
    assert [x.sku for x in f] == ["103"] and "disabled" in f[0].action


def test_shared_sku_flagged_not_compared_per_variant():
    assert [f.sku for f in kinds("sku_repetido")] == ["104"]
    assert not any(f.sku == "104" and f.kind == "stock_distinto" for f in F)


def test_missing_sku_and_orphan_and_unpublished():
    assert len(kinds("sin_sku")) == 1
    assert [f.sku for f in kinds("huerfano")] == ["199"]
    assert [f.sku for f in kinds("sin_publicar")] == ["106", "107"]


def test_never_suggests_deleting():
    assert not any("borrar" in f.action.lower() and "no borrar" not in f.action.lower() for f in F)


def test_report_has_table_and_disclaimer():
    r = render_report(F)
    assert "| Severidad |" in r and "no modifica" in r
