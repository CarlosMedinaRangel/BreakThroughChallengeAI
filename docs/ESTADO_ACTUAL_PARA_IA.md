# Estado actual del proyecto para otra IA

## Propósito

Este documento describe el estado real del repositorio Breakthrough 5x5. Sirve como punto de partida para continuar el desarrollo sin asumir que la documentación anterior coincide con el código.

## Resumen ejecutivo

El motor del juego está implementado. La API, las sesiones, las posiciones predefinidas, el tablero web y el visor estructural del árbol también existen.

Los tres agentes principales están implementados en clases separadas:

- Agente Aleatorio.
- Minimax.
- Minimax con poda Alfa-Beta.

La última actualización agregó BFS y DLS/DFS acotados, un ejecutor de experimentos y cinco CSV. También amplió pruebas de agentes y API, y corrigió el control manual de IA contra IA. La documentación README y LOGICA_JUEGO.md ya describe las implementaciones actuales.

La suite pasa en Python 3.11. Siguen pendientes la URL real del despliegue y el registro de uso de IA con decisiones técnicas del equipo. La profundidad máxima web es 5 y el README aún debe justificar si la búsqueda completa no es viable.

## Alineación con el objetivo final de 60 puntos

| Requisito | Estado | Evidencia y brecha |
|---|---|---|
| Reglas y representación 5x5 | Alineado | `GameState`, `Move`, reglas, terminales e inmutabilidad están implementados. La rama de bloqueo se prueba con el generador simulado, ya que el bloqueo no se espera en una partida normal. |
| Agente aleatorio, Minimax y Alfa-Beta | Alineado | Las tres clases están registradas; los buscadores comparten heurística, perspectiva de X, terminales prioritarios y orden determinista. |
| Interfaz mínima humano contra IA | Mayormente alineado | La interfaz ofrece modos, reinicio, turno, resultado, agente, profundidad, decisión y métricas. La búsqueda web llega hasta profundidad 5; el repositorio todavía no justifica si la búsqueda completa es viable. |
| Carga de posiciones y comparación directa | Alineado | Hay cuatro presets, carga JSON, comparación interactiva y CSV de Minimax/Alfa-Beta para el tablero estándar y los cuatro casos. |
| BFS, DFS o DLS didáctico | Alineado | Se implementaron BFS y DLS/DFS acotados, con nodos visitados por nivel y profundidad máxima; README explica la diferencia con búsqueda adversaria y los límites de UCS/Greedy/A*. |
| Cuatro posiciones y resultados esperados/observados | Mayormente alineado | Los presets tienen descripción y nota esperada; `exp1` registra jugada y resultado observado. No se demuestra la alcanzabilidad desde el inicio, aunque la rúbrica permite casos unitarios aislados. |
| Comparación Minimax contra Alfa-Beta | Alineado | `exp1` cubre cuatro posiciones y profundidades 2 y 3 en posiciones no terminales. Las pruebas verifican igualdad de jugada y valor en múltiples posiciones y profundidades. |
| Experimento de partidas contra aleatorio | Alineado | `exp2` registra 10 partidas por buscador a profundidad 2, cinco con X y cinco con O, con semillas y resultado. |
| Métricas y CSV | Mayormente alineado | En conjunto, los cinco CSV contienen comparaciones, medianas de tres ejecuciones en las decisiones, partidas contra Random y nodos por nivel. Están presentes en el worktree; verificar que se incluyan en la entrega versionada. |
| README y entregables de defensa | Parcialmente alineado | README ya resume los experimentos, resultados y ejecución. Falta añadir una URL real verificada y completar el registro de IA con decisiones propias del equipo. La defensa requiere preparación fuera del código. |

### Comprobación exploratoria de los presets

`scripts/run_experiments.py` genera los resultados oficiales repetibles de este estado del código. Las decisiones se miden tres veces sin interfaz y se reporta mediana. `exp1` contiene 18 filas: comparación del tablero estándar y cuatro posiciones, con dos profundidades para casos no terminales y profundidad 2 para el terminal.

