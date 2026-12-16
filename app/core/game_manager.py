"""Gestor de sesiones de partida, historial de jugadas e integración con agentes."""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from typing import Any

from app.agents.base import DecisionMetrics, SearchNodeTrace
from app.agents.registry import agent_registry
from app.core.constants import PLAYER_O, PLAYER_X
from app.core.models import GameState, Move
from app.core.positions import get_preset_position, load_position_from_payload
from app.core.rules import apply_move, create_initial_state, evaluate_terminal, get_legal_moves


@dataclass
class PlayerSlotConfig:
    """Configuración de un bando (X u O): humano o agente IA."""

    controller: str = "human"  # "human" | "random" | "minimax" | "alphabeta"
    name: str = "Jugador"
    depth: int = 2
    seed: int | None = None

    def is_ai(self) -> bool:
        return self.controller != "human"

    def to_dict(self) -> dict[str, Any]:
        return {
            "controller": self.controller,
            "name": self.name,
            "depth": self.depth,
            "seed": self.seed,
            "is_ai": self.is_ai(),
        }


@dataclass
class MoveHistoryEntry:
    """Registro individual de cada jugada ejecutada en la sesión."""

    ply: int
    player: str
    controller: str
    move: Move
    board_after: list[list[str]]
    min_distance_x: int | None
    min_distance_o: int | None
    metrics: dict[str, Any] | None = None
    tree: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "ply": self.ply,
            "player": self.player,
            "controller": self.controller,
            "move": self.move.to_dict(),
            "board_after": self.board_after,
            "min_distance_x": self.min_distance_x,
            "min_distance_o": self.min_distance_o,
            "metrics": self.metrics,
            "tree": self.tree,
        }


@dataclass
class GameSession:
    """Contiene el ciclo de vida completo de una partida activa."""

    session_id: str
    initial_state: GameState
    current_state: GameState
    player_x: PlayerSlotConfig
    player_o: PlayerSlotConfig
    mode: str = "hvh"  # "hvh" | "hvai" | "aivai"
    position_name: str = "Posición Inicial (Estándar)"
    history: list[MoveHistoryEntry] = field(default_factory=list)
    last_decision: dict[str, Any] | None = None

    def active_player_config(self) -> PlayerSlotConfig:
        return self.player_x if self.current_state.turn == PLAYER_X else self.player_o

    def to_snapshot(self) -> dict[str, Any]:
        status = evaluate_terminal(self.current_state)
        legal_moves = get_legal_moves(self.current_state)
        return {
            "session_id": self.session_id,
            "mode": self.mode,
            "position_name": self.position_name,
            "state": self.current_state.to_dict(),
            "status": status.to_dict(),
            "legal_moves": [m.to_dict() for m in legal_moves],
            "players": {
                PLAYER_X: self.player_x.to_dict(),
                PLAYER_O: self.player_o.to_dict(),
            },
            "last_decision": self.last_decision,
            "history": [entry.to_dict() for entry in self.history],
        }


