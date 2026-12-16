# Breakthrough AI Challenge (5×5) — Equipo 08

Proyecto del Primer Parcial para la asignatura **Introducción a la Inteligencia Artificial** (Universidad Nacional Experimental del Táchira — UNET).

Implementación completa y modular de la variante reducida $5 \times 5$ del juego competitivo **Breakthrough**, con motor único de reglas inmutable, agentes **Aleatorio**, **Minimax** y **Minimax con Poda Alfa-Beta**, comparación contra búsqueda clásica (**BFS** y **DLS/DFS**), interfaz web interactiva con visor de árbol SVG y suite experimental reproducible.

- **URL pública desplegada (Render):** https://breakthroughchallengeai.onrender.com/

---

## 1. Reglas de la Variante (Breakthrough 5×5)

1. Tablero de $5 \times 5$ (columnas `A–E`, filas `1–5`).
2. **X** inicia en las filas 1 y 2 y avanza hacia la fila 5; **O** inicia en las filas 4 y 5 y avanza hacia la fila 1. **X** realiza la primera jugada.
3. En cada turno se mueve una pieza propia:
   - Un paso **recto hacia adelante** únicamente a una casilla **vacía** (prohibido capturar recto).
   - Un paso **diagonal hacia adelante** a una casilla vacía o para **capturar** una pieza rival.
4. No se permite retroceder ni saltar piezas. Cada jugada reduce estrictamente en 1 la distancia de la pieza a su fila meta.
5. **Condiciones terminales:** gana quien llegue a la fila opuesta (`reached_goal`), elimine todas las piezas rivales (`opponent_eliminated`) o deje al rival sin acciones legales (`opponent_blocked`). También se soporta empate por límite opcional de plies (`draw_turn_limit`).

---

## 2. Arquitectura y Funcionalidades

- **Motor único e inmutable (`app/core/`):** `GameState` utiliza tuplas inmutables para garantizar que ningún agente modifique estados de ramas hermanas.
- **Agentes (`app/agents/`):**
  - `RandomAgent`: selección uniforme entre acciones legales con semilla reproducible.
  - `MinimaxAgent`: búsqueda adversaria MAX/MIN con perspectiva fija de `X` (MAX), verificación terminal antes del corte por profundidad, valor terminal dominante bonificado por profundidad restante (`TERMINAL_VALUE + depth`) para priorizar victorias inmediatas y desempate determinista lexicográfico.
  - `AlphaBetaAgent`: misma heurística, orden de movimientos, desempate y valores que Minimax, reduciendo nodos mediante poda $\alpha$-$\beta$ y serialización segura de cotas (`±∞`) para el visor web.
  - `classical_search.py`: implementaciones acotadas de **BFS** y **DLS/DFS** para comparación estructural por niveles.
- **Heurística común (`app/agents/evaluation.py`):** pondera diferencia de material (`100`), avance total (`12`), movilidad legal (`3`), protección diagonal (`4`) y amenazas de llegada (`60`).
- **Interfaz web (`app/web/`):**
  - Modos **Humano vs Humano**, **Humano vs IA** e **IA vs IA** (controles IA accesibles directamente sobre el tablero).
  - Selector de agente, profundidad, 7 estilos de fichas, 6 colores por jugador y tabla **Top 10** local (`localStorage`).
  - Carga de las **4 posiciones del enunciado** y posiciones personalizadas en formato **JSON**.
  - Comparación directa **Minimax vs Alfa-Beta** con cálculo de reducción de nodos e inyección automática de ambos árboles en el **Visor Gráfico SVG** (con grabación paso a paso, comparación lado a lado y ruta óptima completa).

### Estructura del Repositorio