| Posición | Minimax | Alfa-Beta | Observación |
|---|---|---|---|
| Tablero estándar, profundidad 2 | `A2-A3`, valor -127, 169 nodos | `A2-A3`, valor -127, 94 nodos, 12 podas | Coinciden en jugada y valor. |
| Tablero estándar, profundidad 3 | `B2-B3`, valor 18, 2 093 nodos | `B2-B3`, valor 18, 1 036 nodos, 65 podas | Coinciden; Alfa-Beta visita menos nodos. |
| Posición intermedia, profundidad 2 | `C3-B4`, valor -16, 71 nodos | `C3-B4`, valor -16, 33 nodos, 6 podas | Coinciden en jugada y valor. |
| Posición intermedia, profundidad 3 | `C3-B4`, valor terminal 1 000 000, 660 nodos | `C3-B4`, valor terminal 1 000 000, 255 nodos, 27 podas | Ambos encuentran una victoria dentro del horizonte. |
| Táctica, profundidad 2 | `B4-A5`, valor terminal 1 000 000, 48 nodos | `B4-A5`, valor terminal 1 000 000, 26 nodos, 3 podas | Ambos eligen llegada inmediata. |
| Táctica, profundidad 3 | `A1xB2`, valor terminal 1 000 000, 255 nodos | `A1xB2`, valor terminal 1 000 000, 73 nodos, 14 podas | La captura también mantiene victoria dentro del horizonte. |
| Terminal, profundidad 2 | Sin búsqueda | Sin búsqueda | El estado ya es victoria de X. |
| Caso límite, profundidad 2 | `A2-B3`, valor -178, 5 nodos | `A2-B3`, valor -178, 5 nodos | Coinciden; no hay poda a esta profundidad. |
| Caso límite, profundidad 3 | `A2-B3`, valor -106, 17 nodos | `A2-B3`, valor -106, 13 nodos, 2 podas | Coinciden en jugada y valor. |

El experimento contra Random registra 10 victorias de 10 para cada buscador, a profundidad 2, con cinco partidas por lado. BFS y DLS/DFS cuentan 170 nodos a profundidad 2 y 2 094 a profundidad 3 en la posición inicial; Minimax visita el mismo árbol más el nodo raíz, sin poda.

Los porcentajes describen solo las semillas fijadas en el CSV. No se deben presentar como una tasa general de victoria.

## Qué está hecho

### Motor de juego

- Tablero inmutable de 5x5 representado con tuplas.
- Turnos y estado serializable.
- Movimientos rectos a casillas vacías.
- Capturas diagonales.
- Prohibición de movimientos hacia atrás, saltos y capturas rectas.
- Inmutabilidad de estados mediante GameState congelado.
- Conteo de piezas y distancias a meta.
- Terminales por llegada a la meta, eliminación, bloqueo y límite opcional de plies.

Archivos principales:

- app/core/models.py
- app/core/constants.py
- app/core/rules.py
- app/core/positions.py
- app/core/game_manager.py

### API

FastAPI expone estas funciones:

- Salud del servicio.
- Metadatos, agentes y posiciones.
- Creación de partidas.
- Consulta y reinicio de sesiones.
- Movimiento humano.
- Movimiento de IA.
- Carga de posiciones predefinidas o JSON.
- Comparación de agentes.
- Generación de una vista previa estructural del árbol.

Archivo principal: app/api/routes.py.

Las peticiones se validan con Pydantic en app/api/schemas.py.

### Agentes

RandomAgent selecciona una jugada legal con semilla reproducible.

Minimax realiza búsqueda recursiva sin poda, registra nodos y puede producir un árbol.

AlphaBetaAgent realiza búsqueda con poda, registra podas y puede producir nodos fantasma para el visor.

Ambos buscadores comparten:

- Orden lexicográfico determinista de movimientos.
- Evaluación heurística desde la perspectiva fija de X.
- Valor terminal dominante.
- Desempate determinista.

La heurística combina material, avance, movilidad, apoyo diagonal y amenazas de llegada. Esta lógica está en app/agents/evaluation.py.

### Interfaz web

- Modos humano contra humano, humano contra IA e IA contra IA.
- Configuración independiente por bando.
- Siete estilos visuales de piezas.
- Colores configurables.
- Nombres de jugadores humanos.
- Indicador de turno.
- Resultado dividido o centrado.
- Historial de movimientos.
- Métricas de la última decisión.
- Ranking local Top 10 mediante localStorage.
- Visor SVG del árbol con reproducción, grabación, exportación e comparación.
- Vista previa estructural de movimientos legales.

Los módulos principales están en app/web/static/js y app/web/templates/index.html.

### Pruebas

La suite tests/test_rules_skeleton.py contiene 18 pruebas sobre reglas, posiciones, terminales, inmutabilidad, agentes, búsqueda clásica y API.

Resultado actual de la suite:

- 18 pruebas pasan en Python 3.11.
- No hay pruebas omitidas.

Las pruebas nuevas comparan Minimax y Alfa-Beta en varias posiciones y profundidades, comprueban trazas y estados terminales, y verifican los nodos por nivel de BFS/DLS. La condición de bloqueo se prueba aislando la rama mediante mock, ya que el bloqueo no se espera en una partida normal.

## Qué falta

