"""Componente 2: evaluación de 7 algoritmos de búsqueda para el planeador de rutas.

Se eligen 5 parejas de vértices por categoría de distancia en línea recta
(< 1 km, 1-5 km, > 5 km) y se resuelve cada pareja con todos los algoritmos.
"""
import csv
import json
import random
import statistics
from pathlib import Path

import geopy.distance

import mapa
from busqueda import ALGORITMOS, Grafo, resolver

RESULTADOS = Path(__file__).resolve().parent.parent / "results"
CATEGORIAS = [("< 1 km", 200, 1000), ("1 - 5 km", 1000, 5000), ("> 5 km", 5000, 15000)]
PAREJAS_POR_CATEGORIA = 5
REPETICIONES = 3        # se reporta la mediana de 3 ejecuciones
LIMITE_S = 60           # tiempo máximo por algoritmo
SEMILLA = 2026


def distancia_geodesica(G, a, b):
    return geopy.distance.distance((G.nodes[a]["y"], G.nodes[a]["x"]),
                                   (G.nodes[b]["y"], G.nodes[b]["x"])).m


def elegir_parejas(G, rng):
    nodos = list(G.nodes)
    parejas = []
    for nombre, dmin, dmax in CATEGORIAS:
        encontradas = 0
        while encontradas < PAREJAS_POR_CATEGORIA:
            a = rng.choice(nodos)
            b = rng.choice(nodos)
            d = distancia_geodesica(G, a, b)
            if dmin <= d <= dmax:
                parejas.append((nombre, a, b, d))
                encontradas += 1
    return parejas


def main():
    G = mapa.cargar_grafo()                    # lat/lon (para geopy)
    P = mapa.cargar_grafo_proyectado(G)        # plano (para la heurística)
    g = Grafo(P)
    parejas = elegir_parejas(G, random.Random(SEMILLA))

    filas = []
    for i, (cat, a, b, d) in enumerate(parejas, 1):
        print(f"\nPareja {i} [{cat}] {a} -> {b}  (línea recta {d:.0f} m)")
        for nombre in ALGORITMOS:
            corridas = [resolver(g, nombre, a, b, LIMITE_S) for _ in range(REPETICIONES)]
            r = corridas[0]
            t = statistics.median(c["tiempo_s"] for c in corridas)
            fila = dict(pareja=i, categoria=cat, origen=a, destino=b, linea_recta_m=round(d, 1),
                        algoritmo=nombre, estado=r["estado"], tiempo_ms=t * 1000,
                        distancia_ruta_m=r["costo"] if r["ruta"] else None,
                        aristas=len(r["ruta"]) - 1 if r["ruta"] else None,
                        expandidos=r["expandidos"])
            filas.append(fila)
            dist = f"{fila['distancia_ruta_m']:.0f} m" if r["ruta"] else r["estado"]
            print(f"   {nombre:17s} {t*1000:10.2f} ms   ruta {dist:>12s}   expandidos {r['expandidos']}")

    RESULTADOS.mkdir(exist_ok=True)
    with open(RESULTADOS / "componente2.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0]))
        w.writeheader()
        w.writerows(filas)
    json.dump(filas, open(RESULTADOS / "componente2.json", "w"), indent=1, ensure_ascii=False)

    # Resumen: promedio por categoría y algoritmo
    print("\nRESUMEN (promedio de 5 parejas) - tiempo ms | % sobre la ruta óptima")
    for cat, _, _ in CATEGORIAS:
        print(f"\n{cat}")
        optimos = {f["pareja"]: f["distancia_ruta_m"] for f in filas
                   if f["categoria"] == cat and f["algoritmo"] == "UCS"}
        for nombre in ALGORITMOS:
            sub = [f for f in filas if f["categoria"] == cat and f["algoritmo"] == nombre]
            t = statistics.mean(f["tiempo_ms"] for f in sub)
            extra = statistics.mean(100 * (f["distancia_ruta_m"] / optimos[f["pareja"]] - 1)
                                    for f in sub if f["distancia_ruta_m"])
            print(f"   {nombre:17s} {t:10.2f} ms   +{extra:8.1f} %")


if __name__ == "__main__":
    main()
