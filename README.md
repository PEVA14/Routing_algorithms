# Planeador de rutas y servicio de emergencias – Guadalajara/Zapopan

Proyecto de Algoritmos: árbol KD, 7 algoritmos de búsqueda (6 con SimpleAI y la bidireccional propia) y Voronoi para hospitales,
con interfaz web. Mapa: 10 km alrededor del Tec Campus GDL (OpenStreetMap vía OSMnx).

## Instalación (una sola vez)
```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
```
El mapa y los hospitales ya están descargados en `data/` (si se borran, se vuelven a descargar solos; tarda ~4 min).

## Usar la aplicación (interfaz)
```bash
.venv/bin/python src/app.py
```
Abrir http://127.0.0.1:8050
- **Planeador de rutas:** 1er clic = origen, 2º clic = destino (o elegir de la lista). Elegir algoritmo
  (A* por defecto) o "Comparar los 7 algoritmos".
- **Emergencias:** clic en cualquier punto → se resalta su región de Voronoi y se traza la ruta al hospital.

## Reproducir las evaluaciones del reporte
```bash
.venv/bin/python src/componente1.py   # árbol KD vs búsqueda exhaustiva
.venv/bin/python src/componente2.py   # 7 algoritmos x 15 parejas
.venv/bin/python src/componente3.py   # hospitales + Voronoi + evaluación
.venv/bin/python src/reporte.py       # gráficas + Reporte_Proyecto.docx
```
Los resultados quedan en `results/` (JSON/CSV/PNG).

## Archivos
| Archivo | Qué hace |
|---|---|
| `src/mapa.py` | Descarga/carga el grafo y lo proyecta a UTM |
| `src/coordenadas.py` | Conversión lat/lon ↔ UTM (pyproj) |
| `src/kdtree.py` | Árbol KD propio + búsqueda exhaustiva |
| `src/busqueda.py` | El mapa como `SearchProblem` de SimpleAI (BFS, DFS, UCS, IDDFS, Primero el mejor, A*) + Bidireccional propia |
| `src/emergencias.py` | Hospitales, Voronoi y ruta al hospital |
| `src/lugares.py` | Las 20 coordenadas de prueba |
| `src/componente1-3.py` | Scripts de evaluación |
| `src/app.py`, `src/static/index.html` | Interfaz web (Flask + Leaflet) |
| `src/reporte.py` | Genera el reporte en Word |
