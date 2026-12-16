"""Rutas REST de la aplicación Breakthrough AI Challenge."""

from __future__ import annotations

import csv
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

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

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RESULTS_DIR = PROJECT_ROOT / "results"

LAB_EXPERIMENT_META: dict[str, dict[str, str]] = {
    "exp1_minimax_vs_alphabeta.csv": {
        "title": "Exp. 1 · Minimax vs Alfa-Beta (Posiciones PDF)",
        "description": "Comparación de jugada, valor, nodos, podas, reducción % y mediana de tiempo (ms) en tablero inicial y las 4 posiciones del PDF.",
    },
    "exp2_resumen_vs_random.csv": {
        "title": "Exp. 2 · Resumen de Partidas vs Aleatorio",
        "description": "Porcentaje de victorias, empates y derrotas en 10 partidas reproducibles (5 como X y 5 como O) a profundidad 2.",
    },
    "exp2_partidas_vs_random.csv": {
        "title": "Exp. 2 · Detalle de las 20 Partidas vs Aleatorio",
        "description": "Registro individual de semillas, bando, ganador, motivo de término y número de plies.",
    },
    "exp3_metrica_particular.csv": {
        "title": "Exp. 3 · Métrica Particular (Llegada vs Captura y Carrera)",
        "description": "Validación de prioridad táctica de coronación inmediata y evolución de distancias mínimas a meta (prof. 2 y 3).",
    },
    "exp4_busqueda_clasica_vs_minimax.csv": {
        "title": "Exp. 4 · Búsqueda Clásica (BFS / DLS-DFS) vs Minimax",
        "description": "Conteo exacto de nodos por nivel en profundidad 2 y 3 desde la posición inicial.",
    },
}


