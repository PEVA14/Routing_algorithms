"""Algoritmos de búsqueda para el planeador de rutas.

Seis algoritmos se ejecutan con la librería SimpleAI (BFS, DFS, UCS, IDDFS,
Primero el mejor y A*). Para usarlos, el mapa se describe como un
`SearchProblem` (clase `ProblemaRuta`).

SimpleAI NO incluye búsqueda bidireccional, así que esa es implementación propia
(función `bidireccional`).

Todos los algoritmos reciben un objeto `Grafo` y regresan un diccionario con:
    ruta       -> lista de IDs de vértices desde el origen hasta el destino
    costo      -> longitud de la ruta en metros
    expandidos -> número de vértices expandidos
"""
import heapq
import math
import time

from simpleai.search import (SearchProblem, astar, breadth_first, depth_first, greedy,
                             iterative_limited_depth_first, uniform_cost)


class TiempoExcedido(Exception):
    pass


class Grafo:
    """Grafo dirigido como lista de adyacencia: {u: [(v, metros), ...]}.

    Si hay varias aristas paralelas u->v nos quedamos con la más corta.
    También guardamos los predecesores (necesarios para la búsqueda bidireccional)
    y las coordenadas planas (x, y) de cada vértice para la heurística.
    """

    def __init__(self, G_proyectado, peso="length"):
        self.sucesores = {n: {} for n in G_proyectado.nodes}
        self.predecesores = {n: {} for n in G_proyectado.nodes}
        self.tiempos = {}       # (u, v) -> segundos estimados de recorrido
        for u, v, datos in G_proyectado.edges(data=True):
            w = float(datos[peso])
            if v not in self.sucesores[u] or w < self.sucesores[u][v]:
                self.sucesores[u][v] = w
                self.predecesores[v][u] = w
                self.tiempos[(u, v)] = float(datos.get("travel_time", 0.0))
        self.sucesores = {u: list(d.items()) for u, d in self.sucesores.items()}
        self.predecesores = {u: list(d.items()) for u, d in self.predecesores.items()}
        self.xy = {n: (d["x"], d["y"]) for n, d in G_proyectado.nodes(data=True)}

    def h(self, a, b):
        """Heurística: distancia en línea recta (euclidiana) en metros.
        Es admisible porque ninguna calle es más corta que la línea recta."""
        (x1, y1), (x2, y2) = self.xy[a], self.xy[b]
        return math.hypot(x1 - x2, y1 - y2)

    def costo_ruta(self, ruta):
        total = 0.0
        for u, v in zip(ruta, ruta[1:]):
            total += dict(self.sucesores[u])[v]
        return total

    def tiempo_ruta(self, ruta):
        """Tiempo estimado (s) usando las velocidades de OSMnx."""
        return sum(self.tiempos[(u, v)] for u, v in zip(ruta, ruta[1:]))


# ----------------------------------------------------------------- utilidades
class _Reloj:
    """Lanza TiempoExcedido si un algoritmo tarda más de `limite` segundos."""

    def __init__(self, limite):
        self.fin = time.perf_counter() + limite if limite else None
        self.cuenta = 0

    def tic(self):
        self.cuenta += 1
        if self.fin and self.cuenta % 2000 == 0 and time.perf_counter() > self.fin:
            raise TiempoExcedido()


def _reconstruir(padres, destino):
    ruta = [destino]
    while padres[ruta[-1]] is not None:
        ruta.append(padres[ruta[-1]])
    ruta.reverse()
    return ruta


def _resultado(g, ruta, expandidos):
    if ruta is None:
        return dict(ruta=None, costo=math.inf, expandidos=expandidos)
    return dict(ruta=ruta, costo=g.costo_ruta(ruta), expandidos=expandidos)


# ------------------------------------------------- el mapa como problema SimpleAI
class ProblemaRuta(SearchProblem):
    """El mapa de calles descrito como problema de búsqueda de SimpleAI.

    - Estado:  el ID de un vértice (una esquina del mapa).
    - Acción:  tomar una calle que sale del vértice -> tupla (vecino, metros).
    - Costo:   los metros de esa calle.
    - Meta:    llegar al vértice destino.
    - Heurística: distancia en línea recta al destino.
    """

    def __init__(self, g, inicio, meta, reloj):
        super().__init__(initial_state=inicio)
        self.g = g
        self.meta = meta
        self.reloj = reloj
        self.expandidos = 0       # SimpleAI llama a actions() una vez por vértice expandido
        self.orden = []           # vértices en el orden en que se expandieron (para animarlo)

    def actions(self, state):
        self.expandidos += 1
        self.orden.append(state)
        self.reloj.tic()
        return self.g.sucesores[state]          # [(vecino, metros), ...]

    def result(self, state, action):
        vecino, _ = action
        return vecino

    def cost(self, state, action, state2):
        _, metros = action
        return metros

    def is_goal(self, state):
        return state == self.meta

    def heuristic(self, state):
        return self.g.h(state, self.meta)


