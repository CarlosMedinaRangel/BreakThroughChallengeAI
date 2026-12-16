"""Búsqueda adversaria Minimax con perspectiva fija de MAX y desempate determinista."""

from __future__ import annotations

import time

from app.agents.base import BaseAgent, DecisionMetrics, DecisionResult, SearchNodeTrace
from app.agents.evaluation import TERMINAL_VALUE, evaluate_state
from app.core.constants import PLAYER_O, PLAYER_X
from app.core.models import GameState, Move
from app.core.rules import (
    apply_move_unchecked,
    evaluate_terminal_and_moves,
    evaluate_terminal_fast,
)


class MinimaxAgent(BaseAgent):
    """Minimax puro sin poda. Nodos y terminales verificados antes del corte por profundidad."""

    agent_id = "minimax"
    display_name = "Minimax (MAX/MIN)"
    description = "Búsqueda adversaria Minimax con perspectiva fija de MAX y desempate determinista."
    supports_depth = True
    default_depth = 2
    max_recommended_depth = 4
    is_implemented = True

    def select_move(
        self,
        state: GameState,
        depth: int = 2,
        seed: int | None = None,
        record_tree: bool = False,
    ) -> DecisionResult:
        """Devuelve la mejor jugada según Minimax hasta `depth` sin mutar `state`."""
        t0 = time.perf_counter()
        depth = max(1, int(depth))

        status, legal_moves = evaluate_terminal_and_moves(state)
        if status.is_terminal or not legal_moves:
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            return DecisionResult(
                agent_id=self.agent_id,
                move=None,
                metrics=self._build_metrics(state, elapsed_ms, 0, 0, 0, None),
                tree=None,
                notes="Sin movimientos legales (estado terminal o bloqueado).",
            )

        nodes = [1]
        node_counter = [0]
        maximizing = state.turn == PLAYER_X
        root_node: SearchNodeTrace | None = (
            self._build_root_trace(state, node_counter) if record_tree else None
        )

        best_value = float("-inf") if maximizing else float("inf")
        best_move: Move | None = None

        if not record_tree:
            for move in legal_moves:
                child_state = apply_move_unchecked(state, move)
                value = self._minimax_fast(
                    state=child_state,
                    depth=depth - 1,
                    maximizing=not maximizing,
                    nodes=nodes,
                )
                if (maximizing and value > best_value) or (
                    not maximizing and value < best_value
                ):
                    best_value, best_move = value, move
        else:
            for move in legal_moves:
                child_state = apply_move_unchecked(state, move)
                child_node = self._new_trace_node(
                    state=child_state,
                    parent_id=root_node.node_id,
                    move_note=move.to_notation(),
                    depth=1,
                    node_counter=node_counter,
                )
                root_node.children.append(child_node)

                value = self._minimax_traced(
                    state=child_state,
                    depth=depth - 1,
                    maximizing=not maximizing,
                    nodes=nodes,
                    level=1,
                    trace_node=child_node,
                    node_counter=node_counter,
                )
                if (maximizing and value > best_value) or (
                    not maximizing and value < best_value
                ):
                    best_value, best_move = value, move

            root_node.value = best_value
            self._mark_best_path(root_node, best_move)

        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return DecisionResult(
            agent_id=self.agent_id,
            move=best_move,
            metrics=self._build_metrics(state, elapsed_ms, nodes[0], 0, depth, best_value),
            tree=root_node,
            notes="Minimax puro con desempate por orden lexicográfico de movimientos.",
        )

    def _minimax_fast(
        self,
        state: GameState,
        depth: int,
        maximizing: bool,
        nodes: list[int],
    ) -> float:
        """Recursión Minimax optimizada sin construcción de trazas."""
        nodes[0] += 1

        if depth == 0:
            status = evaluate_terminal_fast(state)
            if status.is_terminal:
                return self._terminal_value(status, state, 0)
            return evaluate_state(state)

        status, legal_moves = evaluate_terminal_and_moves(state)
        if status.is_terminal:
            return self._terminal_value(status, state, depth)

        next_depth = depth - 1
        next_max = not maximizing
        if maximizing:
            best = float("-inf")
            for move in legal_moves:
                val = self._minimax_fast(
                    apply_move_unchecked(state, move), next_depth, next_max, nodes
                )
                if val > best:
                    best = val
            return best
        else:
            best = float("inf")
            for move in legal_moves:
                val = self._minimax_fast(
                    apply_move_unchecked(state, move), next_depth, next_max, nodes
                )
                if val < best:
                    best = val
            return best

    def _minimax_traced(
        self,
        state: GameState,
        depth: int,
        maximizing: bool,
        nodes: list[int],
        level: int,
        trace_node: SearchNodeTrace,
        node_counter: list[int],
    ) -> float:
        """Recursión Minimax con registro completo de trazas para el visor gráfico."""
        nodes[0] += 1

        if depth == 0:
            status = evaluate_terminal_fast(state)
            if status.is_terminal:
                trace_node.node_type = "TERMINAL"
                value = self._terminal_value(status, state, 0)
            else:
                value = evaluate_state(state)
            trace_node.value = value
            return value

        status, legal_moves = evaluate_terminal_and_moves(state)
        if status.is_terminal:
            trace_node.node_type = "TERMINAL"
            value = self._terminal_value(status, state, depth)
            trace_node.value = value
            return value

        best = float("-inf") if maximizing else float("inf")
        next_depth = depth - 1
        next_level = level + 1

        for move in legal_moves:
            child_state = apply_move_unchecked(state, move)
            child_node = self._new_trace_node(
                state=child_state,
                parent_id=trace_node.node_id,
                move_note=move.to_notation(),
                depth=next_level,
                node_counter=node_counter,
            )
            trace_node.children.append(child_node)

            value = self._minimax_traced(
                state=child_state,
                depth=next_depth,
                maximizing=not maximizing,
                nodes=nodes,
                level=next_level,
                trace_node=child_node,
                node_counter=node_counter,
            )

            if maximizing:
                if value > best:
                    best = value
            else:
                if value < best:
                    best = value

        trace_node.value = best
        return best

    def _terminal_value(self, status, state: GameState, depth_remaining: int) -> float:
        """Valor terminal dominante desde la perspectiva fija de X."""
        if status.is_draw:
            return 0.0
        if status.winner == PLAYER_X:
            return TERMINAL_VALUE + depth_remaining
        if status.winner is not None:
            return -(TERMINAL_VALUE + depth_remaining)
        return evaluate_state(state)

    def _build_metrics(
        self,
        state: GameState,
        elapsed_ms: float,
        nodes: int,
        prunes: int,
        depth: int,
        value: float | None,
    ) -> DecisionMetrics:
        return DecisionMetrics(
            nodes_visited=nodes,
            prunes=prunes,
            time_ms=elapsed_ms,
            depth=depth,
            value=value,
            min_distance_x=state.min_distance_to_goal(PLAYER_X),
            min_distance_o=state.min_distance_to_goal(PLAYER_O),
        )

    def _build_root_trace(self, state: GameState, node_counter: list[int]) -> SearchNodeTrace:
        return self._new_trace_node(
            state=state,
            parent_id=None,
            move_note=None,
            depth=0,
            node_counter=node_counter,
            node_type="ROOT",
        )

    def _new_trace_node(
        self,
        state: GameState,
        parent_id: str | None,
        move_note: str | None,
        depth: int,
        node_counter: list[int],
        node_type: str | None = None,
    ) -> SearchNodeTrace:
        node_counter[0] += 1
        if node_type is None:
            node_type = "MAX" if state.turn == PLAYER_X else "MIN"

        return SearchNodeTrace(
            node_id=f"n{node_counter[0]}",
            parent_id=parent_id,
            move_notation=move_note,
            player_turn=state.turn,
            node_type=node_type,
            depth=depth,
            value=None,
            alpha=None,
            beta=None,
            pruned=False,
            is_best_path=False,
            board_preview=state.to_matrix(),
            children=[],
        )

    def _mark_best_path(self, root: SearchNodeTrace, best_move: Move | None) -> None:
        if best_move is None:
            return

        root.is_best_path = True
        notation = best_move.to_notation()

        current = next(
            (child for child in root.children if child.move_notation == notation),
            None,
        )

        while current is not None:
            current.is_best_path = True

            children = [
                child
                for child in current.children
                if not child.pruned and child.value is not None
            ]
            if not children:
                break

            if current.node_type == "MAX":
                current = max(children, key=lambda child: child.value)
            elif current.node_type == "MIN":
                current = min(children, key=lambda child: child.value)
            else:
                break