### Cobertura de agentes

La suite cubre equivalencia y trazas en casos representativos. Aún sería útil agregar pruebas para:

- Consistencia de estructura y valores de trazas para todas las ramas podadas.
- Comportamiento de API en errores, entradas inválidas y solicitudes concurrentes.
- Inmutabilidad y métricas bajo profundidades mayores que 3.

Los CSV prueban ejecuciones completas del script, pero las pruebas unitarias no validan automáticamente el contenido de cada archivo generado.

### Experimentos y entregables

El script y los cinco CSV cubren comparación de posiciones, partidas contra Random, métrica particular y búsqueda clásica. Quedan pendientes:

- Añadir una validación automática de encabezados, cantidad de registros y consistencia Minimax/Alfa-Beta al generar CSV.
- Ejecutar la suite de experimentos dentro de Docker o documentar que el conjunto entregado se generó con Python 3.11 en un mismo equipo.
- Registrar una limitación observada y una propuesta de mejora en README a partir de los datos, no solo listar archivos.
- Incorporar una URL de despliegue verificada.
- Completar el registro de uso de IA y al menos dos decisiones técnicas propias del equipo.

La búsqueda completa no está disponible en la interfaz, que limita la profundidad a 5. Documentar la razón práctica por la que una búsqueda exhaustiva no resulta viable para el branching y tamaño del tablero.

### Persistencia

Las sesiones están almacenadas solo en memoria dentro de GameManager.

Esto implica:

- Reiniciar el proceso pierde todas las partidas.
- No existe aislamiento persistente por usuario.
- No existe expiración ni limpieza de sesiones.
- Varias instancias en producción podrían no compartir sesiones.
- No hay historial persistente, ranking de partidas servidas por el backend ni exportación automática.

El ranking web existe por separado mediante localStorage.

### Robustez del servidor

Hacen falta revisiones adicionales:

- Validación de consistencia entre modo, controladores y agentes.
- Manejo de sesiones concurrentes y solicitudes repetidas.
- Límites de memoria para historiales y árboles grandes.
- Límites de profundidad efectivos según el tamaño real de la partida.
- Pruebas de carga con partidas IA contra IA.
- Pruebas de timeout o cancelación de búsquedas costosas.
- Respuesta de errores uniforme en todos los endpoints.

### Interfaz

- El avance automático de IA contra IA ahora se inicia explícitamente y pausa con `stopAutoAI`.
- Verificar en navegador los flujos de humano contra IA, reinicio, cambio de posición y final de partida.
- Estados de carga mientras se calcula una jugada.
- Estados de error visibles ante fallos de API.
- Estado vacío o deshabilitado para acciones cuando no corresponda.
- Confirmación visible de reinicio y carga de posiciones.
- Prueba de teclado en todos los controles.
- Prueba de foco visible.
- Prueba responsive real en varios tamaños.
- Prueba de contraste de las piezas y paneles.
- Manejo uniforme de errores de fetch.

El avance automático se probó en navegador: permaneció detenido al iniciar, avanzó al pulsar el control y se mantuvo pausado después. No hubo errores de JavaScript en esa sesión. Falta repetir la validación en móvil y revisar el resto de acciones de interfaz.

### Entorno de ejecución

Las pruebas pasaron en Python 3.11, versión declarada por el Dockerfile. Python 3.14 local no puede compilar la versión fijada de Pydantic Core 2.23.4.

Recomendación:

- Mantener Python 3.11 para validar el entorno local o ejecutar las verificaciones dentro de Docker.
- Probar `docker compose up --build` y los endpoints básicos en ese entorno.
- Documentar la versión de Python soportada para desarrollo local.

## Qué se puede mejorar

### Arquitectura

- Quitar clases y comentarios obsoletos de stubs una vez que ya no sean necesarios.
- Eliminar el import MinimaxAgentStub no utilizado en app/agents/registry.py.
- Mantener en `stubs.py` solo `build_structural_tree_preview` si ya no se requieren las clases stub.
- Separar métricas de búsqueda, trazas y persistencia de sesiones si el proyecto crece.
- Centralizar políticas de profundidad recomendada y profundidad máxima.
- Crear una capa de servicios para iniciar sesiones y ejecutar turnos si la API comienza a tener más reglas.

### Agentes

- Añadir una implementación base reutilizable para recorrer árboles.
- Extraer funciones comunes de trazado para evitar duplicación entre Minimax y Alfa-Beta.
- Revisión estricta de la heurística con posiciones conocidas.
- Comparar valor y jugada de ambos algoritmos en varias posiciones y al menos tres profundidades.
- Evitar calcular métricas de tiempo a partir de mediciones que se sobrescriben fuera del agente.
- Revisar si los nodos fantasma podados representan realmente todas las ramas omitidas.

