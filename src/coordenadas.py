"""Conversión latitud/longitud (GPS, WGS84) <-> coordenadas planas del grafo (UTM).

El GPS entrega (lat, lon) en grados sobre un elipsoide. Para medir distancias con
la fórmula euclidiana necesitamos un sistema plano en metros. OSMnx proyecta el
grafo a la zona UTM correspondiente (Guadalajara -> UTM zona 13N, EPSG:32613), así
que usamos pyproj para aplicar exactamente la misma transformación a cualquier
posición dada por el usuario.
"""
from pyproj import Transformer


class Conversor:
    def __init__(self, crs_destino):
        # always_xy=True -> el orden es (lon, lat) / (x, y)
        self._a_plano = Transformer.from_crs("EPSG:4326", crs_destino, always_xy=True)
        self._a_gps = Transformer.from_crs(crs_destino, "EPSG:4326", always_xy=True)

    def latlon_a_xy(self, lat, lon):
        x, y = self._a_plano.transform(lon, lat)
        return x, y

    def xy_a_latlon(self, x, y):
        lon, lat = self._a_gps.transform(x, y)
        return lat, lon
