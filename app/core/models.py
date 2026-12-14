"""Modelos de datos inmutables para representar estados, acciones y resultados."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.core.constants import (
    BOARD_SIZE,
    COLUMN_LABELS,
    EMPTY,
    GOAL_ROWS,
    PLAYER_O,
    PLAYER_X,
    WinReason,
)


@dataclass(frozen=True, order=True)
class Move:
    """Representa una acción legal: origen (from_row, from_col) -> destino (to_row, to_col).

    Al usar `order=True`, los movimientos tienen un ordenamiento lexicográfico natural
    y determinista (necesario para empates deterministas en Minimax y Alfa-Beta).
    """

    from_row: int
    from_col: int
    to_row: int
    to_col: int
    is_capture: bool = False

    def to_notation(self) -> str:
        """Devuelve notación algebraica legible (ej. 'A2-A3' o 'B2xC3')."""
        sep = "x" if self.is_capture else "-"
        src = f"{COLUMN_LABELS[self.from_col]}{self.from_row + 1}"
        dst = f"{COLUMN_LABELS[self.to_col]}{self.to_row + 1}"
        return f"{src}{sep}{dst}"

    def to_dict(self) -> dict[str, Any]:
        return {
            "from_row": self.from_row,
            "from_col": self.from_col,
            "to_row": self.to_row,
            "to_col": self.to_col,
            "is_capture": self.is_capture,
            "notation": self.to_notation(),
        }

    @classmethod
    def from_coords(
        cls,
        from_row: int,
        from_col: int,
        to_row: int,
        to_col: int,
        is_capture: bool = False,
    ) -> Move:
        return cls(
            from_row=from_row,
            from_col=from_col,
            to_row=to_row,
            to_col=to_col,
            is_capture=is_capture,
        )


@dataclass(frozen=True)
class GameStatus:
    """Estado de finalización de un tablero."""

    is_terminal: bool
    winner: str | None
    is_draw: bool
    reason: WinReason

    def to_dict(self) -> dict[str, Any]:
        return {
            "is_terminal": self.is_terminal,
            "winner": self.winner,
            "is_draw": self.is_draw,
            "reason": self.reason.value,
        }


@dataclass(frozen=True)
class GameState:
    """Estado inmutable del juego Breakthrough 5x5.

    Usa una tupla de tuplas para el tablero con el objetivo de garantizar que ningún
    agente (Minimax, Alfa-Beta, BFS/DFS) pueda mutar accidentalmente el estado de
    ramas hermanas durante la exploración del árbol de búsqueda.
    """

    board: tuple[tuple[str, ...], ...]
    turn: str = PLAYER_X
    ply_count: int = 0
    max_plies: int | None = None

    def to_matrix(self) -> list[list[str]]:
        """Convierte el tablero inmutable a una lista de listas serializable."""
        return [list(row) for row in self.board]

    @classmethod
    def from_matrix(
        cls,
        matrix: list[list[str]],
        turn: str = PLAYER_X,
        ply_count: int = 0,
        max_plies: int | None = None,
    ) -> GameState:
        """Construye un GameState inmutable a partir de una matriz 5x5."""
        immutable_board = tuple(tuple(cell for cell in row) for row in matrix)
        return cls(
            board=immutable_board,
            turn=turn,
            ply_count=ply_count,
            max_plies=max_plies,
        )

    def piece_count(self, player: str) -> int:
        """Cuenta cuántas piezas activas tiene el jugador dado."""
        return sum(cell == player for row in self.board for cell in row)

    def piece_positions(self, player: str) -> list[tuple[int, int]]:
        """Lista ordenada de coordenadas (fila, col) ocupadas por `player`."""
        return [
            (r, c)
            for r in range(BOARD_SIZE)
            for c in range(BOARD_SIZE)
            if self.board[r][c] == player
        ]

    def distance_to_goal(self, row: int, player: str) -> int:
        """Distancia en filas desde `row` hasta la fila meta del jugador."""
        return abs(GOAL_ROWS[player] - row)

    def min_distance_to_goal(self, player: str) -> int | None:
        """Distancia mínima de la pieza más adelantada de `player` a su fila meta.

        Devuelve `None` si el jugador no tiene piezas en el tablero.
        """
        positions = self.piece_positions(player)
        if not positions:
            return None
        return min(self.distance_to_goal(r, player) for r, _ in positions)

    def to_dict(self) -> dict[str, Any]:
        return {
            "board": self.to_matrix(),
            "turn": self.turn,
            "ply_count": self.ply_count,
            "max_plies": self.max_plies,
            "pieces_x": self.piece_count(PLAYER_X),
            "pieces_o": self.piece_count(PLAYER_O),
            "min_distance_x": self.min_distance_to_goal(PLAYER_X),
            "min_distance_o": self.min_distance_to_goal(PLAYER_O),
        }

    def __str__(self) -> str:
        header = "  " + " ".join(COLUMN_LABELS)
        rows = [f"{r + 1} " + " ".join(self.board[r]) for r in range(BOARD_SIZE)]
        return "\n".join([header, *rows, f"Turno: {self.turn} | Ply: {self.ply_count}"])
