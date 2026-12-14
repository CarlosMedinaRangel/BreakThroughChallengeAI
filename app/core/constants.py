"""Constantes fundamentales del juego Breakthrough reducido 5x5."""

from enum import Enum

BOARD_SIZE: int = 5
COLUMN_LABELS: tuple[str, ...] = ("A", "B", "C", "D", "E")

EMPTY: str = "."
PLAYER_X: str = "X"
PLAYER_O: str = "O"
VALID_CELLS: frozenset[str] = frozenset({EMPTY, PLAYER_X, PLAYER_O})
PLAYERS: tuple[str, str] = (PLAYER_X, PLAYER_O)

# Convención de filas (0-indexadas internamente, 1-indexadas visualmente):
# - X ocupa inicialmente filas 1 y 2 (índices 0 y 1) y avanza hacia fila 5 (índice 4, dr = +1).
# - O ocupa inicialmente filas 4 y 5 (índices 3 y 4) y avanza hacia fila 1 (índice 0, dr = -1).
DIRECTIONS: dict[str, int] = {
    PLAYER_X: 1,
    PLAYER_O: -1,
}

GOAL_ROWS: dict[str, int] = {
    PLAYER_X: BOARD_SIZE - 1,  # índice 4 (fila 5)
    PLAYER_O: 0,               # índice 0 (fila 1)
}

# Límite opcional de plies (turnos individuales) para registrar empates por regla si se activa.
# En Breakthrough estándar el juego siempre termina antes de 80 plies porque toda jugada avanza.
DEFAULT_MAX_PLIES: int | None = None


class WinReason(str, Enum):
    """Motivo por el cual una partida continúa o ha finalizado."""

    IN_PROGRESS = "in_progress"
    REACHED_GOAL = "reached_goal"
    OPPONENT_ELIMINATED = "opponent_eliminated"
    OPPONENT_BLOCKED = "opponent_blocked"
    DRAW_TURN_LIMIT = "draw_turn_limit"
