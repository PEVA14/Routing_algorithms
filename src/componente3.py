"""Componente 3: evaluación del servicio de emergencias.

- Lista de hospitales y su vértice más cercano.
- Partición de Voronoi del mapa.
- Se prueban las 20 ubicaciones del componente 1 y 200 ubicaciones aleatorias:
  para cada una se obtiene el hospital de su región de Voronoi y la ruta con A*,
  y se compara contra el hospital que realmente está más cerca MANEJANDO.
"""
import json
import random
import statistics
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from shapely.geometry import Point

from emergencias import ServicioEmergencias
from lugares import LUGARES

RESULTADOS = Path(__file__).resolve().parent.parent / "results"
N_ALEATORIAS = 200
SEMILLA = 7


def evaluar(s, lat, lon, nombre=None):
    r = s.atender(lat, lon)
    ref_i, ref_d = s.hospital_mas_cercano_por_calle(r["origen"])
    return dict(lugar=nombre, lat=lat, lon=lon, hospital_voronoi=r["nombre"],
                distancia_ruta_m=r["distancia_m"], tiempo_viaje_min=r["tiempo_viaje_s"] / 60,
                aristas=len(r["ruta"]) - 1, t_region_ms=r["t_region_ms"], t_ruta_ms=r["t_ruta_ms"],
                t_total_ms=r["t_total_ms"], hospital_real=s.hospitales[ref_i]["nombre"],
                distancia_real_m=ref_d, coincide=(ref_i == r["hospital"]),
                ruta=r["ruta"])


def resumen(filas, titulo):
    coinciden = sum(f["coincide"] for f in filas)
    extras = [f["distancia_ruta_m"] - f["distancia_real_m"] for f in filas if not f["coincide"]]
    res = dict(n=len(filas), coinciden=coinciden, pct_coincide=100 * coinciden / len(filas),
               extra_prom_m=statistics.mean(extras) if extras else 0.0,
               extra_max_m=max(extras) if extras else 0.0,
               dist_prom_m=statistics.mean(f["distancia_ruta_m"] for f in filas),
               t_viaje_prom_min=statistics.mean(f["tiempo_viaje_min"] for f in filas),
               t_region_prom_ms=statistics.mean(f["t_region_ms"] for f in filas),
               t_ruta_prom_ms=statistics.mean(f["t_ruta_ms"] for f in filas),
               t_total_prom_ms=statistics.mean(f["t_total_ms"] for f in filas))
    print(f"\n== {titulo} ==")
    for k, v in res.items():
        print(f"  {k:18s} {v:.2f}" if isinstance(v, float) else f"  {k:18s} {v}")
    return res


def dibujar(s, ejemplos, archivo):
    fig, ax = plt.subplots(figsize=(10, 10))
    for u, vecinos in s.g.sucesores.items():
        x1, y1 = s.g.xy[u]
        for v, _ in vecinos:
            x2, y2 = s.g.xy[v]
            ax.plot([x1, x2], [y1, y2], color="#cfcfcf", lw=0.3, zorder=1)
    cmap = plt.get_cmap("tab20")
    for i, r in enumerate(s.regiones):
        geoms = getattr(r, "geoms", [r])
        for gm in geoms:
            x, y = gm.exterior.xy
            ax.fill(x, y, color=cmap(i % 20), alpha=0.18, zorder=2)
            ax.plot(x, y, color="#444", lw=0.8, zorder=3)
    hx = [s.g.xy[h["vertice"]][0] for h in s.hospitales]
    hy = [s.g.xy[h["vertice"]][1] for h in s.hospitales]
    ax.scatter(hx, hy, marker="P", s=70, color="#d62728", edgecolor="white", zorder=5, label="Hospital")
    for f in ejemplos:
        xs = [s.g.xy[n][0] for n in f["ruta"]]
        ys = [s.g.xy[n][1] for n in f["ruta"]]
        ax.plot(xs, ys, color="#1f4fd1", lw=2.2, zorder=4)
        ax.scatter([xs[0]], [ys[0]], color="#1f4fd1", s=30, zorder=6)
    ax.set_aspect("equal")
    ax.set_axis_off()
    ax.legend(loc="lower left")
    fig.tight_layout()
    fig.savefig(archivo, dpi=160)
    plt.close(fig)


def main():
    s = ServicioEmergencias()
    print(f"Hospitales / centros de salud: {len(s.hospitales)}")

    lugares = [evaluar(s, lat, lon, nombre) for nombre, lat, lon in LUGARES]
    for f in lugares:
        marca = "✓" if f["coincide"] else "✗"
        print(f" {marca} {f['lugar']:36s} -> {f['hospital_voronoi']:45s} {f['distancia_ruta_m']:7.0f} m "
              f"{f['tiempo_viaje_min']:5.1f} min  {f['t_total_ms']:6.2f} ms")

    rng = random.Random(SEMILLA)
    minx, miny, maxx, maxy = s.contorno.bounds
    aleatorias = []
    while len(aleatorias) < N_ALEATORIAS:
        x, y = rng.uniform(minx, maxx), rng.uniform(miny, maxy)
        if s.contorno.contains(Point(x, y)):
            lat, lon = s.conv.xy_a_latlon(x, y)
            aleatorias.append(evaluar(s, lat, lon))

    res_lugares = resumen(lugares, "20 lugares conocidos")
    res_aleat = resumen(aleatorias, f"{N_ALEATORIAS} ubicaciones aleatorias")

    RESULTADOS.mkdir(exist_ok=True)
    dibujar(s, lugares[:8], RESULTADOS / "mapa_voronoi.png")
    quitar = lambda fs: [{k: v for k, v in f.items() if k != "ruta"} for f in fs]
    json.dump(dict(hospitales=[{k: h[k] for k in ("nombre", "tipo", "lat", "lon", "vertice", "dist_vertice_m")}
                               for h in s.hospitales],
                   lugares=quitar(lugares), resumen_lugares=res_lugares,
                   resumen_aleatorias=res_aleat, aleatorias=quitar(aleatorias)),
              open(RESULTADOS / "componente3.json", "w"), indent=1, ensure_ascii=False, default=str)


if __name__ == "__main__":
    main()
