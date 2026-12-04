"""Auditoría de stock y precio entre un POS (verdad) y una tienda web.

Principio: el POS manda. La herramienta nunca modifica nada; solo propone acciones
y deja que una persona decida. Regla de seguridad: ante la duda, ocultar, no borrar.
"""
from __future__ import annotations

import csv
import re
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Finding:
    kind: str      # tipo de hallazgo
    sku: str
    detail: str    # qué se encontró
    action: str    # qué se propone (nunca se ejecuta solo)
    severity: str  # alta | media | baja


def norm_sku(raw: str) -> str:
    """Normaliza SKUs como ="00123" (export de planilla), espacios y ceros a la izquierda."""
    s = re.sub(r'^="?|"$', "", str(raw)).strip().upper().replace(" ", "")
    return s.lstrip("0")


def _int(value: str) -> int:
    value = str(value).strip().replace(".", "").replace("$", "")
    return int(value) if value else 0


def load_pos(path: str | Path) -> dict[str, dict]:
    """CSV del POS: sku,nombre,stock,precio -> {sku_normalizado: fila}."""
    out: dict[str, dict] = {}
    with open(path, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            key = norm_sku(row["sku"])
            if key:
                out[key] = {"sku": key, "nombre": row["nombre"],
                            "stock": _int(row["stock"]), "precio": _int(row["precio"])}
    return out


def load_web(path: str | Path) -> list[dict]:
    """CSV de la web: ficha,variante,sku,stock,precio,estado (active|disabled)."""
    rows = []
    with open(path, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            rows.append({"ficha": row["ficha"], "variante": row["variante"],
                         "sku": row["sku"].strip(), "key": norm_sku(row["sku"]),
                         "stock": _int(row["stock"]), "precio": _int(row["precio"]),
                         "estado": row["estado"].strip().lower()})
    return rows


def audit(pos: dict[str, dict], web: list[dict]) -> list[Finding]:
    findings: list[Finding] = []
    by_sku: dict[str, list[dict]] = defaultdict(list)

    for v in web:
        label = f'{v["ficha"]} / {v["variante"]}'
        if not v["key"]:
            findings.append(Finding(
                "sin_sku", "-", f"{label} no tiene SKU, no puede sincronizarse.",
                "Asignar el SKU del POS o dejarla oculta.", "media"))
            continue
        by_sku[v["key"]].append(v)
        if v["key"] not in pos:
            findings.append(Finding(
                "huerfano", v["sku"], f"{label}: el SKU no existe en el POS.",
                "Revisar el vínculo; ocultar hasta aclararlo (no borrar).", "alta"))

    for key, variants in by_sku.items():
        if len(variants) > 1:
            names = "; ".join(f'{v["ficha"]} / {v["variante"]}' for v in variants)
            findings.append(Finding(
                "sku_repetido", variants[0]["sku"],
                f"SKU compartido por {len(variants)} variantes ({names}); solo una se vincula.",
                "Sumar por ficha+SKU al auditar; confirmar si es intencional.", "media"))
        p = pos.get(key)
        if not p:
            continue
        active = [v for v in variants if v["estado"] == "active"]
        for v in variants:
            label = f'{v["ficha"]} / {v["variante"]}'
            if len(variants) == 1 and v["stock"] != p["stock"]:
                findings.append(Finding(
                    "stock_distinto", v["sku"],
                    f"{label}: web {v['stock']} vs POS {p['stock']}.",
                    f"Poner stock web = {p['stock']} (el POS manda).",
                    "alta" if v["estado"] == "active" else "baja"))
            if v["precio"] != p["precio"]:
                findings.append(Finding(
                    "precio_distinto", v["sku"],
                    f"{label}: web ${v['precio']:,} vs POS ${p['precio']:,}.".replace(",", "."),
                    f"Poner precio web = ${p['precio']:,}.".replace(",", "."), "alta"))
            if v["estado"] == "active" and (p["stock"] <= 0 or p["precio"] <= 0):
                findings.append(Finding(
                    "activa_sin_stock_o_precio", v["sku"],
                    f"{label} está activa pero el POS tiene stock {p['stock']} y precio {p['precio']}.",
                    "Ocultar (disabled). Nunca vender lo que no existe.", "alta"))
        if len(variants) > 1 and active:
            total = sum(v["stock"] for v in variants)
            if total != p["stock"]:
                findings.append(Finding(
                    "stock_distinto", variants[0]["sku"],
                    f"SKU repetido: suma web {total} vs POS {p['stock']}.",
                    "Decidir en qué variante queda el stock.", "media"))

    linked = set(by_sku)
    for key, p in pos.items():
        if key not in linked and p["stock"] > 0:
            findings.append(Finding(
                "sin_publicar", p["sku"],
                f'{p["nombre"]}: {p["stock"]} u. en POS y no aparece en la web.',
                "Crear la ficha (con foto) o confirmar que no se vende online.", "baja"))

    order = {"alta": 0, "media": 1, "baja": 2}
    return sorted(findings, key=lambda f: (order[f.severity], f.kind, f.sku))


def render_report(findings: list[Finding]) -> str:
    if not findings:
        return "# Auditoría de sincronización\n\nSin diferencias. 🎉\n"
    counts: dict[str, int] = defaultdict(int)
    for f in findings:
        counts[f.severity] += 1
    lines = ["# Auditoría de sincronización", "",
             f"Hallazgos: **{len(findings)}** "
             f"(alta {counts['alta']}, media {counts['media']}, baja {counts['baja']})", "",
             "| Severidad | Tipo | SKU | Detalle | Acción propuesta |", "|---|---|---|---|---|"]
    for f in findings:
        lines.append(f"| {f.severity} | {f.kind} | {f.sku} | {f.detail} | {f.action} |")
    lines += ["", "_Solo propone: no modifica ni el POS ni la tienda._", ""]
    return "\n".join(lines)
