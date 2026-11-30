"""Implementación propia de 7 algoritmos de búsqueda sobre el grafo de calles.

Todos reciben un objeto `Grafo` y regresan un diccionario con:
    ruta       -> lista de IDs de vértices desde el origen hasta el destino
    costo      -> longitud de la ruta en metros
    expandidos -> número de vértices expandidos (sacados de la frontera)
"""
import heapq
import math
import time
from collections import deque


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
def _reconstruir(padres, destino):
    ruta = [destino]
    while padres[ruta[-1]] is not None:
        ruta.append(padres[ruta[-1]])
    ruta.reverse()
    return ruta


class _Reloj:
    """Lanza TiempoExcedido si un algoritmo tarda más de `limite` segundos."""

    def __init__(self, limite):
        self.fin = time.perf_counter() + limite if limite else None
        self.cuenta = 0

    def tic(self):
        self.cuenta += 1
        if self.fin and self.cuenta % 2000 == 0 and time.perf_counter() > self.fin:
            raise TiempoExcedido()


def _resultado(g, ruta, expandidos):
    if ruta is None:
        return dict(ruta=None, costo=math.inf, expandidos=expandidos)
    return dict(ruta=ruta, costo=g.costo_ruta(ruta), expandidos=expandidos)


# ------------------------------------------------------------- no informadas
def bfs(g, inicio, meta, limite=None):
    """Búsqueda en amplitud: encuentra la ruta con MENOS calles (aristas)."""
    reloj = _Reloj(limite)
    padres = {inicio: None}
    cola = deque([inicio])
    expandidos = 0
    while cola:
        u = cola.popleft()
        expandidos += 1
        reloj.tic()
        if u == meta:
            return _resultado(g, _reconstruir(padres, meta), expandidos)
        for v, _ in g.sucesores[u]:
            if v not in padres:
                padres[v] = u
                cola.append(v)
    return _resultado(g, None, expandidos)


def dfs(g, inicio, meta, limite=None):
    """Búsqueda en profundidad: encuentra ALGUNA ruta (normalmente muy larga)."""
    reloj = _Reloj(limite)
    padres = {inicio: None}
    pila = [inicio]
    visitados = set()
    expandidos = 0
    while pila:
        u = pila.pop()
        if u in visitados:
            continue
        visitados.add(u)
        expandidos += 1
        reloj.tic()
        if u == meta:
            return _resultado(g, _reconstruir(padres, meta), expandidos)
        for v, _ in g.sucesores[u]:
            if v not in visitados:
                padres[v] = u
                pila.append(v)
    return _resultado(g, None, expandidos)


def ucs(g, inicio, meta, limite=None):
    """Búsqueda de costo uniforme (Dijkstra): ruta de MENOR distancia."""
    reloj = _Reloj(limite)
    dist = {inicio: 0.0}
    padres = {inicio: None}
    frontera = [(0.0, inicio)]
    cerrados = set()
    expandidos = 0
    while frontera:
        d, u = heapq.heappop(frontera)
        if u in cerrados:
            continue
        cerrados.add(u)
        expandidos += 1
        reloj.tic()
        if u == meta:
            return _resultado(g, _reconstruir(padres, meta), expandidos)
        for v, w in g.sucesores[u]:
            nd = d + w
            if nd < dist.get(v, math.inf):
                dist[v] = nd
                padres[v] = u
                heapq.heappush(frontera, (nd, v))
    return _resultado(g, None, expandidos)


def iddfs(g, inicio, meta, limite=None):
    """Profundización iterativa: DFS limitada a profundidad 0, 1, 2, ...

    Para que no sea exponencial en un grafo con ciclos, en cada iteración se
    recuerda la menor profundidad con la que se llegó a cada vértice y sólo se
    vuelve a explorar si se llega con una profundidad menor.
    """
    reloj = _Reloj(limite)
    expandidos = 0
    profundidad = 0
    while True:
        mejor_prof = {inicio: 0}
        padres = {inicio: None}
        pila = [(inicio, 0)]
        quedan_mas = False          # ¿algún vértice quedó cortado por el límite?
        while pila:
            u, d = pila.pop()
            if d > mejor_prof.get(u, math.inf):
                continue
            expandidos += 1
            reloj.tic()
            if u == meta:
                return _resultado(g, _reconstruir(padres, meta), expandidos)
            if d == profundidad:
                quedan_mas = quedan_mas or bool(g.sucesores[u])
                continue
            for v, _ in g.sucesores[u]:
                if d + 1 < mejor_prof.get(v, math.inf):
                    mejor_prof[v] = d + 1
                    padres[v] = u
                    pila.append((v, d + 1))
        if not quedan_mas:
            return _resultado(g, None, expandidos)
        profundidad += 1


def bidireccional(g, inicio, meta, limite=None):
    """Búsqueda bidireccional de costo uniforme: un Dijkstra desde el origen
    (siguiendo aristas hacia adelante) y otro desde el destino (siguiendo
    aristas en reversa). Termina cuando las dos fronteras se encuentran y ya
    no se puede mejorar la mejor ruta encontrada."""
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
    while fronteras[0] and fronteras[1]:
        if fronteras[0][0][0] + fronteras[1][0][0] >= mejor:
            break
        lado = 0 if fronteras[0][0][0] <= fronteras[1][0][0] else 1
        d, u = heapq.heappop(fronteras[lado])
        if u in cerrados[lado]:
            continue
        cerrados[lado].add(u)
        expandidos += 1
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
        return _resultado(g, None, expandidos)
    ida = _reconstruir(padres[0], punto_union)
    vuelta = _reconstruir(padres[1], punto_union)   # punto_union ... meta (al revés)
    vuelta.reverse()
    return _resultado(g, ida + vuelta[1:], expandidos)


# ---------------------------------------------------------------- informadas
def primero_el_mejor(g, inicio, meta, limite=None):
    """Búsqueda voraz primero-el-mejor: expande siempre el vértice que se ve
    más cerca del destino en línea recta, sin importar lo ya recorrido."""
    reloj = _Reloj(limite)
    padres = {inicio: None}
    frontera = [(g.h(inicio, meta), inicio)]
    cerrados = set()
    expandidos = 0
    while frontera:
        _, u = heapq.heappop(frontera)
        if u in cerrados:
            continue
        cerrados.add(u)
        expandidos += 1
        reloj.tic()
        if u == meta:
            return _resultado(g, _reconstruir(padres, meta), expandidos)
        for v, _ in g.sucesores[u]:
            if v not in cerrados and v not in padres:
                padres[v] = u
                heapq.heappush(frontera, (g.h(v, meta), v))
    return _resultado(g, None, expandidos)


def a_estrella(g, inicio, meta, limite=None):
    """A*: f(n) = g(n) + h(n). Con heurística admisible encuentra la ruta óptima."""
    reloj = _Reloj(limite)
    dist = {inicio: 0.0}
    padres = {inicio: None}
    frontera = [(g.h(inicio, meta), 0.0, inicio)]
    cerrados = set()
    expandidos = 0
    while frontera:
        _, d, u = heapq.heappop(frontera)
        if u in cerrados:
            continue
        cerrados.add(u)
        expandidos += 1
        reloj.tic()
        if u == meta:
            return _resultado(g, _reconstruir(padres, meta), expandidos)
        for v, w in g.sucesores[u]:
            nd = d + w
            if nd < dist.get(v, math.inf):
                dist[v] = nd
                padres[v] = u
                heapq.heappush(frontera, (nd + g.h(v, meta), nd, v))
    return _resultado(g, None, expandidos)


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
