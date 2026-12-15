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
- [x] Pruebas automatizadas ejecutadas con pytest: 18 aprobadas y 0 fallidas.
- [x] Mejora del registro de valores de los nodos hoja en Minimax y Alfa-Beta para el visor gráfico del árbol.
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

### Resultados experimentales

#### Experimento 1. Comparación entre Minimax y Alfa-Beta

Se evaluaron Minimax y Minimax con poda Alfa-Beta utilizando el mismo conjunto de posiciones, la misma función heurística y profundidades de búsqueda 2 y 3 en los estados no terminales. Los resultados muestran que ambos algoritmos seleccionaron las mismas jugadas y obtuvieron los mismos valores de evaluación en todas las comparaciones realizadas.

La poda Alfa-Beta redujo el número de nodos explorados en la mayoría de los casos. En el tablero inicial estándar, la reducción fue del 44,38 % a profundidad 2 y del 50,50 % a profundidad 3. En la posición inicial/intermedia fue del 53,52 % y del 50,50 %? No: para esta posición, las reducciones registradas fueron del 53,52 % a profundidad 2 y del 61,36 % a profundidad 3.

En la posición táctica, las reducciones fueron del 45,83 % a profundidad 2 y del 71,37 % a profundidad 3. En el caso límite de bloqueo frontal en el borde, a profundidad 2 ambos algoritmos visitaron cinco nodos, mientras que a profundidad 3 Alfa-Beta consiguió una reducción del 23,53 %.

La posición terminal no requirió exploración, ya que ambos algoritmos identificaron que la partida había finalizado. En conjunto, los resultados respaldan que Alfa-Beta conserva las decisiones de Minimax y puede disminuir el esfuerzo de búsqueda mediante la poda.

#### Experimento 2. Partidas contra el agente aleatorio

Se ejecutaron diez partidas de Minimax contra Random y diez partidas de Alfa-Beta contra Random, todas a profundidad 2. Cada buscador jugó cinco partidas con X y cinco con O, utilizando semillas registradas en el archivo de resultados.

Minimax obtuvo diez victorias de diez partidas, sin empates ni derrotas. Alfa-Beta obtuvo igualmente diez victorias de diez partidas, sin empates ni derrotas. Todas las victorias registradas se produjeron por llegada a la meta (`reached_goal`).

Estos resultados corresponden a las partidas ejecutadas con las semillas establecidas en el experimento y no representan una garantía de victoria frente a cualquier partida o configuración.

#### Experimento 3. Métrica particular y evaluación táctica

Se analizaron dos escenarios a profundidades 2 y 3, comparando las decisiones de Minimax y Alfa-Beta.

En el escenario de prioridad de llegada inmediata frente a captura, ambos algoritmos seleccionaron la jugada B4-A5 a profundidad 2, identificada como una llegada a la meta y con valor de evaluación de 1.000.000. A profundidad 3 seleccionaron A1xB2, una captura que también obtuvo un valor de evaluación de 1.000.000.

En el escenario de carrera entre peones, ambos algoritmos seleccionaron C3-B4 tanto a profundidad 2 como a profundidad 3. Sin embargo, el valor de evaluación pasó de 0 a 1.000.000 al aumentar la profundidad, mostrando que una exploración más profunda permitió identificar un resultado ganador dentro del horizonte evaluado.

En ambos escenarios los algoritmos coincidieron en las decisiones. Alfa-Beta exploró menos nodos que Minimax: las reducciones fueron del 45,83 % y 71,37 % en el primer escenario, y del 33,33 % y 51,28 % en el segundo, respectivamente, para profundidades 2 y 3.

#### Experimento 4. Búsqueda clásica frente a Minimax

Se compararon BFS, DLS/DFS y Minimax utilizando límites de profundidad 2 y 3. A profundidad 2, los tres procedimientos registraron 170 nodos visitados. A profundidad 3, registraron 2.094 nodos.

