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

## 5. Arquitectura Preparada para Agentes IA (`app/agents/`)

Aún sin implementar la lógica de búsqueda ni las heurísticas (reservadas para la siguiente fase), el contrato entre el motor y los agentes ya está definido y probado:

### 5.1 Contrato Abstracto (`BaseAgent`)
Todo agente futuro debe heredar de `BaseAgent` e implementar:
```python
select_move(
    state: GameState,
    depth: int = 2,
    seed: int | None = None,
    record_tree: bool = False,
) -> DecisionResult
```

### 5.2 Estructura de Respuesta y Métricas (`DecisionResult` y `DecisionMetrics`)
Cada decisión de un agente devolverá:
* `move`: jugada seleccionada (`Move`).
* `metrics`: `nodes_visited`, `prunes`, `time_ms`, `depth`, `value`, `min_distance_x`, `min_distance_o`.
* `tree`: estructura jerárquica opcional `SearchNodeTrace` con `node_id`, `parent_id`, `move_notation`, `player_turn`, `node_type` (`ROOT`, `MAX`, `MIN`, `TERMINAL`, `CUTOFF`), `depth`, `value`, `alpha`, `beta`, `pruned`, `is_best_path`, `board_preview` y `children`.

### 5.3 Registro y Stubs (`AgentRegistry` y `stubs.py`)
`agent_registry` expone actualmente tres agentes registrados como *stubs* (`is_implemented = False`):
1. `random` (Agente Aleatorio)
2. `minimax` (Minimax MAX/MIN)
3. `alphabeta` (Minimax + Poda Alfa-Beta)

Al invocarse en esta fase, lanzan `AgentNotImplementedError` de forma controlada. Para validar el visor gráfico antes de la Fase 2, `build_structural_tree_preview` genera un árbol estructural de hasta profundidad 2 usando únicamente los movimientos legales reales del estado actual (sin evaluación heurística).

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

## 7. Cobertura de Pruebas Unitarias Iniciales (`tests/test_rules_skeleton.py`)

La suite de pruebas está alineada directamente a los casos específicos de la Sección 7 del PDF y verifica automáticamente:
* Configuración inicial $5 \times 5$ (10 piezas por lado, 13 jugadas legales iniciales para `X`).
* **Captura diagonal** (`test_case_diagonal_capture`).
* **Movimiento diagonal a vacío** (`test_case_diagonal_to_empty`).
* **Prohibición de captura recta y retroceso** — además de salto (`test_case_forbid_straight_capture_and_backward`).
* **Victoria por llegada** (`test_case_victory_by_arrival`) y por eliminación total.
* **Bloqueo sin acciones** (`test_case_blocked_no_actions`).
* Integridad exacta de las **4 posiciones predefinidas** del PDF (`test_four_pdf_preset_positions`).
* Inmutabilidad de estados entre ramas hermanas, validación JSON, vista previa estructural del árbol, registro de *stubs* y flujo completo de una sesión en `GameManager`.
