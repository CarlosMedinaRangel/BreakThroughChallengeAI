# Documentación Técnica de la Lógica del Proyecto — Breakthrough 5×5

Este documento describe exclusivamente el diseño lógico, las estructuras de datos, las reglas del juego, el contrato preparado para los agentes inteligentes y la arquitectura lógica del cliente web (tablero, visor de árbol y ranking local).

---

## 1. Representación del Problema (`app/core/constants.py` y `app/core/models.py`)

### 1.1 Sistema de Coordenadas y Tablero
El tablero se modela como una matriz cuadrada inmutable de tamaño $5 \times 5$ (`tuple[tuple[str, ...], ...]`).

* **Filas:** indexadas internamente de `0` a `4`, que corresponden visualmente a las filas `1` a `5`.
* **Columnas:** indexadas internamente de `0` a `4`, etiquetadas visualmente como `A`, `B`, `C`, `D`, `E`.
* **Símbolos de celda:**
  * `"X"`: pieza del Jugador X. Ocupa inicialmente las filas 1 y 2 (índices `0` y `1`) y avanza hacia la fila 5 (índice `4`, con desplazamiento vertical $\Delta r = +1$).
  * `"O"`: pieza del Jugador O. Ocupa inicialmente las filas 4 y 5 (índices `3` y `4`) y avanza hacia la fila 1 (índice `0`, con desplazamiento vertical $\Delta r = -1$).
  * `"."`: casilla vacía.
* **Turno inicial:** siempre inicia `"X"`.

### 1.2 Inmutabilidad del Estado (`GameState`)
La clase `GameState` está definida como `@dataclass(frozen=True)` con el tablero almacenado como tupla de tuplas:

* `board`: matriz inmutable $5 \times 5$.
* `turn`: jugador activo (`"X"` u `"O"`).
* `ply_count`: contador de *plies* (turnos individuales) ejecutados.
* `max_plies`: límite opcional de *plies* para soportar detección de empate por límite de reglas.

**Justificación técnica:** Al garantizar inmutabilidad estructural, ninguna exploración recursiva (Minimax, poda Alfa-Beta, BFS/DFS/DLS) puede corromper accidentalmente el estado de ramas hermanas ni del nodo raíz.

Además, `GameState` expone métricas descriptivas directas:
* `piece_count(player)`: conteo de piezas activas.
* `distance_to_goal(row, player)`: distancia vertical $|\text{fila\_meta} - \text{row}|$.
* `min_distance_to_goal(player)`: distancia mínima a la fila meta de la pieza más adelantada del jugador (variable descriptiva requerida para el análisis experimental).

### 1.3 Representación de Acciones (`Move`)
La clase `Move` (`@dataclass(frozen=True, order=True)`) representa una acción mediante `(from_row, from_col, to_row, to_col, is_capture)`.

* **Desempate determinista:** al definir `order=True`, las acciones poseen un orden lexicográfico estricto. Esto garantiza que cuando dos algoritmos (Minimax y Alfa-Beta) evalúen jugadas con idéntico valor heurístico, seleccionen siempre exactamente la misma jugada.
* **Notación algebraica (`to_notation()`):** convierte coordenadas internas a formato legible usando `-` para desplazamiento a vacío (ej. `A2-A3`) y `x` para captura diagonal (ej. `B2xC3`).

---

## 2. Motor de Reglas (`app/core/rules.py`)

Todos los actores (jugadores humanos y futuros agentes IA) comparten exactamente las mismas funciones de reglas:

### 2.1 Generación de Movimientos Legales (`get_legal_moves`)
Si `evaluate_terminal(state).is_terminal` es verdadero, devuelve una lista vacía `[]`. En caso contrario, recorre el tablero en orden determinista `(fila 0..4, columna 0..4)` y para cada pieza del jugador en turno evalúa la fila siguiente `nr = r + dr`:

1. **Diagonal izquierda (`c - 1`):** legal si está dentro del tablero y la casilla destino es `"."` (vacía) o contiene una pieza rival (`is_capture = True`).
2. **Paso recto hacia adelante (`c`):** legal **únicamente** si la casilla destino es `"."`. Se prohíbe explícitamente la captura frontal.
3. **Diagonal derecha (`c + 1`):** legal si está dentro del tablero y la casilla destino es `"."` o contiene una pieza rival (`is_capture = True`).

