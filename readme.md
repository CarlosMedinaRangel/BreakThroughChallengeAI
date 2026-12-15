# Breakthrough AI Challenge (5×5) — Equipo 08

Proyecto del Primer Parcial para la asignatura **Introducción a la Inteligencia Artificial** (Universidad Nacional Experimental del Táchira — UNET).

Consiste en la implementación de una variante reducida $5 \times 5$ del juego competitivo **Breakthrough**, estructurada de manera modular para integrar, evaluar y comparar agentes de búsqueda adversaria (**Aleatorio**, **Minimax** y **Minimax con Poda Alfa-Beta**).

---

## Estado actual

- [x] Motor inmutable de Breakthrough 5×5 con reglas y estados terminales.
- [x] Agentes Aleatorio, Minimax y Minimax con poda Alfa-Beta.
- [x] Heurística común para los buscadores y métricas de decisión.
- [x] Cuatro posiciones de prueba, carga JSON y comparación interactiva Minimax vs Alfa-Beta.
- [x] Búsquedas BFS y DLS/DFS acotadas para comparar exploración por niveles con Minimax.
- [x] Interfaz web con:
  - Modos **Humano vs Humano**, **Humano vs IA** e **IA vs IA** (mismo modelo o modelos diferentes).
  - Selector de **7 estilos de piezas** (Peones y X/O obligatorios + 5 estilos extra) y **6 colores por jugador** (Blanco y Negro por defecto).
  - Nombres personalizables de jugadores humanos, indicadores de turno y **overlay de resultado dividido en 2** (ganador/perdedor) o centrado en caso de empate.
  - Tabla de puntuaciones **Top 10** local (`localStorage`).
  - **Visor Gráfico del Árbol de Búsqueda** en SVG con modo automático, grabación del pensamiento, revisión paso a paso, comparación lado a lado y vista previa estructural.
- [x] Pruebas de reglas, agentes, API y búsqueda clásica.
- [x] Scripts y CSV de los experimentos en `scripts/` y `results/`.
- [ ] Completar URL publicada y registro de uso de IA con decisiones técnicas del equipo.

### Ejecutar experimentos

Usa Python 3.11, igual que la imagen configurada en Docker:

```bash
python -m scripts.run_experiments
```

El comando genera o reemplaza los CSV en `results/`. Ejecuta tres mediciones de tiempo por decisión para reportar la mediana. Las semillas de las partidas contra Random están fijadas en el script.

Archivos de resultados:

- `results/exp1_minimax_vs_alphabeta.csv`: tablero estándar y cuatro posiciones de prueba, con profundidad, jugada, valor, nodos, podas y mediana de tiempo.
- `results/exp2_partidas_vs_random.csv`: veinte partidas, diez por cada buscador, cinco con cada bando y semilla registrada.
- `results/exp2_resumen_vs_random.csv`: victorias, empates y derrotas por buscador.
- `results/exp3_metrica_particular.csv`: llegada frente a captura y carrera entre peones a profundidad 2 y 3.
- `results/exp4_busqueda_clasica_vs_minimax.csv`: BFS y DLS/DFS con nodos visitados por nivel, comparados con Minimax.

### Lectura de resultados disponibles

En las partidas guardadas a profundidad 2, Minimax y Alfa-Beta ganaron 10 de 10 partidas contra Random, con cinco partidas por lado. Este resultado corresponde a las semillas incluidas en el archivo, no garantiza el mismo porcentaje en otras partidas o profundidades.

La comparación de posiciones comprueba que Minimax y Alfa-Beta coinciden en jugada y valor. Alfa-Beta visita menos nodos en la mayoría de los casos medidos; el caso límite tiene pocas ramas y puede no producir podas.

En la posición táctica, ambos agentes eligen la llegada inmediata a profundidad 2. A profundidad 3 seleccionan una captura que conserva valor terminal ganador dentro del horizonte de búsqueda. El desempate determinista puede preferir esa captura cuando varias jugadas aseguran el mismo resultado.

