"""Componente 1: búsqueda del vértice más cercano con árbol KD vs. búsqueda exhaustiva."""
import json
import time
from pathlib import Path

import osmnx as ox

import mapa
from coordenadas import Conversor
from kdtree import ArbolKD, busqueda_exhaustiva
from lugares import LUGARES

RESULTADOS = Path(__file__).resolve().parent.parent / "results"
REPETICIONES = 50   # cada búsqueda se repite para obtener un tiempo promedio estable


def main():
    G = mapa.cargar_grafo()
    P = mapa.cargar_grafo_proyectado(G)
    conv = Conversor(P.graph["crs"])
    ids = list(P.nodes)
    puntos = [(P.nodes[n]["x"], P.nodes[n]["y"]) for n in ids]
    print(f"Vértices en el grafo: {len(ids)}  |  CRS plano: {P.graph['crs']}")

    t0 = time.perf_counter()
    arbol = ArbolKD(puntos, ids)
    t_construccion = time.perf_counter() - t0
    print(f"Tiempo de construcción del árbol KD: {t_construccion:.4f} s\n")

    filas = []
    print(f"{'Lugar':38s} {'x':>11s} {'y':>12s} {'vértice':>12s} {'dist(m)':>8s} {'KD (ms)':>9s} {'Exh (ms)':>9s} {'xVeces':>7s}")
    for nombre, lat, lon in LUGARES:
        x, y = conv.latlon_a_xy(lat, lon)

        t0 = time.perf_counter()
        for _ in range(REPETICIONES):
            nodo_kd, d_kd = arbol.mas_cercano((x, y))
        t_kd = (time.perf_counter() - t0) / REPETICIONES

        t0 = time.perf_counter()
        for _ in range(REPETICIONES):
            nodo_ex, d_ex = busqueda_exhaustiva(puntos, ids, (x, y))
        t_ex = (time.perf_counter() - t0) / REPETICIONES

        # Verificación con la función de OSMnx
        nodo_ox = ox.distance.nearest_nodes(P, x, y)
        assert nodo_kd == nodo_ex == nodo_ox or abs(d_kd - d_ex) < 1e-6

        filas.append(dict(lugar=nombre, lat=lat, lon=lon, x=x, y=y, vertice=nodo_kd,
                          distancia_m=d_kd, t_kd_ms=t_kd * 1000, t_exhaustiva_ms=t_ex * 1000))
        print(f"{nombre:38s} {x:11.1f} {y:12.1f} {nodo_kd:12d} {d_kd:8.1f} {t_kd*1000:9.4f} {t_ex*1000:9.3f} {t_ex/t_kd:7.0f}")

    prom_kd = sum(f["t_kd_ms"] for f in filas) / len(filas)
    prom_ex = sum(f["t_exhaustiva_ms"] for f in filas) / len(filas)
    print(f"\nPromedio KD: {prom_kd:.4f} ms | Promedio exhaustiva: {prom_ex:.3f} ms | "
          f"KD es ~{prom_ex/prom_kd:.0f} veces más rápido")
    print(f"Las 20 búsquedas: KD {sum(f['t_kd_ms'] for f in filas):.3f} ms, "
          f"exhaustiva {sum(f['t_exhaustiva_ms'] for f in filas):.1f} ms "
          f"(+ {t_construccion*1000:.0f} ms de construir el árbol una sola vez)")

    RESULTADOS.mkdir(exist_ok=True)
    json.dump(dict(n_vertices=len(ids), crs=str(P.graph["crs"]), t_construccion_s=t_construccion,
                   repeticiones=REPETICIONES, consultas=filas),
              open(RESULTADOS / "componente1.json", "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
