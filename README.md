# stock-sync-audit

Audita si el **stock y el precio de una tienda online** coinciden con los de su **POS** (la fuente de la verdad) y propone qué corregir, sin tocar nada.

> Nace de un caso real: mantener sincronizados más de 2.300 productos entre Bsale (POS) y Jumpseller (e-commerce), con un agente de IA que ajusta SKU, vínculos, stock y fotos. Esta versión es una **demo genérica con datos ficticios**: no incluye datos ni detalles de ningún negocio.

## Qué detecta
| Hallazgo | Ejemplo | Acción propuesta |
|---|---|---|
| `stock_distinto` | web 20 vs POS 24 | igualar al POS |
| `precio_distinto` | web $2.990 vs POS $2.490 | igualar al POS |
| `activa_sin_stock_o_precio` | publicada con stock 0 | **ocultar**, nunca vender lo que no existe |
| `sku_repetido` | 2 variantes con el mismo SKU | sumar por ficha+SKU y confirmar |
| `huerfano` | SKU en la web que no existe en el POS | revisar vínculo; ocultar |
| `sin_sku` | variante sin SKU | asignar SKU |
| `sin_publicar` | stock en POS sin ficha web | crear ficha (con foto) |

## Uso
```bash
python -m sync_audit data/pos_stock.csv data/web_catalog.csv
python -m sync_audit pos.csv web.csv --fail-on-high   # útil en CI: falla si hay hallazgos altos
python -m pytest -q
```
Solo usa la biblioteca estándar de Python (≥ 3.10); pytest solo para las pruebas.

## Decisiones de diseño
- **Solo propone.** Un script que escribe stock en producción necesita revisión humana; aquí la salida es un reporte.
- **Ocultar, no borrar.** Borrar un producto pierde historial y vínculos; ocultar es reversible.
- **SKU normalizado** (`="00101"`, ceros a la izquierda, espacios): los exports de planillas rara vez coinciden tal cual.
- **SKU compartido** se detecta aparte: comparar variante por variante daría falsos positivos.

## Límites
Lee CSV; no se conecta a las APIs. Los formatos de columnas son los del ejemplo (`data/`).
