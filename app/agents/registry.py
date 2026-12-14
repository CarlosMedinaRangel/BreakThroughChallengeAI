"""Registro central de agentes disponibles para desacoplar la API de las implementaciones."""

from __future__ import annotations

from typing import Any

from app.agents.base import BaseAgent
from app.agents.stubs import AlphaBetaAgentStub, MinimaxAgentStub, RandomAgentStub


class AgentRegistry:
    """Mantiene el catálogo de agentes configurados en la aplicación."""

    def __init__(self) -> None:
        self._agents: dict[str, BaseAgent] = {}

    def register(self, agent: BaseAgent) -> None:
        if not agent.agent_id:
            raise ValueError("Todo agente debe definir un `agent_id` no vacío.")
        self._agents[agent.agent_id] = agent

    def get(self, agent_id: str) -> BaseAgent:
        if agent_id not in self._agents:
            raise KeyError(f"Agente desconocido: {agent_id!r}.")
        return self._agents[agent_id]

    def list_metadata(self) -> list[dict[str, Any]]:
        return [agent.metadata() for agent in self._agents.values()]

    def has(self, agent_id: str) -> bool:
        return agent_id in self._agents


agent_registry = AgentRegistry()
agent_registry.register(RandomAgentStub())
agent_registry.register(MinimaxAgentStub())
agent_registry.register(AlphaBetaAgentStub())
