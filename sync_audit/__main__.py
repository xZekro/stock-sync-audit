import argparse
import sys

from .core import audit, load_pos, load_web, render_report


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="sync_audit", description="Audita stock y precio POS vs web.")
    ap.add_argument("pos", help="CSV del POS (sku,nombre,stock,precio)")
    ap.add_argument("web", help="CSV de la web (ficha,variante,sku,stock,precio,estado)")
    ap.add_argument("--fail-on-high", action="store_true", help="código de salida 1 si hay hallazgos altos")
    args = ap.parse_args(argv)
    findings = audit(load_pos(args.pos), load_web(args.web))
    print(render_report(findings))
    if args.fail_on_high and any(f.severity == "alta" for f in findings):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
