# Game AI Challenge: Breakthrough Reducido ($5 \times 5$)

Proyecto del Primer Parcial para la asignatura **Introducción a la Inteligencia Artificial** — Universidad Nacional Experimental del Táchira (**UNET**).

**Equipo 08**

---

## 📋 Descripción del Proyecto

Implementación de un agente inteligente capaz de tomar decisiones competitivas en una variante reducida ($5 \times 5$) del juego de mesa **Breakthrough**. El objetivo principal es aplicar representación de estados, búsqueda en árboles de juego, poda alfa-beta y funciones de evaluación heurística.

### Reglas del Juego (Variante $5 \times 5$)
* **Tablero:** Matriz de $5 \times 5$.
* **Disposición inicial:** 
  * El jugador **X** ocupa las filas 1 y 2, y avanza hacia la fila 5 (inicia la partida).
  * El jugador **O** ocupa las filas 4 y 5, y avanza hacia la fila 1.
* **Movimientos:** En cada turno, un jugador mueve una de sus piezas un paso hacia adelante:
  * **Recto hacia adelante:** Únicamente a una casilla vacía (no se permite capturar de frente).
  * **Diagonal hacia adelante:** A una casilla vacía o a una casilla ocupada por una pieza rival (captura).
  * **Restricciones:** No está permitido retroceder ni saltar sobre otras piezas.
* **Condiciones de victoria (Estados terminales):**
  1. Alcanzar la fila opuesta del tablero (fila 5 para **X**, fila 1 para **O**).
  2. Eliminar todas las piezas del oponente.
  3. Dejar al oponente sin movimientos legales disponibles en su turno.

---

## 🛠️ Stack Tecnológico e Infraestructura

* **Lenguaje:** Python 3.11
* **Framework Web / API:** FastAPI + Uvicorn
* **Contenedores:** Docker & Docker Compose
* **Testing:** Pytest

### Estructura del Proyecto
```text
BreakThroughChallengeAI/
├── app/
│   ├── __init__.py
│   └── main.py          # Punto de entrada del servidor web
├── .dockerignore
├── .gitignore
├── Dockerfile           # Configuración de imagen lista para producción (Render)
├── docker-compose.yml   # Entorno de desarrollo local con hot-reload
├── requirements.txt     # Dependencias de Python
└── README.md
```

---

## 🚀 Instalación y Ejecución

### Requisitos previos
* [Docker](https://www.docker.com/) y Docker Compose instalados en el sistema.

### Ejecución en entorno local
1. Clonar el repositorio:
   ```bash
   git clone https://github.com/CarlosMedinaRangel/BreakThroughChallengeAI.git
   cd BreakThroughChallengeAI
   ```

2. Construir y levantar el contenedor:
   ```bash
   docker compose up --build
   ```

3. Verificar que el servicio está activo abriendo en el navegador:
   ```text
   http://localhost:8000
   ```