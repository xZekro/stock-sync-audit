# CLAUDE.md — stock-sync-audit

Herramienta de auditoría POS ↔ tienda web. Datos de ejemplo ficticios.

## Reglas (las mismas que sigo con un agente en una tienda real)
1. El POS es la verdad del stock y del precio.
2. La herramienta **solo propone**; nunca escribe en el POS ni en la web.
3. Nunca borrar: ocultar (`disabled`). Nunca activar con precio 0 o stock 0.
4. SKUs compartidos entre variantes se suman por ficha+SKU antes de comparar.
5. Toda regla nueva lleva su prueba en `tests/test_core.py`.

## Comandos
- `python -m pytest -q`
- `python -m sync_audit data/pos_stock.csv data/web_catalog.csv`