Por construcción geométrica:
* Nunca se generan retrocesos (siempre `nr = r + dr`).
* Nunca se permiten saltos (`|nr - r| == 1` y `|nc - c| <= 1`).
* Nunca se captura una pieza propia ni una pieza rival en línea recta.

### 2.2 Aplicación de Acciones e Invariante de Avance (`apply_move`)
Antes de crear el nuevo estado:
1. Verifica que el estado actual no sea terminal.
2. Verifica que el movimiento solicitado pertenezca al conjunto de movimientos legales del turno activo.
3. Comprueba la **invariante de avance**: `distance_to_goal(to_row) == distance_to_goal(from_row) - 1`. Toda jugada reduce estrictamente en 1 la distancia de la pieza movida a su meta.
4. Genera una nueva copia del tablero con el movimiento aplicado, alterna el turno mediante `get_opponent` e incrementa `ply_count` en 1, retornando un nuevo `GameState`.

### 2.3 Evaluación de Estados Terminales (`evaluate_terminal`)
Devuelve un objeto `GameStatus(is_terminal, winner, is_draw, reason)` verificando en orden de prioridad:

1. **Llegada de X (`REACHED_GOAL`):** alguna pieza `"X"` se encuentra en la fila 5 (índice `4`). Gana `"X"`.
2. **Llegada de O (`REACHED_GOAL`):** alguna pieza `"O"` se encuentra en la fila 1 (índice `0`). Gana `"O"`.
3. **Eliminación total (`OPPONENT_ELIMINATED`):** el rival tiene `0` piezas. Gana el jugador restante.
4. **Bloqueo sin acciones (`OPPONENT_BLOCKED`):** el jugador con el turno actual no dispone de movimientos legales. Gana el oponente.
5. **Límite de turnos (`DRAW_TURN_LIMIT`):** si `max_plies` fue definido y `ply_count >= max_plies`, la partida finaliza en empate (`is_draw = True`, `winner = None`).

> **Nota teórica sobre bloqueos en Breakthrough 5×5:** En estados alcanzables estándar donde ningún jugador ha llegado a la fila opuesta, sea $r_{\max} < 4$ la fila más avanzada con una pieza `X`; por definición no existen piezas `X` en la fila $r_{\max} + 1$, por lo que toda diagonal hacia adelante contiene vacío o una pieza `O` capturable. No obstante, la condición `OPPONENT_BLOCKED` se mantiene implementada explícitamente en `evaluate_terminal` para cumplir formalmente con la definición completa del juego.

---

## 3. Posiciones Predefinidas y Carga JSON (`app/core/positions.py`)

El módulo centraliza exactamente las **4 posiciones de prueba** exigidas en la Sección 7 del enunciado (además del tablero inicial estándar $5 \times 5$ usado por defecto al iniciar partida):

| ID | Categoría (PDF) | Propósito lógico |
|---|---|---|
| `pos_1_inicial_intermedia` | Inicial / Intermedia | Posición intermedia alcanzable con choques diagonales y avances a casillas vacías. |
| `pos_2_tactica` | Táctica (Victoria / Defensa) | Evalúa si un agente prioriza una llegada inmediata a fila 5 frente a realizar una captura diagonal, con amenaza rival activa. |
| `pos_3_terminal` | Terminal | Tablero con pieza `X` ya ubicada en fila 5 (victoria por llegada); impide nuevas acciones. |
| `pos_4_limite` | Caso límite | Peón `X` en borde izquierdo (`A2`) bloqueado frontalmente por `O` en `A3`; valida prohibición de captura recta y retroceso (única salida `A2-B3`). |

La función `load_position_from_payload(payload)` valida cualquier diccionario JSON externo comprobando dimensiones $5 \times 5$, validez de caracteres (`X`, `O`, `.`), turno válido y parámetros opcionales (`ply_count`, `max_plies`).

---

## 4. Ciclo de Vida de Partidas (`app/core/game_manager.py`)

`GameManager` administra sesiones independientes (`GameSession`) con:

