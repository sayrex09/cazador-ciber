import argparse
import os
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description='Cazador Ciber: ofertas públicas y privadas de ciberseguridad para Perú.')
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1], help=argparse.SUPPRESS)
    sub = parser.add_subparsers(dest='comando')
    web = sub.add_parser('web', help='Abrir el panel local (opción predeterminada).')
    web.add_argument('--puerto', type=int, default=8766)
    web.add_argument('--sin-abrir', action='store_true')
    buscar = sub.add_parser('buscar', help='Buscar y exportar los resultados sin abrir el panel.')
    buscar.add_argument('--fuentes', nargs='+', choices=['practicas_publico','convocatorias','practicas_sunat','practicas_bbva','practicas_bcp','mef_practicas','servir','computrabajo','bumeran','getonbrd'], help='Limitar la búsqueda a estas fuentes.')
    sub.add_parser('certificados', help='Qué certificados o cursos piden los puestos y dónde conseguirlos.')
    sub.add_parser('cv', help='Comparar tu CV con lo que piden las ofertas y sugerir qué aprender.')
    args = parser.parse_args()
    if args.comando == 'buscar':
        from .motor import buscar as ejecutar
        resultado = ejecutar(args.root, fuentes=args.fuentes, progreso=lambda m: print(m, flush=True))
        print('\n' + str(resultado.get('resumen', {})))
        print(f'Resultados: {args.root / "data" / "resultado.json"}\nExcel: {args.root / "data" / "ofertas.csv"}')
        estados = [f.get('estado', '') for f in resultado.get('fuentes', [])]
        return 1 if estados and all(s in ('error', 'deshabilitada') for s in estados) else 0
    if args.comando == 'certificados':
        from .cv import CVNoDisponible
        from .certificados import ejecutar as ejecutar_cert
        try:
            a = ejecutar_cert(args.root)
        except CVNoDisponible as exc:
            print(f'No se pudo analizar: {exc}')
            return 1
        print(f"Ofertas analizadas: {a['ofertas_analizadas']}")
        for r in a['roles']:
            print(f"  {r['nombre']}: {r['ofertas']} ofertas, {r['con_requisito']} declaran formación")
        print(f"Informe: {args.root / 'data' / 'certificados.md'}")
        return 0
    if args.comando == 'cv':
        from .cv import CVNoDisponible, ejecutar
        try:
            a = ejecutar(args.root)
        except CVNoDisponible as exc:
            print(f'No se pudo analizar el CV: {exc}')
            return 1
        print(f"CV leído de: {a['cv']['fuente']}")
        for o in a['cv']['omitidas']:
            print(f"  (omitido {o['ruta']}: {o['motivo']})")
        print(f"Ofertas con descripción: {a['mercado']['con_descripcion']} de {a['mercado']['ofertas_total']}")
        print(f"Brechas: {len(a['brechas'])} · Observaciones: {len(a['observaciones'])}")
        print(f"Informe: {a['archivos']['md']}\nDatos: {a['archivos']['json']}")
        return 0
    from .web import iniciar
    iniciar(args.root, getattr(args, 'puerto', 8766), not getattr(args, 'sin_abrir', False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