def _read_csv_datasets() -> list[dict[str, Any]]:
    datasets: list[dict[str, Any]] = []
    if not RESULTS_DIR.exists():
        return datasets

    ordered_names = list(LAB_EXPERIMENT_META.keys())
    extra_names = sorted(
        p.name for p in RESULTS_DIR.glob("*.csv") if p.name not in LAB_EXPERIMENT_META
    )
    for fname in ordered_names + extra_names:
        fpath = RESULTS_DIR / fname
        if not fpath.is_file():
            continue
        with fpath.open("r", encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            headers = list(reader.fieldnames or [])
            rows = list(reader)
        meta = LAB_EXPERIMENT_META.get(
            fname,
            {"title": fname, "description": "Archivo CSV de resultados experimentales."},
        )
        datasets.append(
            {
                "filename": fname,
                "title": meta["title"],
                "description": meta["description"],
                "headers": headers,
                "row_count": len(rows),
                "rows": rows,
                "updated_at": time.strftime(
                    "%Y-%m-%d %H:%M:%S", time.localtime(fpath.stat().st_mtime)
                ),
            }
        )
    return datasets


def _compute_lab_summary(datasets: list[dict[str, Any]]) -> dict[str, Any]:
    by_name = {d["filename"]: d["rows"] for d in datasets}
    exp1 = by_name.get("exp1_minimax_vs_alphabeta.csv", [])
    exp2 = by_name.get("exp2_resumen_vs_random.csv", [])

    ab_reductions = [
        float(r["reduccion_nodos_pct"])
        for r in exp1
        if r.get("agente") == "alphabeta" and r.get("jugada") != "TERMINAL"
    ]
    avg_reduction = round(sum(ab_reductions) / len(ab_reductions), 2) if ab_reductions else 0.0
    max_reduction = round(max(ab_reductions), 2) if ab_reductions else 0.0

    win_rates = {
        r["agente"]: float(r["pct_victorias"])
        for r in exp2
        if "agente" in r and "pct_victorias" in r
    }
    return {
        "datasets_count": len(datasets),
        "avg_ab_node_reduction_pct": avg_reduction,
        "max_ab_node_reduction_pct": max_reduction,
        "win_rate_vs_random": win_rates,
    }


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
    """Compara dos o más agentes (con profundidades independientes opcionales) en la posición actual."""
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

    if payload.entries:
        specs = [
            {
                "agent_id": e.agent_id,
                "depth": e.depth,
                "seed": e.seed,
                "label": e.label,
            }
            for e in payload.entries
        ]
    else:
        specs = [
            {
                "agent_id": aid,
                "depth": payload.depth,
                "seed": None,
                "label": None,
            }
            for aid in payload.agent_ids
        ]

    results = []
    for idx, spec in enumerate(specs):
        agent_id = spec["agent_id"]
        if not agent_registry.has(agent_id):
            raise HTTPException(status_code=400, detail=f"Agente desconocido: {agent_id!r}.")
        agent = agent_registry.get(agent_id)
        try:
            decision = agent.select_move(
                state=session.current_state,
                depth=spec["depth"],
                seed=spec["seed"],
                record_tree=payload.record_tree,
            )
            item = decision.to_dict()
            item["display_name"] = agent.display_name
            item["requested_depth"] = spec["depth"]
            item["label"] = spec["label"] or f"Modelo {chr(65 + idx)}"
            results.append(item)
        except AgentNotImplementedError as exc:
            results.append(
                {
                    "agent_id": agent_id,
                    "display_name": agent.display_name,
                    "label": spec["label"] or f"Modelo {chr(65 + idx)}",
                    "implemented": False,
                    "message": str(exc),
                }
            )

    return {
        "position_name": session.position_name,
        "turn": session.current_state.turn,
        "depth": specs[0]["depth"] if specs else payload.depth,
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


# =============================================================================
# LABORATORIO DE PRUEBAS Y MÉTRICAS EXPERIMENTALES (/api/lab/*)
# =============================================================================


@router.get("/lab/results")
def get_lab_results() -> dict[str, Any]:
    """Devuelve todos los archivos CSV experimentales de `results/` en formato estructurado."""
    datasets = _read_csv_datasets()
    return {
        "summary": _compute_lab_summary(datasets),
        "datasets": datasets,
    }


@router.post("/lab/run-tests")
def run_unit_test_suite() -> dict[str, Any]:
    """Ejecuta la suite de pruebas unitarias e integración y devuelve resultados detallados."""
    t0 = time.perf_counter()
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "-v", "tests/test_rules_skeleton.py"],
        cwd=str(PROJECT_ROOT),
        capture_output=True,
        text=True,
        timeout=60,
    )
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    raw_output = (proc.stderr or "") + ("\n" + proc.stdout if proc.stdout else "")

    cases: list[dict[str, str]] = []
    lines = [ln.rstrip() for ln in raw_output.splitlines()]
    pattern_inline = re.compile(r"^(test_\w+)\s+\(([^)]+)\)\s+\.\.\.\s+(ok|FAIL|ERROR|skipped.*)$")
    pattern_header = re.compile(r"^(test_\w+)\s+\(([^)]+)\)\s*$")
    pattern_doc_status = re.compile(r"^(.*?)\s+\.\.\.\s+(ok|FAIL|ERROR|skipped.*)$")

    i = 0
    while i < len(lines):
        ln = lines[i]
        m_inline = pattern_inline.match(ln)
        if m_inline:
            name, full_ref, status = m_inline.groups()
            cases.append(
                {
                    "name": name,
                    "suite": full_ref.split(".")[-2] if "." in full_ref else full_ref,
                    "description": "",
                    "status": "ok" if status == "ok" else status,
                }
            )
            i += 1
            continue

        m_hdr = pattern_header.match(ln)
        if m_hdr and i + 1 < len(lines):
            m_next = pattern_doc_status.match(lines[i + 1])
            if m_next:
                name, full_ref = m_hdr.groups()
                desc, status = m_next.groups()
                cases.append(
                    {
                        "name": name,
                        "suite": full_ref.split(".")[-2] if "." in full_ref else full_ref,
                        "description": desc.strip(),
                        "status": "ok" if status == "ok" else status,
                    }
                )
                i += 2
                continue
        i += 1

    passed = sum(1 for c in cases if c["status"] == "ok")
    failed = len(cases) - passed
    return {
        "success": proc.returncode == 0,
        "total": len(cases),
        "passed": passed,
        "failed": failed,
        "elapsed_ms": elapsed_ms,
        "cases": cases,
        "raw_output": raw_output.strip(),
    }


@router.post("/lab/run-experiments")
def run_experiments_suite() -> dict[str, Any]:
    """Re-ejecuta `scripts.run_experiments` y devuelve las tablas CSV actualizadas."""
    t0 = time.perf_counter()
    proc = subprocess.run(
        [sys.executable, "-m", "scripts.run_experiments"],
        cwd=str(PROJECT_ROOT),
        capture_output=True,
        text=True,
        timeout=120,
    )
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    if proc.returncode != 0:
        raise HTTPException(
            status_code=500,
            detail=f"Error ejecutando experimentos: {(proc.stderr or proc.stdout).strip()}",
        )
    datasets = _read_csv_datasets()
    return {
        "success": True,
        "elapsed_ms": elapsed_ms,
        "summary": _compute_lab_summary(datasets),
        "datasets": datasets,
        "log": (proc.stdout or "").strip(),
    }


@router.get("/lab/download/{filename}")
def download_lab_csv(filename: str) -> FileResponse:
    """Descarga segura de un archivo CSV generado en `results/`."""
    if "/" in filename or "\\" in filename or ".." in filename or not filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Nombre de archivo CSV inválido.")
    target = (RESULTS_DIR / filename).resolve()
    if not target.is_file() or target.parent != RESULTS_DIR.resolve():
        raise HTTPException(status_code=404, detail=f"Archivo no encontrado: {filename}")
    return FileResponse(path=str(target), media_type="text/csv", filename=filename)
