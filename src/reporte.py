"""Genera las gráficas y el reporte (Word) a partir de los resultados en /results.

Ejecutar después de componente1.py, componente2.py y componente3.py:
    python src/reporte.py
Después abrir Reporte_Proyecto.docx en Word, completar nombres/conclusiones y
exportar a PDF (Archivo > Guardar como > PDF).
"""
import json
import statistics
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt, RGBColor

RAIZ = Path(__file__).resolve().parent.parent
RES = RAIZ / "results"
SALIDA = RAIZ / "Reporte_Proyecto.docx"

# ---- Datos que deben completar los alumnos -------------------------------
INTEGRANTES = ["Danna Paola Sánchez Espinoza – A01641898",
               "Christian Gómez Castro – A01641386",
               "Pablo Gerardo Vargas Astorga – A01646661"]
MATERIA = "Análisis y diseño de algoritmos avanzados"
PROFESOR = "Omar Mendoza Montoya"
FECHA = "4 de diciembre de 2026"

c1 = json.load(open(RES / "componente1.json"))
c2 = json.load(open(RES / "componente2.json"))
c3 = json.load(open(RES / "componente3.json"))

ALGS = ["BFS", "DFS", "UCS", "IDDFS", "Bidireccional", "Primero el mejor", "A*"]
CATS = ["< 1 km", "1 - 5 km", "> 5 km"]
COLORES = {"BFS": "#e41a1c", "DFS": "#377eb8", "UCS": "#4daf4a", "IDDFS": "#984ea3",
           "Bidireccional": "#ff7f00", "Primero el mejor": "#a65628", "A*": "#f781bf"}
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})


# ============================================================== análisis C2
def optimo(pareja):
    return next(f["distancia_ruta_m"] for f in c2 if f["pareja"] == pareja and f["algoritmo"] == "UCS")


resumen2 = {}
for cat in CATS:
    for a in ALGS:
        sub = [f for f in c2 if f["categoria"] == cat and f["algoritmo"] == a]
        resumen2[(cat, a)] = dict(
            t=statistics.mean(f["tiempo_ms"] for f in sub),
            extra=statistics.mean(100 * (f["distancia_ruta_m"] / optimo(f["pareja"]) - 1) for f in sub),
            exp=statistics.mean(f["expandidos"] for f in sub),
            optimas=sum(abs(f["distancia_ruta_m"] - optimo(f["pareja"])) < 0.5 for f in sub))
parejas = sorted({(f["pareja"], f["categoria"], f["origen"], f["destino"], f["linea_recta_m"]) for f in c2})


# ================================================================ gráficas
def grafica_kd():
    q = c1["consultas"]
    fig, ax = plt.subplots(figsize=(9, 4))
    x = range(len(q))
    ax.bar([i - 0.2 for i in x], [f["t_kd_ms"] for f in q], 0.4, label="Árbol KD", color="#1f4fd1")
    ax.bar([i + 0.2 for i in x], [f["t_exhaustiva_ms"] for f in q], 0.4, label="Búsqueda exhaustiva", color="#d62728")
    ax.set_yscale("log")
    ax.set_ylabel("Tiempo por consulta (ms, escala log)")
    ax.set_xticks(list(x))
    ax.set_xticklabels([f["lugar"] for f in q], rotation=60, ha="right", fontsize=8)
    ax.legend()
    fig.tight_layout()
    fig.savefig(RES / "graf_kd.png", dpi=170)
    plt.close(fig)


def grafica_tiempos():
    fig, ax = plt.subplots(figsize=(9, 4.2))
    w = 0.12
    for j, a in enumerate(ALGS):
        xs = [i + (j - 3) * w for i in range(len(CATS))]
        ax.bar(xs, [resumen2[(c, a)]["t"] for c in CATS], w, label=a, color=COLORES[a])
    ax.set_yscale("log")
    ax.set_xticks(range(len(CATS)))
    ax.set_xticklabels([f"Distancia {c}" for c in CATS])
    ax.set_ylabel("Tiempo promedio (ms, escala log)")
    ax.legend(ncol=4, fontsize=8, loc="upper left")
    fig.tight_layout()
    fig.savefig(RES / "graf_tiempos.png", dpi=170)
    plt.close(fig)


def grafica_calidad():
    fig, axs = plt.subplots(1, 2, figsize=(9, 3.8))
    sin_dfs = [a for a in ALGS if a != "DFS"]
    w = 0.13
    for j, a in enumerate(sin_dfs):
        xs = [i + (j - 2.5) * w for i in range(len(CATS))]
        axs[0].bar(xs, [resumen2[(c, a)]["extra"] for c in CATS], w, label=a, color=COLORES[a])
    axs[0].set_xticks(range(len(CATS)))
    axs[0].set_xticklabels(CATS)
    axs[0].set_ylabel("% más larga que la ruta óptima")
    axs[0].set_title("Calidad de la ruta (sin DFS)", fontsize=10)
    axs[0].legend(fontsize=7)
    for j, a in enumerate(ALGS):
        xs = [i + (j - 3) * 0.12 for i in range(len(CATS))]
        axs[1].bar(xs, [resumen2[(c, a)]["exp"] for c in CATS], 0.12, color=COLORES[a])
    axs[1].set_yscale("log")
    axs[1].set_xticks(range(len(CATS)))
    axs[1].set_xticklabels(CATS)
    axs[1].set_ylabel("Vértices expandidos (log)")
    axs[1].set_title("Esfuerzo de búsqueda", fontsize=10)
    fig.tight_layout()
    fig.savefig(RES / "graf_calidad.png", dpi=170)
    plt.close(fig)


