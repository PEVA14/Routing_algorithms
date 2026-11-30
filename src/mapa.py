"""Carga (y guarda en caché) el mapa de calles desde OpenStreetMap.

Zona de estudio: alrededor del Tec de Monterrey campus Guadalajara (Zapopan, Jalisco).
"""
from pathlib import Path

import osmnx as ox

DIRECCION = "Tec de Monterrey campus Guadalajara, Zapopan, Jalisco, 45201, México"
DISTANCIA_M = 10000          # radio (en metros) del mapa descargado
DATA = Path(__file__).resolve().parent.parent / "data"
ARCHIVO_GRAFO = DATA / "grafo_gdl.graphml"
ARCHIVO_CRUDO = DATA / "grafo_gdl_crudo.graphml"
ARCHIVO_HOSPITALES = DATA / "hospitales.geojson"


def cargar_grafo():
    """Regresa el grafo dirigido (lat/lon) con longitudes, velocidades y tiempos."""
    DATA.mkdir(exist_ok=True)
    if ARCHIVO_GRAFO.exists():
        return ox.load_graphml(ARCHIVO_GRAFO)
    if ARCHIVO_CRUDO.exists():
        G = ox.load_graphml(ARCHIVO_CRUDO)
    else:
        G = ox.graph_from_address(DIRECCION, dist=DISTANCIA_M, network_type="drive")
        ox.save_graphml(G, ARCHIVO_CRUDO)
    # Nos quedamos con la componente fuertemente conexa más grande para que
    # siempre exista una ruta entre cualquier par de vértices.
    G = ox.truncate.largest_component(G, strongly=True)
    G = ox.add_edge_speeds(G)
    G = ox.add_edge_travel_times(G)
    ox.save_graphml(G, ARCHIVO_GRAFO)
    return G


def cargar_grafo_proyectado(G=None):
    """Proyecta el grafo a UTM (coordenadas planas en metros)."""
    if G is None:
        G = cargar_grafo()
    return ox.project_graph(G)
