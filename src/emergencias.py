"""Componente 3: servicio de emergencias (ruta al hospital más cercano con Voronoi).

1. Se descargan hospitales y centros de salud de OpenStreetMap.
2. A cada uno se le asigna el vértice del grafo más cercano (árbol KD).
3. Con esos vértices se calcula el diagrama de Voronoi: cada región contiene
   todos los puntos del mapa cuyo hospital más cercano (en línea recta) es el
   mismo.
4. Dada una ubicación, se busca en qué región cae, y se traza la ruta con A*
   hasta el hospital de esa región.
"""
import heapq
import json
import math
import pickle
import time

import numpy as np
import osmnx as ox
from scipy.spatial import Voronoi
from shapely.geometry import MultiPoint, Point, Polygon, mapping
from shapely.ops import transform as shp_transform
from shapely.prepared import prep

import mapa
from busqueda import Grafo, a_estrella
from coordenadas import Conversor
from kdtree import ArbolKD

ETIQUETAS_SALUD = {"amenity": ["hospital", "clinic"], "healthcare": ["hospital", "centre", "clinic"]}
ARCHIVO_SALUD_CRUDO = mapa.DATA / "salud_crudo.pkl"
PALABRAS_SALUD = ("centro de salud", "cruz verde", "cruz roja", "imss", "issste", "unidad médica")
EXCLUIR = ("masaje",)


def _es_hospital_o_centro_de_salud(fila):
    nombre = str(fila.get("name")).lower()
    if any(p in nombre for p in EXCLUIR):
        return False
    if fila.get("amenity") == "hospital" or fila.get("healthcare") in ("hospital", "centre"):
        return True
    return any(p in nombre for p in PALABRAS_SALUD)   # clínicas públicas / centros de salud


# ------------------------------------------------------------ hospitales
def descargar_hospitales():
    """Descarga hospitales/centros de salud y los guarda en data/hospitales.geojson."""
    if mapa.ARCHIVO_HOSPITALES.exists():
        return json.load(open(mapa.ARCHIVO_HOSPITALES))
    if ARCHIVO_SALUD_CRUDO.exists():
        f = pickle.load(open(ARCHIVO_SALUD_CRUDO, "rb"))
    else:
        f = ox.features_from_address(mapa.DIRECCION, tags=ETIQUETAS_SALUD, dist=mapa.DISTANCIA_M)
        pickle.dump(f, open(ARCHIVO_SALUD_CRUDO, "wb"))
    hospitales = []
    for _, fila in f.iterrows():
        nombre = fila.get("name")
        if not isinstance(nombre, str) or not nombre.strip():
            continue                          # descartamos los que no tienen nombre
        if not _es_hospital_o_centro_de_salud(fila):
            continue
        c = fila.geometry.centroid
        tipo = fila.get("amenity") if isinstance(fila.get("amenity"), str) else fila.get("healthcare")
        hospitales.append(dict(nombre=nombre.strip(), tipo=str(tipo), lat=c.y, lon=c.x))
    # quitar duplicados (mismo nombre muy cerca)
    unicos = {}
    for h in hospitales:
        unicos.setdefault(h["nombre"].lower(), h)
    hospitales = sorted(unicos.values(), key=lambda h: h["nombre"])
    json.dump(hospitales, open(mapa.ARCHIVO_HOSPITALES, "w"), indent=1, ensure_ascii=False)
    return hospitales


# --------------------------------------------------------------- Voronoi
def voronoi_acotado(puntos, contorno):
    """Regiones de Voronoi (shapely Polygons) recortadas al `contorno`.

    scipy deja abiertas (infinitas) las regiones de los puntos del borde; para
    cerrarlas agregamos 4 puntos auxiliares muy lejanos y después recortamos.
    """
    pts = np.asarray(puntos, dtype=float)
    cx, cy = pts.mean(axis=0)
    lejos = 1e6
    auxiliares = [[cx - lejos, cy - lejos], [cx + lejos, cy - lejos],
                  [cx - lejos, cy + lejos], [cx + lejos, cy + lejos]]
    vor = Voronoi(np.vstack([pts, auxiliares]))
    regiones = []
    for i in range(len(pts)):
        indices = vor.regions[vor.point_region[i]]
        poligono = Polygon(vor.vertices[indices]).intersection(contorno)
        regiones.append(poligono)
    return regiones


