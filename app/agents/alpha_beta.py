"""Minimax con poda alfa-beta: misma evaluación y desempate que Minimax, menos nodos."""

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


class AlphaBetaAgent(BaseAgent):
    """Minimax optimizado con poda alfa-beta, idéntico en valor y jugada a Minimax."""

    agent_id = "alphabeta"
    display_name = "Minimax + Poda Alfa-Beta"
    description = "Minimax optimizado con poda alfa-beta, manteniendo igual valor y orden determinista."
    supports_depth = True
    default_depth = 3
    max_recommended_depth = 5
    is_implemented = True

    def select_move(
        self,
        state: GameState,
        depth: int = 3,
        seed: int | None = None,
        record_tree: bool = False,
    ) -> DecisionResult:
        """Devuelve la mejor jugada según Minimax con poda alfa-beta."""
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
        prunes = [0]
        node_counter = [0]
        maximizing = state.turn == PLAYER_X
        root_node: SearchNodeTrace | None = (
            self._build_root_trace(state, node_counter) if record_tree else None
        )

        alpha = float("-inf")
        beta = float("inf")
        best_value = float("-inf") if maximizing else float("inf")
        best_move: Move | None = None

        if not record_tree:
            for move in legal_moves:
                child_state = apply_move_unchecked(state, move)
                value = self._alpha_beta_fast(
                    state=child_state,
                    depth=depth - 1,
                    alpha=alpha,
                    beta=beta,
                    maximizing=not maximizing,
                    nodes=nodes,
                    prunes=prunes,
                )

                if (maximizing and value > best_value) or (
                    not maximizing and value < best_value
                ):
                    best_value, best_move = value, move

                if maximizing:
                    if best_value > alpha:
                        alpha = best_value
                else:
                    if best_value < beta:
                        beta = best_value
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

                value = self._alpha_beta_traced(
                    state=child_state,
                    depth=depth - 1,
                    alpha=alpha,
                    beta=beta,
                    maximizing=not maximizing,
                    nodes=nodes,
                    prunes=prunes,
                    level=1,
                    trace_node=child_node,
                    node_counter=node_counter,
                )

                if (maximizing and value > best_value) or (
                    not maximizing and value < best_value
                ):
                    best_value, best_move = value, move

                if maximizing:
                    if best_value > alpha:
                        alpha = best_value
                else:
                    if best_value < beta:
                        beta = best_value

            root_node.value = best_value
            root_node.alpha = alpha
            root_node.beta = beta
            self._mark_best_path(root_node, best_move)

        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return DecisionResult(
            agent_id=self.agent_id,
            move=best_move,
            metrics=self._build_metrics(state, elapsed_ms, nodes[0], prunes[0], depth, best_value),
            tree=root_node,
            notes="Alfa-beta con desempate por orden lexicográfico de movimientos.",
        )

    def _alpha_beta_fast(
        self,
        state: GameState,
        depth: int,
        alpha: float,
        beta: float,
        maximizing: bool,
        nodes: list[int],
        prunes: list[int],
    ) -> float:
        """Recursión alfa-beta optimizada sin construcción de trazas."""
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
                val = self._alpha_beta_fast(
                    apply_move_unchecked(state, move),
                    next_depth,
                    alpha,
                    beta,
                    next_max,
                    nodes,
                    prunes,
                )
                if val > best:
                    best = val
                if best > alpha:
                    alpha = best
                if beta <= alpha:
                    prunes[0] += 1
                    break
            return best
        else:
            best = float("inf")
            for move in legal_moves:
                val = self._alpha_beta_fast(
                    apply_move_unchecked(state, move),
                    next_depth,
                    alpha,
                    beta,
                    next_max,
                    nodes,
                    prunes,
                )
                if val < best:
                    best = val
                if best < beta:
                    beta = best
                if beta <= alpha:
                    prunes[0] += 1
                    break
            return best

    def _alpha_beta_traced(
        self,
        state: GameState,
        depth: int,
        alpha: float,
        beta: float,
        maximizing: bool,
        nodes: list[int],
        prunes: list[int],
        level: int,
        trace_node: SearchNodeTrace,
        node_counter: list[int],
    ) -> float:
        """Recursión alfa-beta con trazas completas para el visor gráfico."""
        nodes[0] += 1

        if depth == 0:
            status = evaluate_terminal_fast(state)
            if status.is_terminal:
                trace_node.node_type = "TERMINAL"
                value = self._terminal_value(status, state, 0)
            else:
                value = evaluate_state(state)
            trace_node.value = value
            trace_node.alpha = alpha
            trace_node.beta = beta
            return value

        status, legal_moves = evaluate_terminal_and_moves(state)
        if status.is_terminal:
            trace_node.node_type = "TERMINAL"
            value = self._terminal_value(status, state, depth)
            trace_node.value = value
            trace_node.alpha = alpha
            trace_node.beta = beta
            return value

        best = float("-inf") if maximizing else float("inf")
        next_depth = depth - 1
        next_level = level + 1

        for idx, move in enumerate(legal_moves):
            child_state = apply_move_unchecked(state, move)
            child_node = self._new_trace_node(
                state=child_state,
                parent_id=trace_node.node_id,
                move_note=move.to_notation(),
                depth=next_level,
                node_counter=node_counter,
            )
            trace_node.children.append(child_node)

            value = self._alpha_beta_traced(
                state=child_state,
                depth=next_depth,
                alpha=alpha,
                beta=beta,
                maximizing=not maximizing,
                nodes=nodes,
                prunes=prunes,
                level=next_level,
                trace_node=child_node,
                node_counter=node_counter,
            )

            if maximizing:
                if value > best:
                    best = value
                if best > alpha:
                    alpha = best
            else:
                if value < best:
                    best = value
                if best < beta:
                    beta = best

            if beta <= alpha:
                prunes[0] += 1
                trace_node.alpha = alpha
                trace_node.beta = beta
                self._append_pruned_children(
                    state=state,
                    parent_node=trace_node,
                    pending_moves=legal_moves[idx + 1 :],
                    alpha=alpha,
                    beta=beta,
                    level=level,
                    node_counter=node_counter,
                )
                break

        trace_node.value = best
        trace_node.alpha = alpha
        trace_node.beta = beta
        return best

    def _append_pruned_children(
        self,
        state: GameState,
        parent_node: SearchNodeTrace,
        pending_moves: list[Move],
        alpha: float,
        beta: float,
        level: int,
        node_counter: list[int],
    ) -> None:
        """Añade nodos fantasma marcados como podados para que el visor los muestre."""
        for skipped in pending_moves:
            pruned_state = apply_move_unchecked(state, skipped)
            pruned_status = evaluate_terminal_fast(pruned_state)
            node_type = "TERMINAL" if pruned_status.is_terminal else (
                "MAX" if pruned_state.turn == PLAYER_X else "MIN"
            )
            pruned_node = self._new_trace_node(
                state=pruned_state,
                parent_id=parent_node.node_id,
                move_note=skipped.to_notation(),
                depth=level + 1,
                node_counter=node_counter,
                node_type=node_type,
            )
            pruned_node.pruned = True
            pruned_node.alpha = alpha
            pruned_node.beta = beta
            parent_node.children.append(pruned_node)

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
            (
                child
                for child in root.children
                if child.move_notation == notation and not child.pruned
            ),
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