# ============================================================ utilidades docx
def tabla(doc, encabezados, filas, anchos=None, tam=8):
    t = doc.add_table(rows=1, cols=len(encabezados))
    t.style = "Light Grid Accent 1"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, h in enumerate(encabezados):
        celda = t.rows[0].cells[i]
        celda.text = ""
        r = celda.paragraphs[0].add_run(h)
        r.bold = True
        r.font.size = Pt(tam)
    for fila in filas:
        celdas = t.add_row().cells
        for i, v in enumerate(fila):
            celdas[i].text = ""
            r = celdas[i].paragraphs[0].add_run(str(v))
            r.font.size = Pt(tam)
            if i > 0:
                celdas[i].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.RIGHT
    if anchos:
        for fila in t.rows:
            for i, w in enumerate(anchos):
                fila.cells[i].width = Cm(w)
    doc.add_paragraph()
    return t


def figura(doc, archivo, ancho_cm, pie):
    doc.add_picture(str(archivo), width=Cm(ancho_cm))
    doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
    p = doc.add_paragraph(pie)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.runs[0].italic = True
    p.runs[0].font.size = Pt(9)


def ms(v):
    return f"{v:.4f}" if v < 0.01 else f"{v:.3f}" if v < 1 else f"{v:.2f}" if v < 100 else f"{v:.0f}"


