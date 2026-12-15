"""Evaluación heurística compartida por Minimax y Alfa-Beta.

Perspectiva fija de X (MAX): valores positivos favorecen a X, negativos a O.
`evaluate_state` solo evalúa estados no terminales; el valor terminal dominante
lo aplica el buscador usando `TERMINAL_VALUE`.
"""

from __future__ import annotations

from app.core.constants import BOARD_SIZE, GOAL_ROWS, PLAYER_O, PLAYER_X
from app.core.models import GameState

TERMINAL_VALUE = 1_000_000.0

MATERIAL_WEIGHT = 100.0
ADVANCE_WEIGHT = 12.0
MOBILITY_WEIGHT = 3.0
DIAGONAL_SUPPORT_WEIGHT = 4.0
GOAL_THREAT_WEIGHT = 60.0


def evaluate_state(state: GameState) -> float:
    """Evalúa un estado no terminal desde la perspectiva fija de X (MAX)."""
    material = _material_balance(state)
    advance = _advance_balance(state)
    mobility = _mobility_balance(state)
    diagonal = _diagonal_support_balance(state)
    threats = _goal_threat_balance(state)

    return (
        MATERIAL_WEIGHT * material
        + ADVANCE_WEIGHT * advance
        + MOBILITY_WEIGHT * mobility
        + DIAGONAL_SUPPORT_WEIGHT * diagonal
        + GOAL_THREAT_WEIGHT * threats
    )


def _material_balance(state: GameState) -> int:
    return state.piece_count(PLAYER_X) - state.piece_count(PLAYER_O)


def _advance_balance(state: GameState) -> int:
    """Diferencia de avance total; cada paso acerca una pieza a su meta."""
    return _total_advance(state, PLAYER_X) - _total_advance(state, PLAYER_O)


def _total_advance(state: GameState, player: str) -> int:
    goal = GOAL_ROWS[player]
    total = 0
    for r in range(BOARD_SIZE):
        for c in range(BOARD_SIZE):
            if state.board[r][c] == player:
                total += (BOARD_SIZE - 1) - abs(goal - r)
    return total


def _mobility_balance(state: GameState) -> int:
    return _mobility(state, PLAYER_X) - _mobility(state, PLAYER_O)


def _mobility(state: GameState, player: str) -> int:
    """Cuenta movimientos legales del jugador clonando el estado con su turno."""
    from app.core.rules import get_legal_moves

    if state.turn == player:
        return len(get_legal_moves(state))
    flipped = GameState(
        board=state.board,
        turn=player,
        ply_count=state.ply_count,
        max_plies=state.max_plies,
    )
    return len(get_legal_moves(flipped))


def _diagonal_support_balance(state: GameState) -> int:
    return _diagonal_support(state, PLAYER_X) - _diagonal_support(state, PLAYER_O)


def _diagonal_support(state: GameState, player: str) -> int:
    """Cuenta piezas apoyadas diagonalmente por una aliada en la fila de atrás."""
    dr = 1 if player == PLAYER_X else -1
    support = 0
    for r in range(BOARD_SIZE):
        for c in range(BOARD_SIZE):
            if state.board[r][c] != player:
                continue
            behind = r - dr
            if not (0 <= behind < BOARD_SIZE):
                continue
            for dc in (-1, 1):
                nc = c + dc
                if 0 <= nc < BOARD_SIZE and state.board[behind][nc] == player:
                    support += 1
                    break
    return support


def _goal_threat_balance(state: GameState) -> int:
    return _goal_threats(state, PLAYER_X) - _goal_threats(state, PLAYER_O)


def _goal_threats(state: GameState, player: str) -> int:
    """Cuenta piezas a un paso de alcanzar su fila meta."""
    goal = GOAL_ROWS[player]
    threats = 0
    for r in range(BOARD_SIZE):
        for c in range(BOARD_SIZE):
            if state.board[r][c] == player and abs(goal - r) == 1:
                threats += 1
    return threats