* **Configuración flexible por bando (`PlayerSlotConfig`):** cada jugador (`X` y `O`) define independientemente su controlador (`"human"` o un `agent_id`), nombre visible, profundidad de búsqueda y semilla opcional. Esto habilita de forma nativa los tres modos:
  * **Humano vs Humano (`hvh`)**
  * **Humano vs IA (`hvai`)**
  * **IA vs IA (`aivai`)** (mismo modelo o modelos distintos con profundidades independientes).
* **Historial estructurado (`MoveHistoryEntry`):** almacena cada *ply* con jugador, controlador, acción, tablero resultante, distancias mínimas a meta, métricas de decisión y árbol de búsqueda asociado.
* **Reinicio determinista (`reset_session`):** restaura exactamente el `initial_state` de la sesión (sea el tablero estándar o una posición cargada) y limpia el historial.

---

## 5. Agentes IA implementados (`app/agents/`)

El registro contiene tres agentes funcionales. `RandomAgent` selecciona uniformemente una jugada legal y acepta una semilla reproducible. `MinimaxAgent` y `AlphaBetaAgent` usan la misma evaluación, perspectiva fija de X y orden lexicográfico de jugadas.

### 5.1 Contrato común (`BaseAgent`)
Los agentes implementan esta interfaz:
```python
select_move(
    state: GameState,
    depth: int = 2,
    seed: int | None = None,
    record_tree: bool = False,
) -> DecisionResult
```

### 5.2 Respuesta y métricas (`DecisionResult` y `DecisionMetrics`)
Cada decisión devuelve:
* `move`: jugada seleccionada (`Move`).
* `metrics`: `nodes_visited`, `prunes`, `time_ms`, `depth`, `value`, `min_distance_x`, `min_distance_o`.
* `tree`: estructura jerárquica opcional `SearchNodeTrace` con `node_id`, `parent_id`, `move_notation`, `player_turn`, `node_type` (`ROOT`, `MAX`, `MIN`, `TERMINAL`, `CUTOFF`), `depth`, `value`, `alpha`, `beta`, `pruned`, `is_best_path`, `board_preview` y `children`.

### 5.3 Agentes registrados

`agent_registry` registra las implementaciones reales:

1. `random`: selección aleatoria uniforme.
2. `minimax`: búsqueda MAX/MIN sin poda.
3. `alphabeta`: Minimax con poda alfa-beta.

Los buscadores verifican terminales antes de cortar por profundidad y evalúan desde la perspectiva fija de X. Los valores terminales dominan la evaluación no terminal. Ambos recorren las jugadas en el mismo orden y eligen determinísticamente la primera jugada con el mejor valor. No comparten caché ni añaden poda adicional.

`evaluation.py` combina material, avance, movilidad, apoyo diagonal y amenaza de llegada. `stubs.py` conserva `build_structural_tree_preview`, que construye un árbol de jugadas legales hasta profundidad 2 para el visor. No realiza evaluación heurística ni reemplaza la búsqueda de los agentes.

### 5.4 Exploración clásica acotada (`classical_search.py`)

`run_bfs_bounded` y `run_dfs_dls_bounded` recorren el árbol de jugadas legales hasta una profundidad explícita. Devuelven total de nodos, máximo nivel alcanzado, conteo por nivel y terminales encontrados. La profundidad debe ser un entero no negativo.

En un árbol de juego, BFS y DLS/DFS exploran el mismo conjunto de nodos si ambos llegan al mismo límite sin poda; cambia el orden en que los visitan. Minimax agrega niveles MAX y MIN para representar decisiones opuestas. BFS, UCS, Greedy y A* por sí solos buscan caminos de un solo agente y no modelan las respuestas adversarias.

---

## 6. Lógica Modular del Cliente Web (`app/web/static/js/`)

La lógica de interfaz está dividida en módulos ES6 con responsabilidades únicas:

1. **`pieces.js`:** define los 7 estilos de fichas vectoriales SVG (incluidos los obligatorios **Peones** por defecto y **X / O**, más Coronas, Escudos, Estrellas, Robots y Diamantes) y las 6 paletas de color por jugador (Blanco y Negro por defecto).
2. **`board.js` (`BoardRenderer`):** gestiona la selección de piezas, el resaltado diferenciado entre movimientos a casilla vacía y capturas diagonales, la animación de última jugada y la pantalla de cierre:
   * En victoria/derrota divide el área del tablero en **dos paneles** (mitad superior para `X`, mitad inferior para `O`) mostrando ganador y perdedor respectivamente con motivo y efecto visual.
   * En empate muestra un panel único centrado en el medio.