# ================================================================== reporte
def generar():
    grafica_kd()
    grafica_tiempos()
    grafica_calidad()

    doc = Document()
    estilo = doc.styles["Normal"]
    estilo.font.name = "Calibri"
    estilo.font.size = Pt(11)
    for s in doc.sections:
        s.left_margin = s.right_margin = Cm(2.2)
        s.top_margin = s.bottom_margin = Cm(2)

    # ---------------------------------------------------------------- portada
    for _ in range(5):
        doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Planeador de rutas y servicio de emergencias\nsobre el mapa de Guadalajara–Zapopan")
    r.bold = True
    r.font.size = Pt(22)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run("Árboles KD · Algoritmos de búsqueda · Diagramas de Voronoi").font.size = Pt(13)
    for _ in range(4):
        doc.add_paragraph()
    for linea in [MATERIA, f"Profesor: {PROFESOR}", ""] + INTEGRANTES + ["", "Tecnológico de Monterrey, Campus Guadalajara", FECHA]:
        p = doc.add_paragraph(linea)
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_page_break()

    rc = c3["resumen_aleatorias"]
    rl = c3["resumen_lugares"]
    kd_prom = statistics.mean(f["t_kd_ms"] for f in c1["consultas"])
    ex_prom = statistics.mean(f["t_exhaustiva_ms"] for f in c1["consultas"])

    # ------------------------------------------------------- 1. Descripción
    doc.add_heading("1. Descripción de la aplicación", level=1)
    doc.add_paragraph(
        "Desarrollamos una aplicación que trabaja directamente sobre datos reales de OpenStreetMap. "
        "La zona de estudio es un radio de 10 km alrededor del Tecnológico de Monterrey, Campus "
        "Guadalajara, que cubre gran parte de Zapopan y el poniente de Guadalajara. El mapa se "
        "descargó con la librería OSMnx como un grafo dirigido de calles para automóvil (network_type = "
        "\"drive\"). Para garantizar que siempre exista una ruta entre cualquier par de puntos, se conservó "
        f"la componente fuertemente conexa más grande: {c1['n_vertices']:,} vértices (intersecciones) y "
        "61,677 aristas (tramos de calle con sentido de circulación). A cada arista se le agregó su "
        "velocidad estimada y su tiempo de recorrido.")
    doc.add_paragraph("La aplicación tiene tres componentes y una interfaz gráfica:")
    for titulo, texto in [
        ("Búsqueda del vértice más cercano. ",
         "Convierte una posición GPS (latitud, longitud) a coordenadas planas UTM y encuentra la intersección "
         "más cercana usando un árbol KD implementado por nosotros."),
        ("Planeador de rutas. ",
         "Compara siete algoritmos de búsqueda: seis con la librería SimpleAI (BFS, DFS, UCS, IDDFS, "
         "primero el mejor y A*) y la búsqueda bidireccional, que implementamos nosotros porque SimpleAI no "
         "la incluye. Elegimos A* como algoritmo por defecto."),
        ("Servicio de emergencias. ",
         f"Ubica {len(c3['hospitales'])} hospitales y centros de salud del mapa, divide el mapa en regiones de "
         "Voronoi (una por hospital) y, dada una ubicación, traza la ruta al hospital de su región."),
        ("Interfaz web. ",
         "Una página con mapa interactivo donde el usuario selecciona origen y destino con clics, elige el "
         "algoritmo, compara los siete, y en modo emergencias ve las regiones de Voronoi y la ruta al hospital."),
    ]:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(titulo).bold = True
        p.add_run(texto)
    doc.add_paragraph(
        "Herramientas: Python 3.12, OSMnx (descarga del mapa), pyproj (conversión de coordenadas), geopy "
        "(distancias geodésicas), SciPy (cálculo del diagrama de Voronoi), Shapely (recorte de polígonos), "
        "Flask y Leaflet (interfaz web), Matplotlib (gráficas) y SimpleAI (algoritmos de búsqueda). El árbol KD "
        "y la búsqueda bidireccional son implementación propia.")

    # ------------------------------------------------------------ 2. KD
    doc.add_heading("2. Componente 1: búsqueda optimizada con árbol KD", level=1)
    doc.add_heading("2.1 De latitud/longitud a coordenadas del grafo", level=2)
    doc.add_paragraph(
        "Un GPS entrega posiciones en latitud y longitud (grados sobre el elipsoide WGS84, código EPSG:4326). "
        "En esas unidades no se puede usar directamente la distancia euclidiana, porque un grado de longitud "
        "no mide lo mismo que un grado de latitud. Por eso OSMnx proyecta el grafo (ox.project_graph) al "
        "sistema UTM (Universal Transversal de Mercator) de la zona correspondiente; Guadalajara está en la "
        f"zona 13 norte ({c1['crs']}). En UTM cada punto tiene coordenadas (x, y) en metros sobre un plano, "
        "así que la distancia entre dos puntos es simplemente la fórmula de Pitágoras. Para convertir la "
        "posición del usuario aplicamos exactamente la misma proyección con la librería pyproj "
        "(transformación EPSG:4326 → EPSG:32613), y para mostrar resultados en el mapa usamos la "
        "transformación inversa.")
    doc.add_heading("2.2 Construcción del árbol KD", level=2)
    doc.add_paragraph(
        "El árbol KD (k = 2) se construye de forma recursiva: en cada nivel se ordenan los puntos por x o "
        "por y (alternando), el punto mediano se vuelve el nodo y las dos mitades forman los subárboles "
        "izquierdo y derecho. Para buscar el vecino más cercano se baja por el lado donde cae la consulta y "
        "sólo se revisa el otro lado si la línea divisoria está más cerca que el mejor punto encontrado "
        "(poda). Así, en promedio, sólo se revisan unas decenas de nodos en lugar de todos.")
    p = doc.add_paragraph()
    p.add_run(f"Tiempo de construcción del árbol con {c1['n_vertices']:,} vértices: ").bold = True
    p.add_run(f"{c1['t_construccion_s']*1000:.1f} ms ({c1['t_construccion_s']:.3f} s).")
    doc.add_heading("2.3 Resultados de las 20 búsquedas", level=2)
    doc.add_paragraph(
        f"Seleccionamos 20 lugares conocidos de la zona y obtuvimos sus coordenadas con geocodificación de "
        f"OpenStreetMap. Cada búsqueda se repitió {c1['repeticiones']} veces y se reporta el tiempo promedio "
        "de una búsqueda. En los 20 casos el árbol KD y la búsqueda exhaustiva encontraron exactamente el "
        "mismo vértice (también coincidió con la función nearest_nodes de OSMnx).")
    tabla(doc, ["Lugar", "Latitud", "Longitud", "Vértice OSM", "Dist. (m)", "KD (ms)", "Exhaustiva (ms)", "Veces más rápido"],
          [[f["lugar"], f"{f['lat']:.5f}", f"{f['lon']:.5f}", f["vertice"], f"{f['distancia_m']:.1f}",
            ms(f["t_kd_ms"]), ms(f["t_exhaustiva_ms"]), f"{f['t_exhaustiva_ms']/f['t_kd_ms']:.0f}×"]
           for f in c1["consultas"]],
          anchos=[4.2, 1.6, 1.9, 2.2, 1.3, 1.4, 1.8, 1.6], tam=7.5)
    figura(doc, RES / "graf_kd.png", 16, "Figura 1. Tiempo por consulta: árbol KD vs. búsqueda exhaustiva (escala logarítmica).")
    tot_kd = sum(f["t_kd_ms"] for f in c1["consultas"])
    tot_ex = sum(f["t_exhaustiva_ms"] for f in c1["consultas"])
    doc.add_paragraph(
        f"¿Hay una diferencia importante? Sí. En promedio una búsqueda con el árbol KD tardó {ms(kd_prom)} ms, "
        f"mientras que la exhaustiva tardó {ms(ex_prom)} ms: el árbol fue aproximadamente "
        f"{ex_prom/kd_prom:.0f} veces más rápido. La búsqueda exhaustiva es O(n) porque compara contra los "
        f"{c1['n_vertices']:,} vértices, mientras que el árbol KD es O(log n) en promedio. Construir el árbol "
        f"cuesta {c1['t_construccion_s']*1000:.0f} ms (O(n log² n) con nuestro método), pero se hace una sola "
        f"vez: con sólo estas 20 consultas el tiempo total de la exhaustiva ({tot_ex:.1f} ms) ya es similar al "
        f"de construir el árbol, y a partir de ahí cada consulta adicional es prácticamente gratis "
        f"({tot_kd:.2f} ms para las 20). En una aplicación real con miles de consultas, o con un mapa de "
        "millones de vértices, la diferencia es enorme.")

    # ------------------------------------------------------- 3. Búsqueda
    doc.add_heading("3. Componente 2: evaluación de algoritmos de búsqueda", level=1)
    doc.add_heading("3.1 Algoritmos implementados", level=2)
    doc.add_paragraph(
        "Para usar SimpleAI, el mapa se describe como un problema de búsqueda (clase SearchProblem): el "
        "estado es un vértice del grafo, las acciones son las calles que salen de él, el costo de una acción "
        "es la longitud de la calle en metros, la meta es llegar al vértice destino y la heurística es la "
        "distancia en línea recta. Todos se ejecutan con graph_search=True para no repetir vértices, porque "
        "el mapa tiene muchos ciclos. SimpleAI no ofrece búsqueda bidireccional, así que la programamos "
        "nosotros sobre la misma estructura del grafo.")
    for nombre, desc in [
        ("BFS (amplitud): ", "explora por niveles con una cola; encuentra la ruta con menos calles, no la más corta en metros."),
        ("DFS (profundidad): ", "explora con una pila hasta el fondo de cada camino; encuentra alguna ruta, sin ninguna garantía de calidad."),
        ("UCS (costo uniforme / Dijkstra): ", "expande siempre el vértice con menor distancia acumulada; garantiza la ruta más corta."),
        ("IDDFS (profundización iterativa): ", "repite DFS con límite de profundidad 0, 1, 2, … hasta encontrar el destino. Con graph_search=True no repite vértices dentro de cada iteración; esto evita que sea exponencial, pero a veces bloquea un vértice alcanzado primero por un camino largo y la ruta final tiene más calles de las necesarias."),
        ("Bidireccional (implementación propia): ", "corre una búsqueda de costo uniforme desde el origen (aristas hacia adelante) y otra desde el destino (aristas en reversa) hasta que se encuentran; también es óptima."),
        ("Primero el mejor (voraz): ", "expande el vértice que parece más cercano al destino según la heurística h(n), ignorando lo ya recorrido."),
        ("A*: ", "expande el vértice con menor f(n) = g(n) + h(n), es decir, distancia recorrida más distancia estimada que falta."),
    ]:
        p = doc.add_paragraph(style="List Bullet")
        p.add_run(nombre).bold = True
        p.add_run(desc)
    doc.add_paragraph(
        "El costo de cada arista es su longitud en metros. La heurística h(n) es la distancia en línea "
        "recta (euclidiana en coordenadas UTM) entre el vértice y el destino. Es admisible, porque ninguna "
        "ruta por calles puede ser más corta que la línea recta, y por eso A* encuentra la ruta óptima.")
    doc.add_heading("3.2 Metodología", level=2)
    doc.add_paragraph(
        "Se eligieron al azar (con semilla fija para que sea reproducible) 5 parejas de vértices en cada "
        "categoría de distancia en línea recta, medida con geopy: menos de 1 km, entre 1 y 5 km, y más de "
        "5 km. Cada pareja se resolvió con los siete algoritmos; cada ejecución se repitió 3 veces y se "
        "reporta la mediana del tiempo. Además del tiempo registramos la longitud de la ruta encontrada y "
        "el número de vértices expandidos. Todas las pruebas se corrieron en la misma computadora.")
    tabla(doc, ["Pareja", "Categoría", "Origen (ID OSM)", "Destino (ID OSM)", "Línea recta (m)", "Ruta óptima (m)"],
          [[p_[0], p_[1], p_[2], p_[3], f"{p_[4]:.0f}", f"{optimo(p_[0]):.0f}"] for p_ in parejas],
          anchos=[1.3, 2, 3, 3, 2.4, 2.4], tam=8)

    doc.add_heading("3.3 Resultados", level=2)
    doc.add_paragraph("Tiempo de ejecución (ms) de cada algoritmo en cada pareja:")
    tabla(doc, ["Pareja", "Cat."] + ALGS,
          [[p_[0], p_[1]] + [ms(next(f["tiempo_ms"] for f in c2 if f["pareja"] == p_[0] and f["algoritmo"] == a)) for a in ALGS]
           for p_ in parejas], tam=7.5)
    doc.add_paragraph("Longitud (m) de la ruta encontrada por cada algoritmo:")
    tabla(doc, ["Pareja", "Cat."] + ALGS,
          [[p_[0], p_[1]] + [f"{next(f['distancia_ruta_m'] for f in c2 if f['pareja'] == p_[0] and f['algoritmo'] == a):,.0f}" for a in ALGS]
           for p_ in parejas], tam=7.5)
    doc.add_paragraph("Resumen por categoría (promedio de las 5 parejas):")
    filas = []
    for c in CATS:
        for a in ALGS:
            r = resumen2[(c, a)]
            filas.append([c, a, ms(r["t"]), f"+{r['extra']:.1f} %", f"{r['optimas']}/5", f"{r['exp']:,.0f}"])
    tabla(doc, ["Categoría", "Algoritmo", "Tiempo prom. (ms)", "Ruta vs. óptima", "Rutas óptimas", "Vértices expandidos"],
          filas, anchos=[2.2, 3.2, 2.6, 2.6, 2.2, 3], tam=8)
    figura(doc, RES / "graf_tiempos.png", 16, "Figura 2. Tiempo promedio por algoritmo y categoría de distancia (escala logarítmica).")
    figura(doc, RES / "graf_calidad.png", 16, "Figura 3. Izquierda: qué tanto más larga es la ruta comparada con la óptima. Derecha: vértices expandidos.")

    doc.add_heading("3.4 Análisis y elección del algoritmo", level=2)
    L = lambda a, c="> 5 km": resumen2[(c, a)]
    for texto in [
        f"DFS es rápido para encontrar una ruta, pero la ruta es inservible: en promedio fue "
        f"{L('DFS', '< 1 km')['extra']:,.0f} % más larga que la óptima en distancias cortas (rutas de decenas de "
        "kilómetros para destinos a menos de 1 km), porque se adentra en un camino sin considerar hacia dónde va.",
        f"BFS e IDDFS encuentran la ruta con menos cuadras, no la de menos metros; sus rutas fueron, en promedio, hasta "
        f"{max(L('BFS', c)['extra'] for c in CATS):.0f} % más largas. Además IDDFS es por mucho el más lento "
        f"({ms(L('IDDFS')['t'])} ms en promedio para más de 5 km) porque repite la búsqueda completa en cada "
        "nuevo límite de profundidad.",
        f"Primero el mejor es el más rápido de todos ({ms(L('Primero el mejor')['t'])} ms y sólo "
        f"{L('Primero el mejor')['exp']:.0f} vértices expandidos en promedio para más de 5 km), pero como "
        f"ignora la distancia recorrida sus rutas fueron entre {min(L('Primero el mejor', c)['extra'] for c in CATS):.0f} % "
        f"y {max(L('Primero el mejor', c)['extra'] for c in CATS):.0f} % más largas que la óptima.",
        f"UCS, Bidireccional y A* encontraron la ruta óptima en las 15 parejas. A* fue el que menos trabajo "
        f"hizo: para más de 5 km expandió {L('A*')['exp']:,.0f} vértices en promedio, contra "
        f"{L('Bidireccional')['exp']:,.0f} de la bidireccional y {L('UCS')['exp']:,.0f} de UCS (unas "
        f"{L('UCS')['exp']/L('A*')['exp']:.0f} veces menos que UCS). La heurística de línea recta guía la "
        "búsqueda hacia el destino en lugar de crecer en círculo en todas direcciones.",
        f"En tiempo, la bidireccional fue la más rápida ({ms(L('Bidireccional')['t'])} ms contra "
        f"{ms(L('A*')['t'])} ms de A* y {ms(L('UCS')['t'])} ms de UCS para más de 5 km). Esta comparación no es "
        "pareja: A* y UCS corren dentro de SimpleAI, que crea un objeto por cada nodo y, con graph_search, "
        "revisa toda la frontera cada vez que agrega un vecino; la bidireccional es código propio sin ese "
        "costo extra. Entre los dos algoritmos que sí se ejecutan en igualdad de condiciones (ambos con "
        f"SimpleAI), A* fue unas {L('UCS')['t']/L('A*')['t']:.0f} veces más rápido que UCS.",
    ]:
        doc.add_paragraph(texto, style="List Bullet")
    p = doc.add_paragraph()
    p.add_run("Algoritmo elegido por defecto: A*. ").bold = True
    p.add_run("Siempre da la ruta más corta (igual que UCS y bidireccional) y es el algoritmo óptimo que "
              "menos vértices explora, con una ventaja que crece conforme aumenta la distancia del viaje. Su "
              "tiempo medido incluye el costo extra de SimpleAI; con la misma implementación sería también "
              "el más rápido de los óptimos, como lo muestra su ventaja sobre UCS.")

    # ------------------------------------------------------- 4. Emergencias
    doc.add_heading("4. Componente 3: servicio de emergencias", level=1)
    doc.add_heading("4.1 Hospitales y vértices", level=2)
    doc.add_paragraph(
        "Con OSMnx descargamos los elementos etiquetados como hospital (amenity=hospital, healthcare=hospital) "
        "y centro de salud (healthcare=centre), y además las clínicas públicas (centros de salud, IMSS, ISSSTE, "
        f"Cruz Verde). Tras quitar elementos sin nombre y duplicados quedaron {len(c3['hospitales'])} "
        "hospitales/centros de salud. A cada uno se le asignó su vértice más cercano con el árbol KD del "
        "componente 1.")
    tabla(doc, ["Hospital / centro de salud", "Tipo OSM", "Vértice", "Dist. al vértice (m)"],
          [[h["nombre"], h["tipo"], h["vertice"], f"{h['dist_vertice_m']:.0f}"] for h in c3["hospitales"]],
          anchos=[8.5, 2.2, 3, 2.8], tam=7.5)
    doc.add_heading("4.2 Partición de Voronoi", level=2)
    doc.add_paragraph(
        "Con las coordenadas UTM de los vértices de los hospitales calculamos el diagrama de Voronoi "
        "(SciPy). Cada región contiene todos los puntos del mapa cuyo hospital más cercano en línea recta "
        "es el mismo, es decir, es el \"área de influencia\" de ese hospital. Las regiones del borde son "
        "infinitas, por lo que agregamos cuatro puntos auxiliares muy lejanos para cerrarlas y después "
        "recortamos cada región con el contorno del mapa (la envolvente convexa de todos los vértices).")
    figura(doc, RES / "mapa_voronoi.png", 14, "Figura 4. Regiones de Voronoi de los hospitales (cruces rojas) y ejemplos de rutas de emergencia (azul).")
    doc.add_paragraph(
        "Se observa que en el centro de Guadalajara y Zapopan, donde hay muchos hospitales, las regiones son "
        "pequeñas, mientras que en la periferia (Tesistán, La Venta del Astillero, zona del Bosque de la "
        "Primavera) una sola región cubre varios kilómetros cuadrados.")
    doc.add_heading("4.3 Funcionamiento", level=2)
    doc.add_paragraph(
        "Dada una ubicación (latitud, longitud): (1) se convierte a UTM; (2) se identifica la región de "
        "Voronoi que la contiene, lo que nos da el hospital asignado; (3) se busca el vértice más cercano a la "
        "ubicación con el árbol KD; y (4) se calcula la ruta con A* hasta el vértice del hospital.")
    doc.add_heading("4.4 Resultados de la evaluación", level=2)
    doc.add_paragraph(
        "Probamos el servicio con los mismos 20 lugares del componente 1 y con 200 ubicaciones aleatorias "
        "dentro del mapa. Para evaluar si el hospital asignado por Voronoi es realmente el más conveniente, "
        "lo comparamos contra el hospital más cercano manejando, que obtuvimos con una búsqueda de costo "
        "uniforme desde el origen que se detiene en el primer hospital que alcanza.")
    tabla(doc, ["Lugar", "Hospital asignado (Voronoi)", "Ruta (m)", "Viaje (min)", "Cálculo (ms)", "¿Es el más cercano por calle?"],
          [[f["lugar"], f["hospital_voronoi"], f"{f['distancia_ruta_m']:,.0f}", f"{f['tiempo_viaje_min']:.1f}",
            ms(f["t_total_ms"]), "Sí" if f["coincide"] else f"No ({f['hospital_real']}, {f['distancia_real_m']:,.0f} m)"]
           for f in c3["lugares"]], anchos=[3.4, 4.2, 1.5, 1.4, 1.4, 4.6], tam=7)
    tabla(doc, ["Indicador", "20 lugares", "200 aleatorios"], [
        ["Hospital de Voronoi = más cercano por calle", f"{rl['coinciden']}/20 ({rl['pct_coincide']:.0f} %)",
         f"{rc['coinciden']}/200 ({rc['pct_coincide']:.0f} %)"],
        ["Distancia extra promedio cuando no coincide", f"{rl['extra_prom_m']:.0f} m", f"{rc['extra_prom_m']:.0f} m"],
        ["Distancia extra máxima", f"{rl['extra_max_m']:.0f} m", f"{rc['extra_max_m']:.0f} m"],
        ["Distancia promedio al hospital", f"{rl['dist_prom_m']:,.0f} m", f"{rc['dist_prom_m']:,.0f} m"],
        ["Tiempo de viaje promedio estimado", f"{rl['t_viaje_prom_min']:.1f} min", f"{rc['t_viaje_prom_min']:.1f} min"],
        ["Tiempo para ubicar la región de Voronoi", f"{ms(rl['t_region_prom_ms'])} ms", f"{ms(rc['t_region_prom_ms'])} ms"],
        ["Tiempo de la ruta con A*", f"{ms(rl['t_ruta_prom_ms'])} ms", f"{ms(rc['t_ruta_prom_ms'])} ms"],
        ["Tiempo total de respuesta", f"{ms(rl['t_total_prom_ms'])} ms", f"{ms(rc['t_total_prom_ms'])} ms"],
    ], anchos=[7.5, 4, 4], tam=8.5)
    doc.add_paragraph(
        f"El sistema responde en menos de un milisegundo en promedio, lo cual es ideal para una emergencia. "
        f"En el {rc['pct_coincide']:.0f} % de las ubicaciones aleatorias el hospital de la región de Voronoi "
        "es también el más cercano manejando. En el resto, la diferencia se debe a que Voronoi usa distancia "
        "en línea recta, mientras que en la ciudad hay calles de un solo sentido, avenidas sin retorno, vías "
        "del tren, barrancas y bosques que obligan a rodear. Cuando no coincide, la ruta resultó en promedio "
        f"{rc['extra_prom_m']:.0f} m más larga. Una mejora natural sería un \"Voronoi por red\" (calcular las "
        "regiones con distancias por calle usando una búsqueda de costo uniforme que parte de todos los "
        "hospitales a la vez) o usar el tiempo de viaje como costo en lugar de la distancia.")

    # ------------------------------------------------------- 5. Interfaz
    doc.add_heading("5. Interfaz de usuario", level=1)
    doc.add_paragraph(
        "La aplicación se usa desde el navegador: el mapa ocupa toda la pantalla y un panel lateral concentra los controles y resultados. Tiene dos modos. En el planeador de rutas el usuario "
        "coloca el origen y el destino con clics en el mapa (o los elige de una lista de lugares; también "
        "puede arrastrar los marcadores) y la ruta se calcula automáticamente con el algoritmo seleccionado "
        "(A* por defecto), mostrando su distancia, tiempo estimado de viaje, vértices expandidos y tiempo de "
        "cálculo.")
    doc.add_paragraph(
        "El botón \"Comparar los 7 algoritmos\" ejecuta todos los algoritmos sobre el mismo origen y destino. "
        "Cada ruta se dibuja con su propio color y ligeramente desplazada de las demás, como las líneas de un "
        "mapa del metro, para que se distingan aun cuando varios algoritmos recorren las mismas calles. La "
        "tabla comparativa permite resaltar una ruta al pasar el mouse, ver una sola ruta o mostrar y ocultar "
        "cada algoritmo, y avisa cuando varios algoritmos encontraron exactamente la misma ruta. La ruta de "
        "DFS se oculta al inicio porque mide decenas de kilómetros y taparía a las demás.")
    figura(doc, RES / "ui_planeador.jpg", 16, "Figura 5. Comparación de los 7 algoritmos del Tec de Monterrey al Estadio Akron. UCS, bidireccional y A* encontraron la misma ruta óptima de 6.93 km (líneas paralelas verde, naranja y azul); la tabla muestra tiempo, distancia y diferencia contra la óptima.")
    doc.add_paragraph(
        "Para que se vea cómo trabaja cada algoritmo, la interfaz anima su exploración. Mientras busca, cada "
        "algoritmo registra los vértices que expande en el orden en que lo hace (en los algoritmos de SimpleAI "
        "se registran en el método actions() del problema, que SimpleAI llama una vez por vértice expandido; "
        "en la bidireccional, en su propio ciclo, junto con el lado del que salió cada vértice). Al calcular "
        "una ruta, esos vértices aparecen en el mapa como puntos, en orden, y al final se dibuja la ruta. Así "
        "se aprecia la forma de cada búsqueda: UCS crece como un círculo alrededor del origen, mientras que A* "
        "avanza en una franja angosta hacia el destino porque la heurística lo guía.")
    figura(doc, RES / "ui_exploracion.jpg", 16, "Figura 6. Exploración de UCS del Tec de Monterrey al Estadio Akron: cada punto verde es uno de los 6,856 vértices que expandió, en todas direcciones. Para la misma ruta, A* expandió sólo 284.")
    doc.add_paragraph(
        "La \"carrera de algoritmos\" muestra un mapa pequeño por algoritmo, todos a la misma escala (excepto "
        "DFS), y anima las siete exploraciones al mismo tiempo. Todos avanzan a la misma velocidad, medida en "
        "vértices por segundo, así que termina primero el que menos vértices necesitó; al terminar, cada mapa "
        "muestra su ruta, su lugar de llegada y qué tan larga es comparada con la óptima. En el ejemplo, "
        "primero el mejor llega primero pero con una ruta 4 % más larga, mientras que A* llega en segundo "
        "lugar con la ruta óptima.")
    figura(doc, RES / "ui_cuadricula.jpg", 16, "Figura 7. Carrera de algoritmos al terminar: lugar de llegada (por vértices expandidos), vértices expandidos, distancia y diferencia contra la ruta óptima de cada algoritmo.")
    doc.add_paragraph(
        "En el modo de emergencias se muestran las regiones de Voronoi y los hospitales; al hacer clic en "
        "cualquier punto se resalta su región y se traza la ruta al hospital correspondiente. Después, una "
        "ambulancia recorre la ruta en avance rápido usando el tiempo estimado de cada calle (las avenidas "
        "se recorren más rápido que las calles chicas), con una barra de progreso y una cuenta regresiva de "
        "los minutos que faltan para llegar al hospital.")
    figura(doc, RES / "ui_emergencias.jpg", 16, "Figura 8. Modo emergencias: la ubicación (punto naranja) cae en la región de Voronoi de la IMSS Clínica 178; la ruta se traza con A* y la ambulancia la recorre (tramo rojo ya recorrido, faltan 2.4 min).")

    # ------------------------------------------------------- 6. Conclusiones
    doc.add_heading("6. Conclusiones personales", level=1)
    pct_voronoi = c3["resumen_aleatorias"]["pct_coincide"]
    rc = c3["resumen_aleatorias"]
    conclusiones = [
        # Integrante 1: árbol KD y datos reales
        [f"Lo que más me dejó este proyecto fue ver la diferencia entre estudiar un algoritmo en clase y "
         f"aplicarlo a datos reales. Con un mapa de {c1['n_vertices']:,} intersecciones, la búsqueda exhaustiva "
         f"todavía responde rápido una sola consulta, pero el árbol KD fue unas {ex_prom/kd_prom:.0f} veces más "
         "rápido. Entendí que la clave es la poda: al comparar la distancia a la línea divisoria contra el mejor "
         "punto encontrado hasta ese momento, el árbol descarta casi todas sus ramas sin revisarlas.",
         "También aprendí que antes de calcular hay que cuidar los datos. Tuvimos que convertir las coordenadas "
         "a UTM para poder medir en metros, quedarnos con la componente fuertemente conexa para que siempre "
         "existiera una ruta, y filtrar los elementos de salud de OpenStreetMap, que incluían clínicas sin "
         "nombre o que no atienden emergencias.",
         "Otra cosa que me quedó clara es que una estructura de datos se paga una vez y se aprovecha muchas. "
         "Construir el árbol KD toma un momento al arrancar la aplicación, pero después cada clic en el mapa "
         "se resuelve en una fracción de milisegundo, y lo usan tanto el planeador de rutas como el sistema "
         "de emergencias. Ese tipo de decisión, preparar los datos para que las consultas sean baratas, es "
         "algo que quiero aplicar en otros proyectos."],
        # Integrante 2: algoritmos de búsqueda, SimpleAI y bidireccional
        [f"Para mí, lo más interesante fue comparar los siete algoritmos de búsqueda sobre el mismo mapa. En "
         "teoría sabía que BFS no minimiza la distancia y que DFS no garantiza nada, pero ver a DFS proponer "
         "rutas de decenas de kilómetros para destinos a menos de uno lo dejó muy claro. También me sorprendió "
         f"que primero el mejor fuera el más rápido de todos y aun así diera rutas hasta "
         f"{max(L('Primero el mejor', c)['extra'] for c in CATS):.0f} % más largas.",
         "Usar SimpleAI me enseñó a separar la descripción del problema (estados, acciones, costo y heurística) "
         "del algoritmo que lo resuelve. Programar la búsqueda bidireccional, que SimpleAI no incluye, me obligó "
         "a pensar en detalles que en clase pasan desapercibidos: recorrer el grafo al revés por las calles de "
         "un solo sentido y definir bien cuándo detenerse, porque el primer encuentro de las dos búsquedas no "
         "siempre es la ruta óptima.",
         f"Por último, aprendí a interpretar las mediciones con cuidado. La bidireccional fue la más rápida en "
         f"tiempo, pero A* expandió unas {L('Bidireccional')['exp']/L('A*')['exp']:.0f} veces menos vértices, y "
         "la diferencia de tiempo se debía al costo extra de la librería, no al algoritmo. Por eso elegimos A*: "
         "siempre encontró la ruta óptima y es el que menos trabajo hace, gracias a una heurística tan simple "
         "como la distancia en línea recta."],
        # Integrante 3: sistema de emergencias, Voronoi e interfaz
        [f"Mi parte favorita fue el sistema de emergencias, porque junta todo lo demás: el árbol KD ubica la "
         f"emergencia en el mapa, el diagrama de Voronoi decide qué hospital la atiende y A* traza la ruta. "
         f"Todo el proceso tomó en promedio {rc['t_total_prom_ms']:.1f} ms, y casi todo ese tiempo es la ruta; "
         "encontrar la región de Voronoi es prácticamente instantáneo porque las regiones se calculan una sola "
         "vez al inicio.",
         f"Sin embargo, el diagrama de Voronoi sólo coincidió con el hospital más cercano por calle en el "
         f"{pct_voronoi:.0f} % de los puntos aleatorios, y cuando falló la ruta fue en promedio "
         f"{rc['extra_prom_m']:.0f} m más larga. Eso me hizo ver que un modelo geométrico simple tiene límites "
         "en una ciudad con calles de un solo sentido, avenidas sin retorno y zonas sin calles, y que una buena "
         "mejora sería construir las regiones con distancias por calle en lugar de en línea recta.",
         "También aprendí que la forma de presentar los resultados importa. Las animaciones de la exploración, "
         "la carrera de algoritmos y la ambulancia que recorre la ruta con el tiempo estimado de cada calle "
         "hicieron que diferencias que en una tabla son sólo números, como que UCS revisa miles de vértices y "
         "A* unos cientos, se entiendan con sólo verlas. Me llevo la idea de que un buen algoritmo también "
         "necesita una buena manera de explicarse."],
    ]
    for nombre, parrafos in zip(INTEGRANTES, conclusiones):
        doc.add_heading(nombre, level=2)
        for texto in parrafos:
            doc.add_paragraph(texto)

    # ------------------------------------------------------- Referencias
    doc.add_heading("Referencias", level=1)
    for ref in [
        "Boeing, G. (2025). Modeling and Analyzing Urban Networks and Amenities with OSMnx. Geographical Analysis. https://osmnx.readthedocs.io",
        "OpenStreetMap contributors. (2026). OpenStreetMap. https://www.openstreetmap.org",
        "Bentley, J. L. (1975). Multidimensional binary search trees used for associative searching. Communications of the ACM, 18(9), 509–517.",
        "Hart, P. E., Nilsson, N. J., & Raphael, B. (1968). A formal basis for the heuristic determination of minimum cost paths. IEEE Transactions on Systems Science and Cybernetics, 4(2), 100–107.",
        "Russell, S., & Norvig, P. (2021). Artificial Intelligence: A Modern Approach (4th ed.). Pearson.",
        "Cormen, T. H., Leiserson, C. E., Rivest, R. L., & Stein, C. (2022). Introduction to Algorithms (4th ed.). MIT Press.",
        "de Berg, M., Cheong, O., van Kreveld, M., & Overmars, M. (2008). Computational Geometry: Algorithms and Applications (3rd ed.). Springer.",
        "Virtanen, P. et al. (2020). SciPy 1.0: Fundamental algorithms for scientific computing in Python. Nature Methods, 17, 261–272.",
        "SimpleAI (versión 0.8.3). An implementation of AI algorithms based on aima-python. https://github.com/simpleai-team/simpleai",
    ]:
        doc.add_paragraph(ref, style="List Number")

    doc.save(SALIDA)
    print(f"Reporte generado: {SALIDA}")


if __name__ == "__main__":
    generar()