def _con_simpleai(funcion_simpleai):
    """Convierte un algoritmo de SimpleAI en una función (g, inicio, meta, limite)
    que regresa el mismo diccionario que todos los demás algoritmos."""

    def algoritmo(g, inicio, meta, limite=None):
        problema = ProblemaRuta(g, inicio, meta, _Reloj(limite))
        # graph_search=True: SimpleAI recuerda los vértices ya visitados; sin esto
        # daría vueltas infinitas en las manzanas (el mapa tiene muchos ciclos).
        nodo = funcion_simpleai(problema, graph_search=True)
        ruta = [estado for _, estado in nodo.path()] if nodo else None
        r = _resultado(g, ruta, problema.expandidos)
        r["explorados"] = problema.orden
        return r

    algoritmo.__name__ = funcion_simpleai.__name__
    return algoritmo


bfs = _con_simpleai(breadth_first)
dfs = _con_simpleai(depth_first)
ucs = _con_simpleai(uniform_cost)
iddfs = _con_simpleai(iterative_limited_depth_first)
primero_el_mejor = _con_simpleai(greedy)
a_estrella = _con_simpleai(astar)


# ------------------------------------------ bidireccional (implementación propia)
def bidireccional(g, inicio, meta, limite=None):
    """Búsqueda bidireccional de costo uniforme (SimpleAI no la incluye).

    Un Dijkstra desde el origen (siguiendo aristas hacia adelante) y otro desde
    el destino (siguiendo aristas en reversa). Termina cuando las dos fronteras
    ya no pueden mejorar la mejor ruta encontrada."""
    reloj = _Reloj(limite)
    if inicio == meta:
        return _resultado(g, [inicio], 1)
    dist = [{inicio: 0.0}, {meta: 0.0}]
    padres = [{inicio: None}, {meta: None}]
    fronteras = [[(0.0, inicio)], [(0.0, meta)]]
    cerrados = [set(), set()]
    vecinos = [g.sucesores, g.predecesores]
    mejor, punto_union = math.inf, None
    expandidos = 0
    orden, lados = [], []        # orden de expansión y de qué lado salió cada vértice
    while fronteras[0] and fronteras[1]:
        if fronteras[0][0][0] + fronteras[1][0][0] >= mejor:
            break
        lado = 0 if fronteras[0][0][0] <= fronteras[1][0][0] else 1
        d, u = heapq.heappop(fronteras[lado])
        if u in cerrados[lado]:
            continue
        cerrados[lado].add(u)
        expandidos += 1
        orden.append(u)
        lados.append(lado)
        reloj.tic()
        otro = 1 - lado
        for v, w in vecinos[lado][u]:
            nd = d + w
            if nd < dist[lado].get(v, math.inf):
                dist[lado][v] = nd
                padres[lado][v] = u
                heapq.heappush(fronteras[lado], (nd, v))
            if v in dist[otro] and nd + dist[otro][v] < mejor:
                mejor, punto_union = nd + dist[otro][v], v
    if punto_union is None:
        r = _resultado(g, None, expandidos)
    else:
        ida = _reconstruir(padres[0], punto_union)
        vuelta = _reconstruir(padres[1], punto_union)   # punto_union ... meta (al revés)
        vuelta.reverse()
        r = _resultado(g, ida + vuelta[1:], expandidos)
    r["explorados"], r["lados"] = orden, lados
    return r


ALGORITMOS = {
    "BFS": bfs,
    "DFS": dfs,
    "UCS": ucs,
    "IDDFS": iddfs,
    "Bidireccional": bidireccional,
    "Primero el mejor": primero_el_mejor,
    "A*": a_estrella,
}


def resolver(g, nombre, inicio, meta, limite=None):
    """Ejecuta un algoritmo y mide su tiempo. Regresa dict con 'tiempo_s'."""
    t0 = time.perf_counter()
    try:
        r = ALGORITMOS[nombre](g, inicio, meta, limite)
        r["estado"] = "ok" if r["ruta"] else "sin ruta"
    except TiempoExcedido:
        r = dict(ruta=None, costo=math.inf, expandidos=None, estado="tiempo excedido")
    r["tiempo_s"] = time.perf_counter() - t0
    return r
