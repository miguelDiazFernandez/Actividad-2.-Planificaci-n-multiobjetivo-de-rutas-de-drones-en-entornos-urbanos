# Planificación multiobjetivo de rutas de drones en entornos urbanos

Proyecto de la **Actividad 2** de *Diseño Avanzado de Algoritmos*. Implementa y compara tres enfoques para calcular rutas cerradas (desde y hasta el *hub* central) sobre un mapa urbano con destinos, estaciones de recarga, zonas *no-fly* (polígonos) y costes vectoriales de distancia, riesgo y batería.

## Estructura del repositorio

```text
.
├── Makefile
├── README.md
├── main.py
├── exact_bb/
│   └── solver.py
├── geo_heuristic/
│   └── solver.py
├── metaheuristic/
│   └── solver.py
├── instancias/
└── resultados/