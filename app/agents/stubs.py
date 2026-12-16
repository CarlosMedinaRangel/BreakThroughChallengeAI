"""Generador de árbol estructural de vista previa basado únicamente en las reglas legales.

Permite inspeccionar las ramas legales reales del tablero actual en el Visor Gráfico
sin ejecutar evaluación heurística.
"""

from __future__ import annotations

from app.agents.base import SearchNodeTrace
from app.core.constants import PLAYER_X
from app.core.models import GameState
from app.core.rules import apply_move, evaluate_terminal, get_legal_moves


def build_structural_tree_preview(
    state: GameState,
    max_depth: int = 2,
    branch_limit: int = 4,
) -> tuple[SearchNodeTrace, int]:
    """Construye un árbol de vista previa estructural usando SOLO reglas legales reales."""
    capped_depth = max(1, min(max_depth, 2))
    counter = [0]

    def expand(
        cur_state: GameState,
        depth_left: int,
        parent_id: str | None,
        move_note: str | None,
        level: int,
    ) -> SearchNodeTrace:
        counter[0] += 1
        node_id = f"n{counter[0]}"
        status = evaluate_terminal(cur_state)

        if level == 0:
            node_type = "ROOT"
        elif status.is_terminal:
            node_type = "TERMINAL"
        else:
            node_type = "MAX" if cur_state.turn == PLAYER_X else "MIN"

        node = SearchNodeTrace(
            node_id=node_id,
            parent_id=parent_id,
            move_notation=move_note,
            player_turn=cur_state.turn,
            node_type=node_type,
            depth=level,
            value=None,
            alpha=None,
            beta=None,
            pruned=False,
            is_best_path=(level == 0),
            board_preview=cur_state.to_matrix(),
            children=[],
        )

        if status.is_terminal or depth_left == 0:
            return node

        legal_moves = get_legal_moves(cur_state)[:branch_limit]
        for mv in legal_moves:
            child_state = apply_move(cur_state, mv)
            child_node = expand(
                cur_state=child_state,
                depth_left=depth_left - 1,
                parent_id=node_id,
                move_note=mv.to_notation(),
                level=level + 1,
            )
            node.children.append(child_node)
        return node

    root = expand(state, capped_depth, None, None, 0)
    return root, counter[0]