BFS y DLS/DFS presentaron la misma distribución de nodos por nivel en este árbol de búsqueda acotado. Minimax registró el mismo total de llamadas recursivas. Sin embargo, esta coincidencia en el número de nodos no implica que los algoritmos tengan el mismo objetivo ni comportamiento: BFS y DLS/DFS realizan exploración clásica, mientras que Minimax evalúa las decisiones de ambos jugadores mediante una estrategia MAX/MIN.

Por ello, la comparación permite observar el volumen de exploración en el árbol estudiado, pero no demuestra equivalencia estratégica entre los algoritmos.

#### Validación adicional mediante la interfaz web

Se realizaron comparaciones interactivas entre Minimax y Minimax con poda Alfa-Beta a profundidad 3, utilizando las posiciones de prueba disponibles en la interfaz.

**Caso 1. Inicial / Intermedia**

Minimax seleccionó el movimiento C3-B4, obtuvo un valor de evaluación de 1.000.000 y visitó 660 nodos, sin realizar podas. Alfa-Beta seleccionó el mismo movimiento y obtuvo el mismo valor, pero visitó 255 nodos y realizó 27 podas. Esto representa una reducción del 61,36 % en los nodos visitados.

**Caso 2. Táctica (Victoria / Defensa)**

Ambos algoritmos seleccionaron el movimiento A1xB2 y obtuvieron un valor de evaluación de 1.000.000. Minimax visitó 255 nodos, mientras que Alfa-Beta visitó 73 nodos y realizó 14 podas. La reducción de nodos fue del 71,37 %.

**Caso 3. Terminal (Victoria por Llegada)**

La posición ya contenía una condición de victoria para el jugador X, al haber alcanzado la fila opuesta. Por este motivo, la aplicación no permitió ejecutar la comparación, ya que se trataba de un estado terminal sin movimientos legales adicionales. Este comportamiento es el esperado.

**Caso 4. Caso Límite (Bloqueo Frontal en Borde)**

Ambos algoritmos seleccionaron el movimiento A2-B3 y obtuvieron un valor de evaluación de -106. Minimax visitó 17 nodos, mientras que Alfa-Beta visitó 13 nodos y realizó 2 podas. La reducción de nodos fue del 23,53 %.


En los tres escenarios no terminales comparables, Minimax y Alfa-Beta coincidieron en el movimiento seleccionado y en el valor de evaluación. Sin embargo, Alfa-Beta exploró menos nodos en todos los casos, demostrando la utilidad de la poda para reducir el esfuerzo de búsqueda sin alterar el resultado de la decisión en las posiciones evaluadas.

Los tiempos registrados en la interfaz web corresponden a ejecuciones individuales y no deben confundirse con las medianas obtenidas mediante el script experimental.

#### Consideraciones sobre los algoritmos de búsqueda

En la posición táctica, ambos agentes eligen la llegada inmediata a profundidad 2. A profundidad 3 seleccionan una captura que conserva valor terminal ganador dentro del horizonte de búsqueda. El desempate determinista puede preferir esa captura cuando varias jugadas aseguran el mismo resultado.

BFS y DLS/DFS visitan la misma cantidad de nodos en este árbol acotado porque exploran el mismo conjunto de sucesores. Minimax agrega la evaluación MAX/MIN para representar al rival. BFS, UCS, Greedy y A* resuelven búsquedas de camino de un solo agente; no modelan por sí solos las respuestas adversarias ni maximizan utilidad contra un oponente.

#### Limitaciones técnicas identificadas

Durante la revisión y validación del proyecto se identificaron las siguientes limitaciones y oportunidades de mejora.

1. Evaluación aproximada de las amenazas de llegada

La función heurística _goal_threats() contabiliza las piezas que se encuentran a una fila de alcanzar su meta. Sin embargo, no comprueba directamente si existe una jugada legal que permita realizar esa llegada inmediata.

Por tanto, una pieza puede ser contabilizada como amenaza aunque la casilla de llegada esté bloqueada.

Propuesta de mejora: incorporar una comprobación de movimientos legales de llegada inmediata para diferenciar las amenazas ejecutables de las piezas que únicamente se encuentran cerca de la meta.

