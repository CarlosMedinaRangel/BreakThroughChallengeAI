"""Rutas REST de la aplicación Breakthrough AI Challenge."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.agents.base import AgentNotImplementedError
from app.agents.registry import agent_registry
from app.agents.stubs import build_structural_tree_preview
from app.api.schemas import (
    AIMoveRequest,
    CompareAgentsRequest,
    LoadPositionRequest,
    MoveRequest,
    NewGameRequest,
    PreviewTreeRequest,
)
from app.core.constants import BOARD_SIZE, PLAYER_O, PLAYER_X
from app.core.game_manager import PlayerSlotConfig, game_manager
from app.core.positions import list_preset_positions
from app.core.rules import evaluate_terminal

router = APIRouter(prefix="/api", tags=["Breakthrough"])


@router.get("/health")
def health_check() -> dict[str, str]:
    return {
        "status": "ok",
        "project": "Breakthrough 5x5 AI",
        "team": "Equipo 08 - UNET",
    }


@router.get("/meta")
def get_metadata() -> dict:
    """Devuelve los agentes registrados, posiciones predefinidas y reglas base."""
    return {
        "board_size": BOARD_SIZE,
        "agents": agent_registry.list_metadata(),
        "presets": list_preset_positions(),
        "rules_summary": [
            "Tablero 5x5: X inicia en filas 1-2 (avanza hacia fila 5); O en filas 4-5 (hacia fila 1).",
            "Movimiento recto hacia adelante solo a casilla vacía (prohibido capturar recto).",
            "Movimiento diagonal hacia adelante a casilla vacía o para capturar pieza rival.",
            "Prohibido retroceder o saltar piezas.",
            "Gana quien llega a la fila opuesta, elimina todas las piezas rivales o bloquea al rival.",
        ],
    }


@router.post("/game/new")
def create_game(payload: NewGameRequest) -> dict:
    try:
        px = PlayerSlotConfig(**payload.player_x.model_dump())
        po = PlayerSlotConfig(**payload.player_o.model_dump())
        for slot in (px, po):
            if slot.is_ai() and not agent_registry.has(slot.controller):
                raise ValueError(f"Agente no registrado: {slot.controller!r}.")

        session = game_manager.create_session(
            mode=payload.mode,
            player_x=px,
            player_o=po,
            preset_id=payload.preset_id,
            custom_position=payload.custom_position,
            max_plies=payload.max_plies,
        )
        return session.to_snapshot()
    except (ValueError, KeyError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/game/{session_id}")
def get_game(session_id: str) -> dict:
    try:
        return game_manager.get_session(session_id).to_snapshot()
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/game/{session_id}/reset")
def reset_game(session_id: str) -> dict:
    try:
        session = game_manager.reset_session(session_id)
        return session.to_snapshot()
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/game/{session_id}/move")
def play_human_move(session_id: str, payload: MoveRequest) -> dict:
    try:
        session = game_manager.apply_human_move(
            session_id=session_id,
            from_row=payload.from_row,
            from_col=payload.from_col,
            to_row=payload.to_row,
            to_col=payload.to_col,
        )
        return session.to_snapshot()
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/game/{session_id}/ai-move")
def play_ai_move(session_id: str, payload: AIMoveRequest) -> dict:
    try:
        session = game_manager.execute_ai_move(
            session_id=session_id,
            record_tree=payload.record_tree,
        )
        return session.to_snapshot()
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except AgentNotImplementedError as exc:
        raise HTTPException(status_code=501, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/game/{session_id}/load-position")
def load_position(session_id: str, payload: LoadPositionRequest) -> dict:
    try:
        session = game_manager.load_position_into_session(
            session_id=session_id,
            preset_id=payload.preset_id,
            custom_position=payload.custom_position,
        )
        return session.to_snapshot()
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/game/{session_id}/compare")
def compare_agents_on_position(session_id: str, payload: CompareAgentsRequest) -> dict:
    """Endpoint preparado para ejecutar comparativa directa (ej. Minimax vs Alfa-Beta)
    en la posición actual sin tener que jugar toda la partida.
    """
    try:
        session = game_manager.get_session(session_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    status = evaluate_terminal(session.current_state)
    if status.is_terminal:
        raise HTTPException(
            status_code=400,
            detail="La posición actual es terminal; carga una posición no terminal para comparar.",
        )

    results = []
    for agent_id in payload.agent_ids:
        if not agent_registry.has(agent_id):
            raise HTTPException(status_code=400, detail=f"Agente desconocido: {agent_id!r}.")
        agent = agent_registry.get(agent_id)
        try:
            decision = agent.select_move(
                state=session.current_state,
                depth=payload.depth,
                record_tree=payload.record_tree,
            )
            results.append(decision.to_dict())
        except AgentNotImplementedError as exc:
            results.append(
                {
                    "agent_id": agent_id,
                    "implemented": False,
                    "message": str(exc),
                }
            )

    return {
        "position_name": session.position_name,
        "turn": session.current_state.turn,
        "depth": payload.depth,
        "min_distance_x": session.current_state.min_distance_to_goal(PLAYER_X),
        "min_distance_o": session.current_state.min_distance_to_goal(PLAYER_O),
        "results": results,
    }


@router.post("/game/{session_id}/preview-tree")
def preview_structural_tree(session_id: str, payload: PreviewTreeRequest) -> dict:
    """Genera un árbol estructural de jugadas legales reales para probar el Visor Gráfico."""
    try:
        session = game_manager.get_session(session_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    tree, nodes_count = build_structural_tree_preview(
        state=session.current_state,
        max_depth=payload.depth,
        branch_limit=payload.branch_limit,
    )
    return {
        "session_id": session_id,
        "position_name": session.position_name,
        "turn": session.current_state.turn,
        "nodes_visited": nodes_count,
        "depth": payload.depth,
        "note": "Vista previa estructural de movimientos legales (sin evaluación heurística).",
        "tree": tree.to_dict(),
    }
