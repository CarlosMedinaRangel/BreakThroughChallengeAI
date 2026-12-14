# Breakthrough AI Challenge (5×5) — Equipo 08

Proyecto del Primer Parcial para la asignatura **Introducción a la Inteligencia Artificial** (Universidad Nacional Experimental del Táchira — UNET).

Consiste en la implementación de una variante reducida $5 \times 5$ del juego competitivo **Breakthrough**, estructurada de manera modular para integrar, evaluar y comparar agentes de búsqueda adversaria (**Aleatorio**, **Minimax** y **Minimax con Poda Alfa-Beta**).

---

## Estado Actual del Proyecto (Fase 1 Completada)

- [x] Entorno contenerizado con **Docker** y listo para despliegue en **Render**.
- [x] Motor lógico completo e inmutable de **Breakthrough 5×5** (reglas, validaciones, detección terminal y distancias a meta).
- [x] Catálogo de posiciones predefinidas (incluyendo casos iniciales, tácticos, terminal y límite) + cargador JSON.
- [x] Arquitectura desacoplada y contratos preparados para agentes IA (`BaseAgent`, `DecisionResult`, `SearchNodeTrace`, `AgentRegistry`).
- [x] Interfaz web moderna y **responsive** (escritorio y móvil) con:
  - Modos **Humano vs Humano**, **Humano vs IA** e **IA vs IA** (mismo modelo o modelos diferentes).
  - Selector de **7 estilos de piezas** (Peones y X/O obligatorios + 5 estilos extra) y **6 colores por jugador** (Blanco y Negro por defecto).
  - Nombres personalizables de jugadores humanos, indicadores de turno y **overlay de resultado dividido en 2** (ganador/perdedor) o centrado en caso de empate.
  - Tabla de puntuaciones **Top 10** local (`localStorage`).
  - **Visor Gráfico del Árbol de Búsqueda** en SVG con modo automático, grabación del pensamiento, revisión paso a paso, comparación lado a lado y vista previa estructural.
- [x] Suite base de pruebas unitarias de reglas (`tests/test_rules_skeleton.py`).
- [ ] **Siguiente fase (Fase 2):** Implementación de los agentes (Aleatorio, Minimax, Alfa-Beta), heurística, exploración BFS/DFS/DLS y experimentos comparativos (CSV).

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
│   │   ├── registry.py            # Registro central de modelos de agentes
│   │   └── stubs.py               # Esqueletos preparados (Random, Minimax, Alfa-Beta)
│   └── web/
│       ├── templates/
│       │   └── index.html         # Interfaz web responsive
│       └── static/
│           ├── css/               # base.css, board.css, tree.css
│           └── js/                # api.js, pieces.js, board.js, leaderboard.js, treeViewer.js, app.js
├── docs/
│   └── LOGICA_JUEGO.md            # Documentación detallada exclusiva de la parte lógica
├── tests/
│   └── test_rules_skeleton.py     # Pruebas unitarias de reglas, inmutabilidad y casos base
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