### Reglas

- Añadir pruebas negativas con matrices inválidas directas.
- Validar el turno en construcciones GameState que no pasen por validate_board_matrix.
- Revisar max_plies en load_position_into_session, porque al cargar una posición desde preset o JSON no siempre conserva el límite de una sesión existente.
- Añadir más casos terminales con bloqueo real y límite de plies.
- Aumentar cobertura de movimientos en bordes y esquinas.

### API

- Mover la lógica de casos terminales repetida a helpers.
- Validar que agent_ids en comparación sea una lista no vacía.
- Restringir si corresponde la ejecución de más de dos agentes por comparación.
- Añadir endpoint de estado de sesiones expiradas o eliminadas.
- Añadir persistencia opcional o exportación de sesiones.
- Incluir versión del esquema en las respuestas si se planean cambios futuros.

### Interfaz

- Eliminar badges o textos obsoletos de Fase 2, ya que los agentes reales están implementados.
- Mostrar distintos estados para agente disponible, agente calculando y agente con error.
- Hacer que el historial conserve una representación clara de tableros grandes.
- Mejorar el inspector del árbol con filtros por valor, podas y profundidad.
- Evitar reconstrucciones innecesarias del tablero durante cambios visuales.
- Revisar que los controles tengan nombres accesibles y navegación por teclado.

### Calidad

- Ejecutar unittest discover y pytest en la configuración final del proyecto.
- Definir una única fuente de verdad para pruebas y documentación.
- Usar CI para ejecutar reglas, API y smoke test al enviar cambios.
- Agregar tipo, formato y lint si el equipo lo adopta.
- Crear datos de prueba separados de las pruebas unitarias.
- Añadir comprobaciones automatizadas de las filas y columnas de los CSV generados.
- Añadir a README una URL de despliegue verificada y completar el registro de IA.
- Mantener un registro de IA con herramienta, tarea, propuesta, cambios realizados y verificación; registrar al menos dos decisiones técnicas propias.

## Riesgos conocidos

1. El proyecto aún no incorpora una URL publicada verificada ni el registro de IA con decisiones del equipo.
2. La interfaz limita la profundidad a 5 y no justifica la inviabilidad de búsqueda completa.
3. Las sesiones son volátiles.
4. Python 3.14 local no es compatible con la versión de Pydantic Core fijada; Python 3.11 sí pasó las pruebas.
5. La validación de navegador cubre la pausa de IA contra IA, pero no todos los flujos, breakpoints o controles de teclado.
6. El contenido de los CSV se genera y se verificó en esta revisión, pero aún no hay pruebas automatizadas de su esquema y consistencia.

## Orden recomendado para continuar

1. Añadir prueba automatizada de los resultados generados: esquema, número de partidas, semillas, distribución por lado y acuerdo Minimax/Alfa-Beta.
2. Verificar el Docker build y el despliegue, publicar la URL real y añadirla al README.
3. Completar el registro de IA con decisiones técnicas del equipo.
4. Documentar el límite de profundidad y por qué la búsqueda completa no es viable para el branching del tablero.
5. Probar humano contra IA, reinicio, posiciones, interfaz móvil y teclado en navegador.
6. Añadir pruebas adicionales para errores de API, trazas podadas, concurrencia y profundidad superior.
7. Decidir si las sesiones solo en memoria son suficientes para el alcance del proyecto y explicitarlo.

## Comandos útiles

Pruebas unitarias:

```bash
python -m unittest discover -s tests -v
```

Servidor local:

```bash
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Docker:

```bash
docker compose up --build
```

## Criterio para considerar el proyecto terminado

El proyecto puede considerarse funcional cuando:

- Todas las pruebas pasan.
- Los tres agentes están documentados y probados.
- Existe una partida completa reproducible.
- Minimax y Alfa-Beta producen el mismo resultado determinista para una misma posición y profundidad.
- La comparación cubre las cuatro posiciones y profundidades requeridas, con mismas condiciones y sin compartir caché.
- Alfa-Beta reporta menos o iguales nodos que Minimax en las muestras comparadas.
- Se registran medianas de tres tiempos de decisión y CSV verificable.
- Se completan las partidas contra aleatorio y se guardan lado, semilla y resultado.
- La demostración BFS/DFS/DLS registra nodos por nivel y profundidad máxima.
- README incluye posiciones, resultados, conclusiones, URL de despliegue y registro de IA.
- La profundidad máxima elegida tiene una justificación frente a la búsqueda completa.
- La API funciona con Docker.
- La interfaz se prueba en escritorio y móvil.
