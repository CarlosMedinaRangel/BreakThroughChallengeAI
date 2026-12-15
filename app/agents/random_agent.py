"""Agente aleatorio uniforme entre acciones legales con semilla reproducible."""

from __future__ import annotations

import random
import time

from app.agents.base import BaseAgent, DecisionMetrics, DecisionResult
from app.core.models import GameState
from app.core.rules import get_legal_moves


class RandomAgent(BaseAgent):
    """Selecciona uniformemente entre los movimientos legales usando una semilla opcional."""

    agent_id = "random"
    display_name = "Agente Aleatorio"
    description = "Selección uniforme entre acciones legales con semilla reproducible."
    supports_depth = False
    default_depth = 1
    max_recommended_depth = 1
    is_implemented = True

    def select_move(
        self,
        state: GameState,
        depth: int = 1,
        seed: int | None = None,
        record_tree: bool = False,
    ) -> DecisionResult:
        """Devuelve una jugada legal aleatoria sin mutar `state`."""
        t0 = time.perf_counter()
        legal_moves = get_legal_moves(state)

        if not legal_moves:
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            return DecisionResult(
                agent_id=self.agent_id,
                move=None,
                metrics=self._build_metrics(state, elapsed_ms),
                tree=None,
                notes="Sin movimientos legales (estado terminal o bloqueado).",
            )

        rng = random.Random(seed)
        ordered_moves = sorted(legal_moves)
        chosen = rng.choice(ordered_moves)

        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        return DecisionResult(
            agent_id=self.agent_id,
            move=chosen,
            metrics=self._build_metrics(state, elapsed_ms),
            tree=None,
            notes="Selección aleatoria uniforme con semilla reproducible.",
        )

    def _build_metrics(self, state: GameState, elapsed_ms: float) -> DecisionMetrics:
        """Construye las métricas del agente aleatorio (sin nodos ni podas)."""
        return DecisionMetrics(
            nodes_visited=0,
            prunes=0,
            time_ms=elapsed_ms,
            depth=0,
            value=None,
            min_distance_x=state.min_distance_to_goal("X"),
            min_distance_o=state.min_distance_to_goal("O"),
        )