3. **`leaderboard.js` (`LeaderboardManager`):** mantiene en `localStorage` el acumulado de victorias (`+3 pts`), empates (`+1 pt`) y derrotas (`0 pts`) de jugadores humanos, ordenando y mostrando el **Top 10**.
4. **`treeViewer.js` (`SearchTreeViewer`):** calcula un layout jerárquico para `SearchNodeTrace` y lo dibuja en SVG con diferenciación visual por tipo de nodo, ruta óptima y ramas podadas. Incluye sincronización automática, grabación de sesiones de pensamiento en `localStorage`, exportación a JSON, inspector de nodos con mini-tablero, reproducción paso a paso y modo comparación lado a lado entre dos pasos grabados.
5. **`app.js` (`BreakthroughApp`):** coordina el estado global de la sesión, los modos de juego (`hvh`, `hvai`, `aivai`), la carga de posiciones predefinidas/JSON y la comunicación con la capa lógica.

---

## 7. Pruebas (`tests/test_rules_skeleton.py`)

La suite automatizada cubre reglas, posiciones, agentes, búsquedas, API y métricas:
* Configuración inicial $5 \times 5$ (10 piezas por lado, 13 jugadas legales iniciales para `X`).
* **Captura diagonal** (`test_case_diagonal_capture`).
* **Movimiento diagonal a vacío** (`test_case_diagonal_to_empty`).
* **Prohibición de captura recta y retroceso** — además de salto (`test_case_forbid_straight_capture_and_backward`).
* **Victoria por llegada** (`test_case_victory_by_arrival`) y por eliminación total.
* **Bloqueo y límite de plies** (`test_case_blocked_no_actions_rule`). El bloqueo se simula reemplazando el generador de jugadas, porque no se espera alcanzar esa condición en una partida normal sin obstáculos.
* Integridad exacta de las **4 posiciones predefinidas** del PDF (`test_four_pdf_preset_positions`).
* Inmutabilidad durante las búsquedas Minimax y Alfa-Beta.
* Equivalencia de jugada y valor de Minimax y Alfa-Beta en varias posiciones y profundidades.
* Conteos por nivel de BFS y DLS/DFS, rechazo de profundidades negativas, reproducibilidad de RandomAgent y evaluación táctica de llegada inmediata.
* Metadatos, creación de partida y comparación de agentes mediante `TestClient`.

## 8. Experimentos reproducibles

Ejecutar con Python 3.11:

```bash
python -m scripts.run_experiments
```

El script ejecuta tres mediciones por decisión y guarda su mediana. Escribe cinco archivos bajo `results/`:

| Archivo | Contenido |
|---|---|
| `exp1_minimax_vs_alphabeta.csv` | Tablero estándar y cuatro posiciones, profundidades 2 y 3 cuando son no terminales, jugada, valor, nodos, podas, reducción y tiempo. |
| `exp2_partidas_vs_random.csv` | Veinte partidas a profundidad 2, diez por buscador, cinco por lado, con semilla y resultado. |
| `exp2_resumen_vs_random.csv` | Victorias, empates y derrotas por buscador. |
| `exp3_metrica_particular.csv` | Escenario de llegada contra captura y carrera de peones a profundidad 2 y 3. |
| `exp4_busqueda_clasica_vs_minimax.csv` | BFS, DLS/DFS y Minimax a profundidad 2 y 3, con nodos visitados por nivel para la búsqueda clásica. |

En los resultados incluidos, ambos buscadores ganaron las diez partidas registradas contra Random. Esto describe las semillas y configuración de profundidad usadas, no una tasa garantizada. En la posición táctica, ambos eligen la llegada inmediata a profundidad 2. A profundidad 3 seleccionan una captura que todavía conserva valor terminal ganador dentro del horizonte; esto debe explicarse al presentar la métrica particular.

Los archivos CSV son resultados generados y pueden reemplazarse al volver a ejecutar el script.
