"""Evaluación heurística compartida por Minimax y Alfa-Beta.

Perspectiva fija de X (MAX): valores positivos favorecen a X, negativos a O.
`evaluate_state` solo evalúa estados no terminales; el valor terminal dominante
lo aplica el buscador usando `TERMINAL_VALUE`.
"""

from __future__ import annotations

from app.core.constants import EMPTY, PLAYER_O, PLAYER_X
from app.core.models import GameState

TERMINAL_VALUE = 1_000_000.0

MATERIAL_WEIGHT = 100.0
ADVANCE_WEIGHT = 12.0
MOBILITY_WEIGHT = 3.0
DIAGONAL_SUPPORT_WEIGHT = 4.0
GOAL_THREAT_WEIGHT = 60.0


def evaluate_state(state: GameState) -> float:
    """Evalúa un estado no terminal desde la perspectiva fija de X (MAX) en una sola pasada."""
    board = state.board
    r0, r1, r2, r3, r4 = board

    pieces_x = 0
    pieces_o = 0
    adv_x = 0
    adv_o = 0
    mob_x = 0
    mob_o = 0
    sup_x = 0
    sup_o = 0
    thr_x = 0
    thr_o = 0

    rows = (r0, r1, r2, r3, r4)
    for r in range(5):
        row = rows[r]
        prev_row = rows[r - 1] if r > 0 else None
        next_row = rows[r + 1] if r < 4 else None
        o_adv_val = 4 - r

        for c in range(5):
            cell = row[c]
            if cell == EMPTY:
                continue

            if cell == PLAYER_X:
                pieces_x += 1
                adv_x += r
                if r == 3:
                    thr_x += 1
                if prev_row is not None:
                    if (c > 0 and prev_row[c - 1] == PLAYER_X) or (c < 4 and prev_row[c + 1] == PLAYER_X):
                        sup_x += 1
                if next_row is not None:
                    if next_row[c] == EMPTY:
                        mob_x += 1
                    if c > 0 and next_row[c - 1] != PLAYER_X:
                        mob_x += 1
                    if c < 4 and next_row[c + 1] != PLAYER_X:
                        mob_x += 1
            else:
                pieces_o += 1
                adv_o += o_adv_val
                if r == 1:
                    thr_o += 1
                if next_row is not None:
                    if (c > 0 and next_row[c - 1] == PLAYER_O) or (c < 4 and next_row[c + 1] == PLAYER_O):
                        sup_o += 1
                if prev_row is not None:
                    if prev_row[c] == EMPTY:
                        mob_o += 1
                    if c > 0 and prev_row[c - 1] != PLAYER_O:
                        mob_o += 1
                    if c < 4 and prev_row[c + 1] != PLAYER_O:
                        mob_o += 1

    if (
        pieces_x == 0
        or pieces_o == 0
        or (PLAYER_X in r4)
        or (PLAYER_O in r0)
        or (state.max_plies is not None and state.ply_count >= state.max_plies)
    ):
        mob_x = 0
        mob_o = 0

    return (
        MATERIAL_WEIGHT * (pieces_x - pieces_o)
        + ADVANCE_WEIGHT * (adv_x - adv_o)
        + MOBILITY_WEIGHT * (mob_x - mob_o)
        + DIAGONAL_SUPPORT_WEIGHT * (sup_x - sup_o)
        + GOAL_THREAT_WEIGHT * (thr_x - thr_o)
    )