class ServicioEmergencias:
    def __init__(self, P=None, g=None, arbol=None):
        self.P = P if P is not None else mapa.cargar_grafo_proyectado()
        self.g = g if g is not None else Grafo(self.P)
        self.conv = Conversor(self.P.graph["crs"])
        if arbol is None:
            ids = list(self.P.nodes)
            arbol = ArbolKD([self.g.xy[n] for n in ids], ids)
        self.arbol = arbol

        # Hospitales -> vértice más cercano
        hospitales = []
        vistos = set()
        for h in descargar_hospitales():
            x, y = self.conv.latlon_a_xy(h["lat"], h["lon"])
            nodo, d = self.arbol.mas_cercano((x, y))
            if nodo in vistos:        # dos hospitales en el mismo vértice
                continue
            vistos.add(nodo)
            hospitales.append(dict(h, x=x, y=y, vertice=nodo, dist_vertice_m=d))
        self.hospitales = hospitales
        self.vertices_hospital = {h["vertice"]: i for i, h in enumerate(hospitales)}

        # Contorno del mapa = envolvente convexa de todos los vértices
        self.contorno = MultiPoint(list(self.g.xy.values())).convex_hull
        sitios = [self.g.xy[h["vertice"]] for h in hospitales]
        self.regiones = voronoi_acotado(sitios, self.contorno)
        self._regiones_prep = [prep(r) for r in self.regiones]

    # ---------------------------------------------------------- consultas
    def region_de(self, x, y):
        """Índice del hospital cuya región de Voronoi contiene a (x, y)."""
        p = Point(x, y)
        for i, r in enumerate(self._regiones_prep):
            if r.covers(p):
                return i
        # fuera del contorno: el sitio más cercano en línea recta
        return min(range(len(self.hospitales)),
                   key=lambda i: math.dist((x, y), self.g.xy[self.hospitales[i]["vertice"]]))

    def atender(self, lat, lon):
        """Ruta desde (lat, lon) al hospital de su región de Voronoi."""
        t0 = time.perf_counter()
        x, y = self.conv.latlon_a_xy(lat, lon)
        i = self.region_de(x, y)
        t_region = time.perf_counter() - t0
        origen, d_origen = self.arbol.mas_cercano((x, y))
        hosp = self.hospitales[i]
        t1 = time.perf_counter()
        r = a_estrella(self.g, origen, hosp["vertice"])
        t_ruta = time.perf_counter() - t1
        return dict(hospital=i, nombre=hosp["nombre"], origen=origen, dist_origen_m=d_origen,
                    ruta=r["ruta"], distancia_m=r["costo"], tiempo_viaje_s=self.g.tiempo_ruta(r["ruta"]),
                    t_region_ms=t_region * 1000, t_ruta_ms=t_ruta * 1000,
                    t_total_ms=(time.perf_counter() - t0) * 1000)

    def hospital_mas_cercano_por_calle(self, origen):
        """Referencia para evaluar: Dijkstra desde `origen` hasta toparse con el
        primer vértice de hospital (el más cercano MANEJANDO)."""
        dist = {origen: 0.0}
        frontera = [(0.0, origen)]
        cerrados = set()
        while frontera:
            d, u = heapq.heappop(frontera)
            if u in cerrados:
                continue
            cerrados.add(u)
            if u in self.vertices_hospital:
                return self.vertices_hospital[u], d
            for v, w in self.g.sucesores[u]:
                if d + w < dist.get(v, math.inf):
                    dist[v] = d + w
                    heapq.heappush(frontera, (d + w, v))
        return None, math.inf

    # --------------------------------------------------- datos para la UI
    def regiones_geojson(self):
        a_lonlat = lambda x, y, z=None: self.conv._a_gps.transform(x, y)
        feats = []
        for i, (h, r) in enumerate(zip(self.hospitales, self.regiones)):
            feats.append(dict(type="Feature", properties=dict(id=i, nombre=h["nombre"]),
                              geometry=mapping(shp_transform(a_lonlat, r))))
        return dict(type="FeatureCollection", features=feats)

    def ruta_latlon(self, ruta):
        return [self.conv.xy_a_latlon(*self.g.xy[n]) for n in ruta]
