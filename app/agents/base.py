"""Contratos base para agentes IA, métricas de decisión y trazas del árbol de búsqueda.

Esta capa define la interfaz implementada por los agentes Aleatorio, Minimax y
Minimax con Poda Alfa-Beta, manteniendo el motor de juego, la API y el visor
gráfico completamente desacoplados.
"""

from __future__ import annotations

import math
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from app.core.models import GameState, Move


class AgentNotImplementedError(NotImplementedError):
    """Se lanza cuando se invoca un agente que aún no dispone de implementación."""


def _serialize_bound(val: float | None) -> float | str | None:
    """Convierte cotas flotantes (±inf / nan) a valores seguros para JSON estricto."""
    if val is None:
        return None
    if math.isinf(val):
        return "+∞" if val > 0 else "-∞"
    if math.isnan(val):
        return None
    return round(val, 4)


@dataclass
class SearchNodeTrace:
    """Nodo serializable del árbol de búsqueda para el Visor Gráfico de la web."""

    node_id: str
    parent_id: str | None
    move_notation: str | None
    player_turn: str
    node_type: str  # "ROOT" | "MAX" | "MIN" | "TERMINAL" | "CUTOFF" | "PREVIEW"
    depth: int
    value: float | None = None
    alpha: float | None = None
    beta: float | None = None
    pruned: bool = False
    is_best_path: bool = False
    board_preview: list[list[str]] | None = None
    children: list[SearchNodeTrace] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "node_id": self.node_id,
            "parent_id": self.parent_id,
            "move_notation": self.move_notation,
            "player_turn": self.player_turn,
            "node_type": self.node_type,
            "depth": self.depth,
            "value": _serialize_bound(self.value),
            "alpha": _serialize_bound(self.alpha),
            "beta": _serialize_bound(self.beta),
            "pruned": self.pruned,
            "is_best_path": self.is_best_path,
            "board_preview": self.board_preview,
            "children": [child.to_dict() for child in self.children],
        }


@dataclass
class DecisionMetrics:
    """Métricas exigidas por la especificación del proyecto para cada decisión."""

    nodes_visited: int = 0
    prunes: int = 0
    time_ms: float = 0.0
    depth: int = 0
    value: float | None = None
    min_distance_x: int | None = None
    min_distance_o: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "nodes_visited": self.nodes_visited,
            "prunes": self.prunes,
            "time_ms": round(self.time_ms, 3),
            "depth": self.depth,
            "value": _serialize_bound(self.value),
            "min_distance_x": self.min_distance_x,
            "min_distance_o": self.min_distance_o,
        }


@dataclass
class DecisionResult:
    """Resultado estandarizado devuelto por cualquier agente IA."""

    agent_id: str
    move: Move | None
    metrics: DecisionMetrics
    tree: SearchNodeTrace | None = None
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "agent_id": self.agent_id,
            "move": self.move.to_dict() if self.move else None,
            "metrics": self.metrics.to_dict(),
            "tree": self.tree.to_dict() if self.tree else None,
            "notes": self.notes,
        }


class BaseAgent(ABC):
    """Clase abstracta que deben implementar todos los agentes del proyecto."""

    agent_id: str = ""
    display_name: str = ""
    description: str = ""
    supports_depth: bool = False
    default_depth: int = 2
    max_recommended_depth: int = 4
    is_implemented: bool = False

    def metadata(self) -> dict[str, Any]:
        return {
            "agent_id": self.agent_id,
            "display_name": self.display_name,
            "description": self.description,
            "supports_depth": self.supports_depth,
            "default_depth": self.default_depth,
            "max_recommended_depth": self.max_recommended_depth,
            "is_implemented": self.is_implemented,
        }

    @abstractmethod
    def select_move(
        self,
        state: GameState,
        depth: int = 2,
        seed: int | None = None,
        record_tree: bool = False,
    ) -> DecisionResult:
        """Calcula la siguiente jugada legal para `state.turn` sin mutar `state`."""
