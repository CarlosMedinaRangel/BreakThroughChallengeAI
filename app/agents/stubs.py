"""Stubs (esqueletos preparados) de los agentes exigidos por el proyecto.

En esta primera fase aún no se implementa la lógica heurística ni de búsqueda de los
agentes; estos stubs exponen los metadatos al frontend y validan el contrato `BaseAgent`.
Además incluye un generador de árbol estructural (sin heurística) para probar el visor
gráfico del árbol con los movimientos legales reales del tablero actual.
"""

from __future__ import annotations

from app.agents.base import (
    AgentNotImplementedError,
    BaseAgent,
    DecisionResult,
    SearchNodeTrace,
)
from app.core.constants import PLAYER_X
from app.core.models import GameState
from app.core.rules import apply_move, evaluate_terminal, get_legal_moves


class RandomAgentStub(BaseAgent):
    agent_id = "random"
    display_name = "Agente Aleatorio"
    description = "Selección uniforme entre acciones legales con semilla reproducible."
    supports_depth = False
    default_depth = 1
    max_recommended_depth = 1
    is_implemented = False

    def select_move(
        self,
        state: GameState,
        depth: int = 1,
        seed: int | None = None,
        record_tree: bool = False,
    ) -> DecisionResult:
        raise AgentNotImplementedError(
            "El Agente Aleatorio está registrado en la arquitectura y se implementará en la siguiente fase."
        )


class MinimaxAgentStub(BaseAgent):
    agent_id = "minimax"
    display_name = "Minimax (MAX/MIN)"
    description = "Búsqueda adversaria Minimax con perspectiva fija de MAX y desempate determinista."
    supports_depth = True
    default_depth = 2
    max_recommended_depth = 4
    is_implemented = False

    def select_move(
        self,
        state: GameState,
        depth: int = 2,
        seed: int | None = None,
        record_tree: bool = False,
    ) -> DecisionResult:
        raise AgentNotImplementedError(
            "El Agente Minimax está registrado en la arquitectura y se implementará en la siguiente fase."
        )


class AlphaBetaAgentStub(BaseAgent):
    agent_id = "alphabeta"
    display_name = "Minimax + Poda Alfa-Beta"
    description = "Minimax optimizado con poda alfa-beta, manteniendo igual valor y orden determinista."
    supports_depth = True
    default_depth = 3
    max_recommended_depth = 5
    is_implemented = False

    def select_move(
        self,
        state: GameState,
        depth: int = 3,
        seed: int | None = None,
        record_tree: bool = False,
    ) -> DecisionResult:
        raise AgentNotImplementedError(
            "El Agente Alfa-Beta está registrado en la arquitectura y se implementará en la siguiente fase."
        )


def build_structural_tree_preview(
    state: GameState,
    max_depth: int = 2,
    branch_limit: int = 4,
) -> tuple[SearchNodeTrace, int]:
    """Construye un árbol de vista previa estructural usando SOLO reglas legales reales.

    No realiza evaluación heurística ni toma decisiones de IA; sirve exclusivamente para
    inspeccionar las ramas legales y probar el Visor Gráfico del Árbol antes de Fase 2.
    """
    capped_depth = max(1, min(max_depth, 2))
    counter = [0]

    def expand(cur_state: GameState, depth_left: int, parent_id: str | None, move_note: str | None, level: int) -> SearchNodeTrace:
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