BFS y DLS/DFS visitan la misma cantidad de nodos en este árbol acotado porque exploran el mismo conjunto de sucesores. Minimax agrega la evaluación MAX/MIN para representar al rival. BFS, UCS, Greedy y A* resuelven búsquedas de camino de un solo agente; no modelan por sí solos las respuestas adversarias ni maximizan utilidad contra un oponente.

### Entregables que el equipo debe completar

- Añadir la URL real del despliegue. No se incluye una URL hasta verificar que la aplicación publicada responde.
- Completar un registro de IA con herramienta, tarea, propuesta, cambios realizados y verificación. Incluir al menos dos decisiones técnicas propias del equipo; no reemplazar estas decisiones con texto inventado.
- Revisar los resultados, anotar una limitación observada y proponer una mejora.

---

## Reglas de la Variante (Breakthrough 5×5)

1. Tablero de $5 \times 5$ (columnas `A–E`, filas `1–5`).
2. **X** inicia en las filas 1 y 2 y avanza hacia la fila 5; **O** inicia en las filas 4 y 5 y avanza hacia la fila 1. **X** realiza el primer movimiento.
3. En cada turno se mueve una pieza propia:
   - Un paso **recto hacia adelante** únicamente a una casilla **vacía** (prohibido capturar recto).
   - Un paso **diagonal hacia adelante** a una casilla vacía o para **capturar** una pieza rival.
4. No se permite retroceder ni saltar piezas.
5. **Victoria:** gana quien llegue primero a la fila opuesta, elimine todas las piezas del oponente o deje al oponente sin jugadas legales. También se soporta registro de empate por límite opcional de turnos.

---

## Estructura del Repositorio

```text
BreakThroughChallengeAI/
├── app/
│   ├── main.py                    # Punto de entrada FastAPI y servicio de interfaz web
│   ├── api/
│   │   ├── schemas.py             # Esquemas de validación Pydantic
│   │   └── routes.py              # Endpoints REST del juego, posiciones y visor
│   ├── core/
│   │   ├── constants.py           # Constantes del tablero 5x5 y razones de fin de partida
│   │   ├── models.py              # Move, GameStatus y GameState inmutable
│   │   ├── rules.py               # Motor único de reglas, legalidad y condiciones terminales
│   │   ├── positions.py           # Posiciones predefinidas (casos del proyecto) y carga JSON
│   │   └── game_manager.py        # Gestor de sesiones de partida e historial
│   ├── agents/
│   │   ├── base.py                # Contratos BaseAgent, DecisionMetrics y SearchNodeTrace
│   │   ├── registry.py            # Registro de agentes disponibles
│   │   ├── random_agent.py        # Agente aleatorio reproducible
│   │   ├── minimax.py             # Búsqueda Minimax
│   │   ├── alpha_beta.py          # Minimax con poda Alfa-Beta
│   │   ├── evaluation.py          # Heurística compartida
│   │   ├── classical_search.py    # BFS y DLS/DFS acotados
│   │   └── stubs.py               # Vista previa estructural del árbol
│   └── web/
│       ├── templates/
│       │   └── index.html         # Interfaz web responsive
│       └── static/
│           ├── css/               # base.css, board.css, tree.css
│           └── js/                # api.js, pieces.js, board.js, leaderboard.js, treeViewer.js, app.js
├── docs/
│   └── LOGICA_JUEGO.md            # Documentación detallada exclusiva de la parte lógica
├── tests/
│   └── test_rules_skeleton.py     # Pruebas de reglas, agentes y API
├── scripts/
│   └── run_experiments.py         # Genera los CSV de comparación y partidas
├── results/                       # CSV generados por los experimentos
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

Para consultar el detalle completo del diseño lógico del juego, reglas e interfaces de agentes, revisa [`docs/LOGICA_JUEGO.md`](docs/LOGICA_JUEGO.md).

---

## Instalación y Ejecución

### Con Docker (Recomendado)
```bash
docker compose up --build
```
La aplicación quedará disponible en: `http://localhost:8000`

### Ejecutar pruebas

```bash
python -m unittest discover -s tests -v
```