```text
BreakThroughChallengeAI/
├── app/
│   ├── main.py                    # Punto de entrada FastAPI y archivos estáticos
│   ├── api/
│   │   ├── schemas.py             # Esquemas de validación Pydantic
│   │   └── routes.py              # Endpoints REST del juego, posiciones y comparativa
│   ├── core/
│   │   ├── constants.py           # Constantes del tablero 5x5 y razones terminales
│   │   ├── models.py              # Move, GameStatus y GameState inmutable
│   │   ├── rules.py               # Motor único de reglas y legalidad
│   │   ├── positions.py           # 4 posiciones predefinidas del enunciado y carga JSON
│   │   └── game_manager.py        # Gestor de sesiones de partida e historial
│   ├── agents/
│   │   ├── base.py                # Contratos BaseAgent, DecisionMetrics y SearchNodeTrace
│   │   ├── registry.py            # Registro central de agentes
│   │   ├── random_agent.py        # Agente aleatorio reproducible
│   │   ├── minimax.py             # Búsqueda Minimax pura
│   │   ├── alpha_beta.py          # Minimax con poda Alfa-Beta
│   │   ├── evaluation.py          # Función de evaluación heurística compartida
│   │   ├── classical_search.py    # BFS y DLS/DFS acotados
│   │   └── stubs.py               # Vista previa estructural del árbol (solo reglas)
│   └── web/
│       ├── templates/index.html   # Interfaz web responsive
│       └── static/
│           ├── css/               # base.css, board.css, tree.css
│           └── js/                # api.js, pieces.js, board.js, leaderboard.js, treeViewer.js, app.js
├── docs/
│   └── LOGICA_JUEGO.md            # Documentación técnica de la capa lógica
├── tests/
│   └── test_rules_skeleton.py     # Pruebas unitarias y de integración (reglas, agentes y API)
├── scripts/
│   └── run_experiments.py         # Suite reproducible que genera los CSV en results/
├── results/                       # Resultados experimentales en formato CSV
├── Dockerfile
├── docker-compose.yml
└── requirements.txt
```

---

## 3. Instalación, Ejecución y Pruebas

### Con Docker (Recomendado)

```bash
docker compose up --build
```

La aplicación queda disponible en `http://localhost:8000`.

### Ejecución local (Python 3.11+)

```bash
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### Pruebas automatizadas y experimentos

```bash
# Pruebas unitarias y de integración
python -m pytest -v