class GameManager:
    """Administra sesiones activas en memoria y coordina jugadas humanas o de IA."""

    def __init__(self) -> None:
        self._sessions: dict[str, GameSession] = {}

    def create_session(
        self,
        mode: str = "hvh",
        player_x: PlayerSlotConfig | None = None,
        player_o: PlayerSlotConfig | None = None,
        preset_id: str | None = None,
        custom_position: dict[str, Any] | None = None,
        max_plies: int | None = None,
    ) -> GameSession:
        position_name = "Posición Inicial (Estándar)"
        if custom_position is not None:
            initial_state, meta = load_position_from_payload(custom_position)
            position_name = meta["name"]
        elif preset_id:
            preset = get_preset_position(preset_id)
            initial_state = preset.to_state()
            position_name = preset.name
        else:
            initial_state = create_initial_state(max_plies=max_plies)

        if max_plies is not None and initial_state.max_plies is None:
            initial_state = GameState(
                board=initial_state.board,
                turn=initial_state.turn,
                ply_count=initial_state.ply_count,
                max_plies=max_plies,
            )

        px = player_x or PlayerSlotConfig(controller="human", name="Jugador 1")
        po = player_o or PlayerSlotConfig(controller="human", name="Jugador 2")

        session_id = uuid.uuid4().hex[:12]
        session = GameSession(
            session_id=session_id,
            initial_state=initial_state,
            current_state=initial_state,
            player_x=px,
            player_o=po,
            mode=mode,
            position_name=position_name,
        )
        self._sessions[session_id] = session
        return session

    def get_session(self, session_id: str) -> GameSession:
        if session_id not in self._sessions:
            raise KeyError(f"Sesión no encontrada: {session_id!r}.")
        return self._sessions[session_id]

    def reset_session(self, session_id: str) -> GameSession:
        session = self.get_session(session_id)
        session.current_state = session.initial_state
        session.history.clear()
        session.last_decision = None
        return session

    def load_position_into_session(
        self,
        session_id: str,
        preset_id: str | None = None,
        custom_position: dict[str, Any] | None = None,
    ) -> GameSession:
        session = self.get_session(session_id)
        if custom_position is not None:
            new_state, meta = load_position_from_payload(custom_position)
            session.position_name = meta["name"]
        elif preset_id:
            preset = get_preset_position(preset_id)
            new_state = preset.to_state()
            session.position_name = preset.name
        else:
            new_state = create_initial_state()
            session.position_name = "Posición Inicial (Estándar)"

        session.initial_state = new_state
        session.current_state = new_state
        session.history.clear()
        session.last_decision = None
        return session

    def apply_human_move(
        self,
        session_id: str,
        from_row: int,
        from_col: int,
        to_row: int,
        to_col: int,
    ) -> GameSession:
        session = self.get_session(session_id)
        acting_player = session.current_state.turn
        slot = session.active_player_config()

        if slot.is_ai():
            raise ValueError(
                f"El turno actual ({acting_player}) está controlado por el agente '{slot.controller}'."
            )

        legal = get_legal_moves(session.current_state)
        matched = next(
            (
                m
                for m in legal
                if m.from_row == from_row
                and m.from_col == from_col
                and m.to_row == to_row
                and m.to_col == to_col
            ),
            None,
        )
        if matched is None:
            raise ValueError("Movimiento ilegal según las reglas de Breakthrough 5x5.")

        next_state = apply_move(session.current_state, matched)
        session.current_state = next_state

        entry = MoveHistoryEntry(
            ply=next_state.ply_count,
            player=acting_player,
            controller="human",
            move=matched,
            board_after=next_state.to_matrix(),
            min_distance_x=next_state.min_distance_to_goal(PLAYER_X),
            min_distance_o=next_state.min_distance_to_goal(PLAYER_O),
        )
        session.history.append(entry)
        session.last_decision = {
            "agent_id": "human",
            "player": acting_player,
            "move": matched.to_dict(),
            "metrics": DecisionMetrics(
                nodes_visited=0,
                prunes=0,
                time_ms=0.0,
                depth=0,
                value=None,
                min_distance_x=next_state.min_distance_to_goal(PLAYER_X),
                min_distance_o=next_state.min_distance_to_goal(PLAYER_O),
            ).to_dict(),
            "tree": None,
        }
        return session

    def execute_ai_move(
        self,
        session_id: str,
        record_tree: bool = True,
    ) -> GameSession:
        """Invoca al agente correspondiente al turno actual y aplica su jugada."""
        session = self.get_session(session_id)
        status = evaluate_terminal(session.current_state)
        if status.is_terminal:
            raise ValueError("La partida ya finalizó; no se pueden ejecutar más jugadas.")

        acting_player = session.current_state.turn
        slot = session.active_player_config()
        if not slot.is_ai():
            raise ValueError(f"El turno actual ({acting_player}) corresponde a un jugador humano.")

        agent = agent_registry.get(slot.controller)
        t0 = time.perf_counter()
        decision = agent.select_move(
            state=session.current_state,
            depth=slot.depth,
            seed=(slot.seed + session.current_state.ply_count) if slot.seed is not None else None,
            record_tree=record_tree,
        )
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        if decision.metrics.time_ms == 0.0:
            decision.metrics.time_ms = elapsed_ms

        if decision.move is None:
            raise ValueError(f"El agente '{slot.controller}' no devolvió ninguna acción válida.")

        next_state = apply_move(session.current_state, decision.move)
        session.current_state = next_state
        decision.metrics.min_distance_x = next_state.min_distance_to_goal(PLAYER_X)
        decision.metrics.min_distance_o = next_state.min_distance_to_goal(PLAYER_O)

        decision_dict = decision.to_dict()
        decision_dict["player"] = acting_player
        session.last_decision = decision_dict

        entry = MoveHistoryEntry(
            ply=next_state.ply_count,
            player=acting_player,
            controller=slot.controller,
            move=decision.move,
            board_after=next_state.to_matrix(),
            min_distance_x=decision.metrics.min_distance_x,
            min_distance_o=decision.metrics.min_distance_o,
            metrics=decision.metrics.to_dict(),
            tree=decision.tree.to_dict() if isinstance(decision.tree, SearchNodeTrace) else None,
        )
        session.history.append(entry)
        return session


game_manager = GameManager()
