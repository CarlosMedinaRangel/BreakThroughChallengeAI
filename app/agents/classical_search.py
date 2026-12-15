"""Exploración de búsqueda clásica (BFS, DFS y DLS) hasta profundidad controlada.

Sirve para la comparación estructural de la Sección 6 frente a la búsqueda adversaria
recursiva de Minimax (nodos generados por nivel y profundidad máxima alcanzada).
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass

from app.core.models import GameState
from app.core.rules import apply_move, evaluate_terminal, get_legal_moves


@dataclass(frozen=True)
class ClassicalSearchSummary:
    algorithm: str
    max_depth: int
    total_nodes: int
    nodes_by_level: dict[int, int]
    terminal_nodes_found: int


def _validate_max_depth(max_depth: int) -> None:
    if isinstance(max_depth, bool) or not isinstance(max_depth, int) or max_depth < 0:
        raise ValueError("max_depth debe ser un entero no negativo.")


def run_bfs_bounded(initial_state: GameState, max_depth: int = 2) -> ClassicalSearchSummary:
    """Búsqueda en anchura (BFS) acotada por profundidad."""
    _validate_max_depth(max_depth)
    nodes_by_level: dict[int, int] = {d: 0 for d in range(max_depth + 1)}
    queue: deque[tuple[GameState, int]] = deque([(initial_state, 0)])
    total_nodes = 0
    terminals = 0

    while queue:
        state, depth = queue.popleft()
        total_nodes += 1
        nodes_by_level[depth] += 1

        if evaluate_terminal(state).is_terminal:
            terminals += 1
            continue

        if depth < max_depth:
            for move in sorted(get_legal_moves(state)):
                queue.append((apply_move(state, move), depth + 1))

    return ClassicalSearchSummary(
        algorithm="BFS",
        max_depth=max_depth,
        total_nodes=total_nodes,
        nodes_by_level=nodes_by_level,
        terminal_nodes_found=terminals,
    )


def run_dfs_dls_bounded(
    initial_state: GameState, max_depth: int = 2, label: str = "DLS"
) -> ClassicalSearchSummary:
    """Búsqueda en profundidad limitada (DLS / DFS acotado)."""
    _validate_max_depth(max_depth)
    nodes_by_level: dict[int, int] = {d: 0 for d in range(max_depth + 1)}
    total_nodes = 0
    terminals = 0

    def _recurse(state: GameState, depth: int) -> None:
        nonlocal total_nodes, terminals
        total_nodes += 1
        nodes_by_level[depth] += 1

        if evaluate_terminal(state).is_terminal:
            terminals += 1
            return

        if depth < max_depth:
            for move in sorted(get_legal_moves(state)):
                _recurse(apply_move(state, move), depth + 1)

    _recurse(initial_state, 0)
    return ClassicalSearchSummary(
        algorithm=label,
        max_depth=max_depth,
        total_nodes=total_nodes,
        nodes_by_level=nodes_by_level,
        terminal_nodes_found=terminals,
    )