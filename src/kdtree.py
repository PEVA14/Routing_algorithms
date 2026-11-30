"""Árbol KD (implementación propia) para búsqueda del vecino más cercano en 2D.

Cada nodo del árbol guarda un punto (x, y) y divide el plano con una línea
vertical (eje 0 = x) u horizontal (eje 1 = y), alternando según la profundidad.
"""
import math


class NodoKD:
    __slots__ = ("punto", "dato", "eje", "izq", "der")

    def __init__(self, punto, dato, eje, izq, der):
        self.punto = punto   # (x, y)
        self.dato = dato     # información asociada (ej. ID del vértice OSM)
        self.eje = eje       # 0 -> x, 1 -> y
        self.izq = izq       # puntos con coordenada menor en el eje
        self.der = der       # puntos con coordenada mayor o igual en el eje


class ArbolKD:
    def __init__(self, puntos, datos):
        """puntos: lista de (x, y); datos: lista del mismo tamaño (IDs)."""
        elementos = list(zip(puntos, datos))
        self.raiz = self._construir(elementos, 0)
        self.n = len(elementos)

    def _construir(self, elementos, profundidad):
        if not elementos:
            return None
        eje = profundidad % 2
        elementos.sort(key=lambda e: e[0][eje])
        m = len(elementos) // 2           # la mediana se vuelve la raíz
        punto, dato = elementos[m]
        return NodoKD(
            punto, dato, eje,
            self._construir(elementos[:m], profundidad + 1),
            self._construir(elementos[m + 1:], profundidad + 1),
        )

    def mas_cercano(self, consulta):
        """Regresa (dato, distancia) del punto más cercano a `consulta`."""
        mejor = [None, math.inf]  # [nodo, distancia^2]

        def buscar(nodo):
            if nodo is None:
                return
            dx = consulta[0] - nodo.punto[0]
            dy = consulta[1] - nodo.punto[1]
            d2 = dx * dx + dy * dy
            if d2 < mejor[1]:
                mejor[0], mejor[1] = nodo, d2
            diff = consulta[nodo.eje] - nodo.punto[nodo.eje]
            cerca, lejos = (nodo.izq, nodo.der) if diff < 0 else (nodo.der, nodo.izq)
            buscar(cerca)
            # Sólo se revisa el otro lado si la línea divisoria está más cerca
            # que el mejor punto encontrado hasta ahora (poda).
            if diff * diff < mejor[1]:
                buscar(lejos)

        buscar(self.raiz)
        return mejor[0].dato, math.sqrt(mejor[1])


def busqueda_exhaustiva(puntos, datos, consulta):
    """Compara la consulta contra TODOS los puntos (O(n))."""
    mejor_i, mejor_d2 = -1, math.inf
    qx, qy = consulta
    for i, (x, y) in enumerate(puntos):
        d2 = (qx - x) ** 2 + (qy - y) ** 2
        if d2 < mejor_d2:
            mejor_i, mejor_d2 = i, d2
    return datos[mejor_i], math.sqrt(mejor_d2)