2. Alcance del visor gráfico del árbol de búsqueda

En la versión inicial del visor, el resaltado del camino seleccionado se limitaba a la raíz y al primer movimiento elegido, lo que dificultaba seguir visualmente la secuencia de decisiones.

Mejora implementada: se modificó la función _mark_best_path() en Minimax y Alfa-Beta para continuar el recorrido por los nodos seleccionados según sus valores de evaluación.

La mejora fue comprobada visualmente mediante el resaltado amarillo del recorrido en el visor gráfico. También se ejecutaron las pruebas automatizadas, obteniendo 18 aprobadas y ninguna fallida.

3. Profundidad de búsqueda y coste computacional

El número de nodos explorados aumenta considerablemente al incrementar la profundidad de búsqueda. Esto puede afectar el tiempo de respuesta cuando se utilizan profundidades mayores o posiciones con más alternativas legales.

Propuesta de mejora: incorporar técnicas adicionales de optimización, como ordenamiento de movimientos, tablas de transposición o profundización iterativa, y evaluar su impacto sobre el tiempo de respuesta y la cantidad de nodos explorados.

#### Decisiones técnicas del equipo

Durante el desarrollo se adoptaron decisiones técnicas orientadas a mantener la coherencia de los algoritmos, facilitar su evaluación y respetar las reglas del juego.

Decisión 1. Perspectiva fija de X como MAX

Se adoptó una perspectiva fija de evaluación para ambos algoritmos. Los valores positivos favorecen a X y los negativos favorecen a O.

Esta decisión permite utilizar una función heurística común para Minimax y Alfa-Beta, mantener la consistencia de los valores evaluados y facilitar la comparación de sus resultados.

Decisión 2. Trazabilidad del árbol de búsqueda

Se incorporó el registro de valores de los nodos, movimientos y estados explorados para permitir la visualización del árbol de búsqueda.

Esta decisión facilita el análisis del comportamiento de los agentes, la observación de las alternativas evaluadas y la comparación de los recorridos seleccionados por Minimax y Alfa-Beta.

Decisión 3. Detección y tratamiento del bloqueo de jugadas

Se contempló el bloqueo como una condición terminal del juego. Cuando un jugador no dispone de movimientos legales, pierde la partida.

Esta decisión permite que el motor identifique correctamente los estados bloqueados y que los algoritmos de búsqueda consideren las consecuencias de las posiciones sin movimientos disponibles.

La función heurística también incorpora la movilidad como criterio de evaluación, lo que permite considerar la cantidad de movimientos legales disponibles para cada jugador.


#### Registro de uso de inteligencia artificial

1. Revisión de los algoritmos Minimax y Alfa-Beta

Se revisaron las estructuras de búsqueda y el registro de valores de los nodos hoja para el visor gráfico.

La propuesta consistió en registrar los valores de los nodos terminales y de profundidad cero, permitiendo que el visor mostrara información más completa.

El equipo aplicó los cambios y verificó su funcionamiento mediante pruebas automatizadas.

2. Análisis de los resultados experimentales

Se utilizaron distintas IA's como apoyo para interpretar los cinco archivos CSV generados por el proyecto.

Se revisaron las comparaciones entre Minimax y Alfa-Beta, las partidas contra Random, las métricas particulares y la comparación de búsqueda clásica.

Los resultados se contrastaron con los datos de los archivos generados por el script experimental.

3. Mejora del visor gráfico

Se revisó el funcionamiento del resaltado del camino seleccionado en el árbol de búsqueda.

Se propuso ampliar el recorrido visual más allá de la raíz y el primer movimiento. El equipo aplicó la modificación en Minimax y Alfa-Beta y comprobó el resaltado amarillo en la interfaz.

4. Revisión de pruebas y documentación

Se utilizaron distintas IA's para interpretar los resultados de pytest, identificar inconsistencias en el README y organizar la documentación de experimentos, limitaciones y decisiones técnicas.

Las modificaciones fueron revisadas y validadas por el equipo.

Responsabilidad del equipo

