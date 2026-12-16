"""Esquemas Pydantic para validación de peticiones y respuestas de la API."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class PlayerConfigSchema(BaseModel):
    controller: str = Field(default="human", description="'human' o agent_id registrado")
    name: str = Field(default="Jugador", min_length=1, max_length=32)
    depth: int = Field(default=2, ge=1, le=6)
    seed: int | None = None


class NewGameRequest(BaseModel):
    mode: Literal["hvh", "hvai", "aivai"] = "hvh"
    player_x: PlayerConfigSchema = Field(default_factory=lambda: PlayerConfigSchema(name="Jugador 1"))
    player_o: PlayerConfigSchema = Field(default_factory=lambda: PlayerConfigSchema(name="Jugador 2"))
    preset_id: str | None = None
    custom_position: dict[str, Any] | None = None
    max_plies: int | None = Field(default=None, ge=1, le=200)


class MoveRequest(BaseModel):
    from_row: int = Field(ge=0, le=4)
    from_col: int = Field(ge=0, le=4)
    to_row: int = Field(ge=0, le=4)
    to_col: int = Field(ge=0, le=4)


class AIMoveRequest(BaseModel):
    record_tree: bool = True


class LoadPositionRequest(BaseModel):
    preset_id: str | None = None
    custom_position: dict[str, Any] | None = None


class CompareEntrySchema(BaseModel):
    agent_id: str = Field(description="Identificador del agente registrado (ej. minimax, alphabeta, random)")
    depth: int = Field(default=2, ge=1, le=5)
    seed: int | None = None
    label: str | None = Field(default=None, max_length=48)


class CompareAgentsRequest(BaseModel):
    agent_ids: list[str] = Field(default_factory=lambda: ["minimax", "alphabeta"], min_length=1)
    depth: int = Field(default=2, ge=1, le=5)
    entries: list[CompareEntrySchema] | None = None
    record_tree: bool = True


class PreviewTreeRequest(BaseModel):
    depth: int = Field(default=2, ge=1, le=2)
    branch_limit: int = Field(default=4, ge=1, le=8)