# Regenerar los 5 archivos CSV experimentales en results/
python -m scripts.run_experiments
```

---

## 4. Posiciones de Prueba y Resultados Experimentales

Todos los archivos de respaldo se generan con `python -m scripts.run_experiments` sin interfaz gráfica, tomando la mediana de 3 ejecuciones para el tiempo de decisión:

- `results/exp1_minimax_vs_alphabeta.csv`
- `results/exp2_partidas_vs_random.csv`
- `results/exp2_resumen_vs_random.csv`
- `results/exp3_metrica_particular.csv`
- `results/exp4_busqueda_clasica_vs_minimax.csv`

### Experimento 1 — Comparación Minimax vs Alfa-Beta (misma evaluación, orden y desempate)

| Posición | Turno | Prof. | Jugada (MM / AB) | Valor (MM / AB) | Nodos MM | Nodos AB | Podas AB | Reducción (%) | Dist. X / O |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|
| 0. Tablero Inicial Estándar | X | 2 | `A2-A3` | -127.0 | 170 | 95 | 12 | 44.12 % | 3 / 3 |
| 0. Tablero Inicial Estándar | X | 3 | `B2-B3` | 18.0 | 2094 | 1037 | 65 | 50.48 % | 3 / 3 |
| 1. Inicial / Intermedia | X | 2 | `C3-B4` | -16.0 | 72 | 34 | 6 | 52.78 % | 2 / 2 |
| 1. Inicial / Intermedia | X | 3 | `C3-B4` | 1000000.0 | 661 | 256 | 27 | 61.27 % | 2 / 2 |
| 2. Táctica (Victoria / Defensa) | X | 2 | `B4-A5` | 1000001.0 | 49 | 27 | 3 | 44.90 % | 1 / 1 |
| 2. Táctica (Victoria / Defensa) | X | 3 | `B4-A5` | 1000002.0 | 256 | 74 | 14 | 71.09 % | 1 / 1 |
| 3. Terminal (Victoria por Llegada) | O | 2 | `TERMINAL` | TERMINAL | 0 | 0 | 0 | 0.00 % | 0 / 2 |
| 4. Caso Límite (Bloqueo Frontal) | X | 2 | `A2-B3` | -178.0 | 6 | 6 | 0 | 0.00 % | 3 / 2 |
| 4. Caso Límite (Bloqueo Frontal) | X | 3 | `A2-B3` | -106.0 | 18 | 14 | 2 | 22.22 % | 3 / 2 |

En todas las posiciones y profundidades evaluadas, **Minimax** y **Alfa-Beta** devolvieron exactamente la misma jugada y el mismo valor. La poda $\alpha$-$\beta$ redujo los nodos visitados hasta en un **71.09 %** a profundidad 3, sin afectar la optimalidad de la decisión.

### Experimento 2 — Partidas contra el Agente Aleatorio (10 por buscador, profundidad 2)

Se jugaron 10 partidas por cada buscador contra `RandomAgent` (5 con `X`, semillas `101..505`, y 5 con `O`, semillas `606..1010`):

| Agente | Partidas | Victorias | Empates | Derrotas | % Victorias | Motivo predominante |
|---|---:|---:|---:|---:|---:|---|
| `minimax` (d=2) | 10 | 10 | 0 | 0 | 100.0 % | `reached_goal` (7 a 15 plies) |
| `alphabeta` (d=2) | 10 | 10 | 0 | 0 | 100.0 % | `reached_goal` (7 a 15 plies) |

### Experimento 3 — Métrica Particular (Llegada inmediata vs captura y carrera de peones)

| Escenario | Prof. | Agente | Jugada | ¿Llegada? | ¿Captura? | Valor | Nodos | Podas | Dist. X (antes → desp.) |
|---|---:|---|---|---:|---:|---:|---:|---:|---|
| Prioridad llegada vs captura | 2 | MM / AB | `B4-A5` | Sí | No | 1000001.0 | 49 / 27 | 0 / 3 | 1 → 0 |
| Prioridad llegada vs captura | 3 | MM / AB | `B4-A5` | Sí | No | 1000002.0 | 256 / 74 | 0 / 14 | 1 → 0 |
| Carrera entre peones | 2 | MM / AB | `C3-B4` | No | No | 0.0 | 13 / 9 | 0 / 2 | 2 → 1 |
| Carrera entre peones | 3 | MM / AB | `C3-B4` | No | No | 1000000.0 | 40 / 20 | 0 / 4 | 2 → 1 |

- **Llegada inmediata vs captura:** gracias a la bonificación por profundidad restante (`TERMINAL_VALUE + depth`), ambos buscadores priorizan siempre coronar de inmediato (`B4-A5`) frente a capturas que también conducirían a victoria más adelante, tanto a profundidad 2 como a profundidad 3.
- **Carrera entre peones:** a profundidad 2 la carrera aún se percibe equilibrada (`0.0`), mientras que a profundidad 3 ambos agentes ven la llegada forzada de `X` y la valoran en `1000000.0`.

### Experimento 4 — Búsqueda Clásica (BFS / DLS) frente a Minimax

| Algoritmo | Prof. Máx. | Nivel 0 | Nivel 1 | Nivel 2 | Nivel 3 | Total nodos visitados |
|---|---:|---:|---:|---:|---:|---:|
| BFS | 2 | 1 | 13 | 156 | 0 | 170 |
| DLS/DFS | 2 | 1 | 13 | 156 | 0 | 170 |
| Minimax | 2 | 1 | — | — | — | 170 |
| BFS | 3 | 1 | 13 | 156 | 1924 | 2094 |
| DLS/DFS | 3 | 1 | 13 | 156 | 1924 | 2094 |
| Minimax | 3 | 1 | — | — | — | 2094 |

**¿Por qué BFS, UCS, Greedy y $A^*$ no modelan por sí solos las decisiones del adversario?**
Porque son algoritmos de búsqueda para un **único agente** en entornos estáticos o deterministas donde todas las transiciones las elige el propio agente para hallar una ruta hasta una meta. En un juego competitivo de suma cero, las acciones en los niveles impares pertenecen a un oponente racional que busca **minimizar** la utilidad de MAX; sin alternar operadores MAX/MIN, un buscador clásico asumiría erróneamente que el rival cooperará en lugar de responder de forma óptima.

---

## 5. Análisis de Limitaciones y Propuestas de Mejora

1. **Efecto horizonte y sensibilidad a profundidad par/impar:** en el tablero inicial, el valor pasa de `-127.0` en profundidad 2 (último turno evaluado corresponde a `O`) a `+18.0` en profundidad 3 (último turno de `X`), reflejando la ventaja del último movimiento antes del corte (*tempo*). *Mejora:* búsqueda de quiescencia en posiciones con capturas pendientes o amenazas a 1 paso de coronar.
2. **Ausencia de ordenamiento de movimientos (*move ordering*) en Alfa-Beta:** aunque Alfa-Beta ya reduce entre 44 % y 71 % los nodos en posiciones tácticas, actualmente evalúa las acciones en orden lexicográfico puro para garantizar reproducibilidad estricta en los experimentos base. *Mejora:* priorizar primero llegadas inmediatas, luego capturas y avances centrales para acercarse al límite teórico de poda $O(b^{d/2})$.
3. **Costo de cómputo en `_mobility()`:** la evaluación heurística llama a `get_legal_moves()` para ambos bandos en cada hoja, lo que domina el tiempo de ejecución por nodo a profundidades mayores ($\ge 4$). *Mejora:* calcular la movilidad mediante conteo ligero directo sobre la matriz o añadir tablas de transposición con hash Zobrist en una versión optimizada.

---

## 6. Decisiones Técnicas del Equipo y Registro de Uso de IA

### Decisiones técnicas propias del equipo

1. **Perspectiva fija de `X` como MAX y estado inmutable (`GameState`):** se diseñó `GameState` con tuplas inmutables y una única heurística referida siempre a `X`, eliminando bugs de mutación entre ramas hermanas y garantizando comparación limpia entre Minimax y Alfa-Beta.
2. **Bonificación terminal por profundidad restante (`TERMINAL_VALUE + depth`):** se ajustó la valoración de estados terminales para desempatar a favor de victorias más cortas y derrotas más largas, resolviendo el empate entre coronar de inmediato (`B4-A5`) y capturar (`A1xB2`) en profundidad 3.
3. **Conteo estricto de nodos y sanitización JSON de cotas $lpha/eta$:** se unificó el conteo de nodos incluyendo el nodo raíz (coincidiendo exactamente con BFS/DLS en `170` y `2094` nodos) y se serializaron las cotas infinitas (`±∞`) de forma segura para el visor SVG en FastAPI.
4. **Arquitectura desacoplada con visor de árbol interactivo:** se integró el trazado de nodos, cotas $lpha/eta$, ramas podadas y variación principal completa para inspeccionar y comparar las decisiones de la IA directamente desde el navegador.

### Registro de uso de herramientas de IA generativa

| # | Herramienta | Tarea asistida | Propuesta generada | Modificación y verificación del equipo |
|---|---|---|---|---|
| 1 | Asistente IA (LLM) | Revisión de motor de reglas y contratos `BaseAgent` | Estructura inmutable `GameState`, catálogo de 4 posiciones y endpoints FastAPI | Adaptado a las reglas exactas del PDF 5×5; validado con pruebas unitarias de captura diagonal, bloqueo y llegada. |
| 2 | Asistente IA (LLM) | Auditoría de `MinimaxAgent`, `AlphaBetaAgent` y visor SVG | Detección de fallo JSON con `±inf`, estado mutable `_node_counter`, empate terminal en prof. 3 y ruta óptima incompleta en Alfa-Beta | Aplicado con contador local, bonificación `TERMINAL_VALUE + depth`, sanitización `±∞` y verificación con `pytest` y comparativas en la UI. |
| 3 | Asistente IA (LLM) | Diseño de suite experimental y análisis de CSV | Script reproducible `scripts/run_experiments.py` y tablas comparativas para README | Ejecutado localmente regenerando los 5 CSV en `results/` y contrastado manualmente cada número y jugada observada. |

---

## 7. Conclusiones

La implementación verifica empíricamente que **Minimax con poda Alfa-Beta** conserva exactamente las mismas decisiones y valores que **Minimax puro** mientras reduce de forma sustancial los nodos explorados (hasta un 71.09 % en posiciones tácticas a profundidad 3) y el tiempo de cómputo. Asimismo, ambos agentes superan de forma consistente al agente aleatorio (10/10 victorias por bando combinado) y priorizan las llegadas inmediatas sobre capturas secundarias al incorporar la profundidad restante en la evaluación terminal.
