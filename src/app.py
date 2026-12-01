"""Interfaz web del proyecto: planeador de rutas + servicio de emergencias.

Ejecutar:   python src/app.py      y abrir http://127.0.0.1:8050
"""
import time
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory

import mapa
from busqueda import ALGORITMOS, Grafo, resolver
from coordenadas import Conversor
from emergencias import ServicioEmergencias
from kdtree import ArbolKD
from lugares import LUGARES

ALGORITMO_POR_DEFECTO = "A*"
LIMITE_S = 60
ESTATICOS = Path(__file__).resolve().parent / "static"

print("Cargando mapa...")
P = mapa.cargar_grafo_proyectado()
g = Grafo(P)
conv = Conversor(P.graph["crs"])
ids = list(P.nodes)
t0 = time.perf_counter()
arbol = ArbolKD([g.xy[n] for n in ids], ids)
print(f"Árbol KD construido en {time.perf_counter() - t0:.3f} s ({len(ids)} vértices)")
servicio = ServicioEmergencias(P, g, arbol)
VORONOI = servicio.regiones_geojson()
print(f"{len(servicio.hospitales)} hospitales, Voronoi listo.")

app = Flask(__name__, static_folder=None)


def vertice_cercano(lat, lon):
    t0 = time.perf_counter()
    x, y = conv.latlon_a_xy(lat, lon)
    nodo, d = arbol.mas_cercano((x, y))
    return nodo, d, (time.perf_counter() - t0) * 1000


def a_latlon(ruta):
    return [conv.xy_a_latlon(*g.xy[n]) for n in ruta]


@app.get("/")
def inicio():
    return send_from_directory(ESTATICOS, "index.html")


@app.get("/api/info")
def info():
    minx, miny, maxx, maxy = servicio.contorno.bounds
    sw = conv.xy_a_latlon(minx, miny)
    ne = conv.xy_a_latlon(maxx, maxy)
    return jsonify(algoritmos=list(ALGORITMOS), por_defecto=ALGORITMO_POR_DEFECTO,
                   limites=[sw, ne], vertices=len(ids),
                   lugares=[dict(nombre=n, lat=la, lon=lo) for n, la, lo in LUGARES])


@app.get("/api/hospitales")
def hospitales():
    return jsonify([dict(id=i, nombre=h["nombre"], lat=h["lat"], lon=h["lon"],
                         vlat=conv.xy_a_latlon(*g.xy[h["vertice"]])[0],
                         vlon=conv.xy_a_latlon(*g.xy[h["vertice"]])[1])
                    for i, h in enumerate(servicio.hospitales)])


@app.get("/api/voronoi")
def voronoi():
    return jsonify(VORONOI)


MAX_PUNTOS_EXPLORACION = 5000   # para la animación se manda a lo más esta cantidad de puntos


def _muestra(n, maximo=MAX_PUNTOS_EXPLORACION):
    """Índices repartidos parejo (conservando el orden) para quedarse con `maximo` de `n` elementos."""
    if n <= maximo:
        return range(n)
    paso = n / maximo
    return [int(i * paso) for i in range(maximo)]


def _exploracion(r):
    """Orden en que el algoritmo expandió los vértices, como [lat, lon] (muestreado)."""
    explorados = r.get("explorados") or []
    indices = _muestra(len(explorados))
    puntos = []
    for i in indices:
        lat, lon = conv.xy_a_latlon(*g.xy[explorados[i]])
        puntos.append([round(lat, 5), round(lon, 5)])
    lados = [r["lados"][i] for i in indices] if "lados" in r else None
    return puntos, lados


def _ejecutar(algoritmo, o, d):
    r = resolver(g, algoritmo, o, d, LIMITE_S)
    salida = dict(algoritmo=algoritmo, estado=r["estado"], tiempo_ms=r["tiempo_s"] * 1000,
                  expandidos=r["expandidos"])
    salida["exploracion"], salida["lados"] = _exploracion(r)
    if r["ruta"]:
        salida.update(distancia_m=r["costo"], tiempo_viaje_s=g.tiempo_ruta(r["ruta"]),
                      aristas=len(r["ruta"]) - 1, ruta=a_latlon(r["ruta"]))
    return salida


@app.post("/api/ruta")
def ruta():
    datos = request.get_json()
    o, d_o, t_o = vertice_cercano(*datos["origen"])
    d, d_d, t_d = vertice_cercano(*datos["destino"])
    algoritmos = list(ALGORITMOS) if datos.get("comparar") else [datos.get("algoritmo", ALGORITMO_POR_DEFECTO)]
    resultados = [_ejecutar(a, o, d) for a in algoritmos]
    return jsonify(origen=dict(vertice=o, dist_m=d_o, latlon=conv.xy_a_latlon(*g.xy[o])),
                   destino=dict(vertice=d, dist_m=d_d, latlon=conv.xy_a_latlon(*g.xy[d])),
                   t_kd_ms=t_o + t_d, resultados=resultados)


@app.post("/api/emergencia")
def emergencia():
    lat, lon = request.get_json()["punto"]
    r = servicio.atender(lat, lon)
    h = servicio.hospitales[r["hospital"]]
    # Segundos acumulados de viaje al llegar a cada vértice (para animar la ambulancia)
    acumulado = [0.0]
    for u, v in zip(r["ruta"], r["ruta"][1:]):
        acumulado.append(acumulado[-1] + g.tiempos[(u, v)])
    return jsonify(region=r["hospital"], hospital=h["nombre"], hospital_latlon=[h["lat"], h["lon"]],
                   origen_latlon=conv.xy_a_latlon(*g.xy[r["origen"]]), dist_origen_m=r["dist_origen_m"],
                   distancia_m=r["distancia_m"], tiempo_viaje_s=r["tiempo_viaje_s"],
                   t_total_ms=r["t_total_ms"], ruta=a_latlon(r["ruta"]), tiempos_s=acumulado)


if __name__ == "__main__":
    app.run(debug=False, port=8050)