La inteligencia artificial se utilizó como herramienta de asistencia y no como sustituto de las decisiones técnicas del equipo.

La selección de las funcionalidades, la integración de los cambios, la ejecución de las pruebas y la validación del comportamiento de la aplicación correspondieron al equipo de desarrollo.

#### Despliegue y acceso público

La aplicación se encuentra desplegada en Render, permitiendo el acceso al juego desde cualquier navegador con conexión a Internet, sin necesidad de instalar Python ni descargar el repositorio.

Plataforma: Render.

URL pública: https://breakthroughchallengeai.onrender.com/

La dirección fue comprobada y la interfaz web carga correctamente.


#### Validación adicional mediante la interfaz web

Se realizaron comparaciones interactivas entre Minimax y Minimax con poda Alfa-Beta a profundidad 3, utilizando las posiciones de prueba disponibles en la interfaz.

**Caso 1. Inicial / Intermedia**

Minimax seleccionó el movimiento C3-B4, obtuvo un valor de evaluación de 1.000.000 y visitó 660 nodos, sin realizar podas. Por su parte, Alfa-Beta seleccionó el mismo movimiento y obtuvo el mismo valor, pero visitó 255 nodos y realizó 27 podas. Esto representa una reducción del 61,36 % en los nodos visitados.

**Caso 2. Táctica (Victoria / Defensa)**

Ambos algoritmos seleccionaron el movimiento A1xB2 y obtuvieron un valor de evaluación de 1.000.000. Minimax visitó 255 nodos, mientras que Alfa-Beta visitó 73 nodos y realizó 14 podas. La reducción de nodos fue del 71,37 %.

**Caso 3. Terminal (Victoria por Llegada)**

La posición ya contenía una condición de victoria para el jugador X, al haber alcanzado la fila opuesta. Por este motivo, la aplicación no permitió ejecutar la comparación, ya que se trataba de un estado terminal sin movimientos legales adicionales. Este comportamiento es el esperado.

**Caso 4. Caso Límite (Bloqueo Frontal en Borde)**

Ambos algoritmos seleccionaron el movimiento A2-B3 y obtuvieron un valor de evaluación de -106. Minimax visitó 17 nodos, mientras que Alfa-Beta visitó 13 nodos y realizó 2 podas. La reducción de nodos fue del 23,53 %.

**Conclusión de la validación**

En los tres escenarios no terminales comparables, Minimax y Alfa-Beta coincidieron en el movimiento seleccionado y en el valor de evaluación. Sin embargo, Alfa-Beta exploró menos nodos en todos los casos, demostrando la utilidad de la poda para reducir el esfuerzo de búsqueda sin alterar el resultado de la decisión en las posiciones evaluadas.

Los tiempos registrados corresponden a ejecuciones individuales desde la interfaz web y no deben confundirse con las medianas obtenidas mediante el script experimental.



En los tres casos no terminales, ambos algoritmos seleccionaron la misma jugada y obtuvieron el mismo valor de evaluación.

La posición terminal no se comparó porque ya contenía una condición de victoria y no disponía de movimientos legales adicionales.

Los resultados muestran que la poda Alfa-Beta redujo el número de nodos explorados sin modificar la decisión obtenida por Minimax en los escenarios evaluados.

Estos datos corresponden a las comparaciones realizadas desde la interfaz web y no deben confundirse con las mediciones del script experimental.

En la posición táctica, ambos agentes eligen la llegada inmediata a profundidad 2. A profundidad 3 seleccionan una captura que conserva valor terminal ganador dentro del horizonte de búsqueda. El desempate determinista puede preferir esa captura cuando varias jugadas aseguran el mismo resultado.

BFS y DLS/DFS visitan la misma cantidad de nodos en este árbol acotado porque exploran el mismo conjunto de sucesores. Minimax agrega la evaluación MAX/MIN para representar al rival. BFS, UCS, Greedy y A* resuelven búsquedas de camino de un solo agente; no modelan por sí solos las respuestas adversarias ni maximizan utilidad contra un oponente.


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
python -m pytest
```

