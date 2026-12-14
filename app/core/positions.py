"""Catálogo de las 4 posiciones de prueba exigidas por la Sección 7 del PDF y cargador JSON.

Posiciones requeridas por la especificación:
1. Inicial / Intermedia
2. Táctica de victoria o defensa
3. Terminal
4. Caso límite
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.core.constants import PLAYER_O, PLAYER_X
from app.core.models import GameState
from app.core.rules import validate_board_matrix


@dataclass(frozen=True)
class PresetPosition:
    position_id: str
    name: str
    category: str
    description: str
    turn: str
    board: list[list[str]]
    expected_note: str
    max_plies: int | None = None

    def to_state(self) -> GameState:
        return GameState.from_matrix(
            matrix=self.board,
            turn=self.turn,
            ply_count=0,
            max_plies=self.max_plies,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "position_id": self.position_id,
            "name": self.name,
            "category": self.category,
            "description": self.description,
            "turn": self.turn,
            "board": self.board,
            "expected_note": self.expected_note,
            "max_plies": self.max_plies,
        }


PRESET_POSITIONS: dict[str, PresetPosition] = {
    "pos_1_inicial_intermedia": PresetPosition(
        position_id="pos_1_inicial_intermedia",
        name="1. Inicial / Intermedia",
        category="inicial_intermedia",
        description=(
            "Posición intermedia alcanzable con choques diagonales activos y avances "
            "hacia casillas vacías."
        ),
        turn=PLAYER_X,
        board=[
            ["X", ".", "X", ".", "X"],
            [".", "X", ".", "X", "."],
            [".", ".", "X", "O", "."],
            ["O", ".", "O", ".", "O"],
            [".", "O", ".", "O", "."],
        ],
        expected_note="Permite verificar captura diagonal, movimiento diagonal a vacío y evaluación intermedia.",
    ),
    "pos_2_tactica": PresetPosition(
        position_id="pos_2_tactica",
        name="2. Táctica (Victoria / Defensa)",
        category="tactica",
        description=(
            "X tiene un peón en fila 4 (B4) listo para coronar en fila 5 y a la vez "
            "opciones de captura diagonal, mientras O amenaza avanzar hacia fila 1."
        ),
        turn=PLAYER_X,
        board=[
            ["X", ".", ".", ".", "."],
            [".", "O", "X", ".", "."],
            [".", ".", ".", "O", "."],
            [".", "X", ".", ".", "O"],
            [".", ".", ".", "O", "."],
        ],
        expected_note="Evalúa si el agente prioriza la llegada inmediata a fila 5 frente a capturar.",
    ),
    "pos_3_terminal": PresetPosition(
        position_id="pos_3_terminal",
        name="3. Terminal (Victoria por Llegada)",
        category="terminal",
        description="Una pieza X ya alcanzó la fila 5 (fila meta). No existen acciones legales adicionales.",
        turn=PLAYER_O,
        board=[
            ["X", ".", ".", ".", "."],
            [".", "X", ".", ".", "."],
            [".", ".", "O", ".", "."],
            [".", ".", ".", "O", "."],
            [".", ".", "X", ".", "O"],
        ],
        expected_note="Estado terminal inmediato: gana X por llegada a la fila opuesta.",
    ),
    "pos_4_limite": PresetPosition(
        position_id="pos_4_limite",
        name="4. Caso Límite (Bloqueo Frontal en Borde)",
        category="limite",
        description=(
            "Peón X en el borde izquierdo (A2) bloqueado frontalmente por O en A3. "
            "Valida la prohibición de captura recta y retroceso."
        ),
        turn=PLAYER_X,
        board=[
            [".", ".", ".", ".", "."],
            ["X", ".", ".", ".", "."],
            ["O", ".", ".", ".", "."],
            [".", ".", ".", ".", "."],
            [".", ".", ".", ".", "O"],
        ],
        expected_note="Única acción legal para X: A2-B3 (diagonal a vacío). Prohibido A2xA3 y A2-A1.",
    ),
}


def list_preset_positions() -> list[dict[str, Any]]:
    """Devuelve el catálogo serializado de las 4 posiciones predefinidas del PDF."""
    return [pos.to_dict() for pos in PRESET_POSITIONS.values()]


def get_preset_position(position_id: str) -> PresetPosition:
    """Busca una posición predefinida por identificador."""
    if position_id not in PRESET_POSITIONS:
        raise KeyError(f"Posición predefinida no encontrada: {position_id!r}.")
    return PRESET_POSITIONS[position_id]


def load_position_from_payload(payload: dict[str, Any]) -> tuple[GameState, dict[str, Any]]:
    """Carga y valida un `GameState` desde un diccionario JSON externo."""
    if "board" not in payload:
        raise ValueError("El JSON debe incluir el campo 'board' (matriz 5x5).")

    board = payload["board"]
    validate_board_matrix(board)

    turn = payload.get("turn", PLAYER_X)
    if turn not in (PLAYER_X, PLAYER_O):
        raise ValueError(f"El campo 'turn' debe ser 'X' u 'O', recibido: {turn!r}.")

    ply_count = int(payload.get("ply_count", 0))
    if ply_count < 0:
        raise ValueError("El campo 'ply_count' no puede ser negativo.")

    max_plies_raw = payload.get("max_plies")
    max_plies = int(max_plies_raw) if max_plies_raw is not None else None
    if max_plies is not None and max_plies <= 0:
        raise ValueError("El campo 'max_plies' debe ser un entero positivo o null.")

    state = GameState.from_matrix(
        matrix=board,
        turn=turn,
        ply_count=ply_count,
        max_plies=max_plies,
    )
    metadata = {
        "name": payload.get("name", "Posición personalizada (JSON)"),
        "description": payload.get("description", "Cargada manualmente por el usuario."),
    }
    return state, metadata
