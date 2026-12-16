"""Suite experimental reproducible para Breakthrough 5x5

Uso:
    python -m scripts.run_experiments
"""

from __future__ import annotations

import csv
import statistics
import time
from pathlib import Path

from app.agents import agent_registry
from app.agents.classical_search import run_bfs_bounded, run_dfs_dls_bounded
from app.core.constants import PLAYER_O, PLAYER_X
from app.core.models import GameState
from app.core.positions import PRESET_POSITIONS
from app.core.rules import apply_move, create_initial_state, evaluate_terminal

RESULTS_DIR = Path("results")


def _measure_median_decision(agent_id: str, state: GameState, depth: int, runs: int = 3):
    """Ejecuta `runs` veces sin UI ni trazas y devuelve el resultado junto a la mediana en ms."""
    agent = agent_registry.get(agent_id)
    times_ms: list[float] = []
    last_result = None
    for _ in range(runs):
        t0 = time.perf_counter()
        last_result = agent.select_move(state, depth=depth, record_tree=False)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        times_ms.append(elapsed_ms)
    median_ms = round(statistics.median(times_ms), 4)
    return last_result, median_ms


def run_exp1_positions_comparison() -> list[dict]:
    """Compara Minimax y Alfa-Beta en tablero inicial y las 4 posiciones del PDF."""
    cases = [
        ("pos_0_inicial", "0. Tablero Inicial Estándar", create_initial_state(), [2, 3]),
        (
            "pos_1_inicial_intermedia",
            PRESET_POSITIONS["pos_1_inicial_intermedia"].name,
            PRESET_POSITIONS["pos_1_inicial_intermedia"].to_state(),
            [2, 3],
        ),
        (
            "pos_2_tactica",
            PRESET_POSITIONS["pos_2_tactica"].name,
            PRESET_POSITIONS["pos_2_tactica"].to_state(),
            [2, 3],
        ),
        (
            "pos_3_terminal",
            PRESET_POSITIONS["pos_3_terminal"].name,
            PRESET_POSITIONS["pos_3_terminal"].to_state(),
            [2],
        ),
        (
            "pos_4_limite",
            PRESET_POSITIONS["pos_4_limite"].name,
            PRESET_POSITIONS["pos_4_limite"].to_state(),
            [2, 3],
        ),
    ]

    rows: list[dict] = []
    for state_id, state_name, state, depths in cases:
        for depth in depths:
            mm_res, mm_ms = _measure_median_decision("minimax", state, depth)
            ab_res, ab_ms = _measure_median_decision("alphabeta", state, depth)

            n_mm = mm_res.metrics.nodes_visited
            n_ab = ab_res.metrics.nodes_visited
            reduction = round(100.0 * (1.0 - (n_ab / n_mm)), 2) if n_mm > 0 else 0.0

            for agent_id, res, med_ms, red in (
                ("minimax", mm_res, mm_ms, 0.0),
                ("alphabeta", ab_res, ab_ms, reduction),
            ):
                rows.append(
                    {
                        "estado_id": state_id,
                        "estado": state_name,
                        "turno": state.turn,
                        "profundidad": depth,
                        "agente": agent_id,
                        "jugada": res.move.to_notation() if res.move else "TERMINAL",
                        "valor": res.metrics.value if res.metrics.value is not None else "TERMINAL",
                        "nodos": res.metrics.nodes_visited,
                        "podas": res.metrics.prunes,
                        "reduccion_nodos_pct": red,
                        "tiempo_mediana_ms": med_ms,
                        "dist_meta_X": state.min_distance_to_goal(PLAYER_X),
                        "dist_meta_O": state.min_distance_to_goal(PLAYER_O),
                    }
                )
    return rows


def _play_match(
    agent_x_id: str,
    agent_o_id: str,
    depth: int,
    seed: int,
    max_plies: int = 80,
) -> dict:
    """Simula una partida completa entre dos agentes con semilla determinista."""
    state = create_initial_state(max_plies=max_plies)
    agent_x = agent_registry.get(agent_x_id)
    agent_o = agent_registry.get(agent_o_id)

    while True:
        status = evaluate_terminal(state)
        if status.is_terminal:
            return {
                "winner": status.winner,
                "is_draw": status.is_draw,
                "reason": status.reason,
                "plies": state.ply_count,
            }
        active = agent_x if state.turn == PLAYER_X else agent_o
        # Derivamos semilla por ply para reproducibilidad exacta de toda la partida
        step_seed = seed * 1000 + state.ply_count
        decision = active.select_move(state, depth=depth, seed=step_seed, record_tree=False)
        if decision.move is None:
            status = evaluate_terminal(state)
            return {
                "winner": status.winner,
                "is_draw": status.is_draw,
                "reason": status.reason,
                "plies": state.ply_count,
            }
        state = apply_move(state, decision.move)


def run_exp2_matches_vs_random(depth: int = 2) -> tuple[list[dict], list[dict]]:
    """Ejecuta 10 partidas por buscador contra Random (5 con X y 5 con O)."""
    seeds_x = [101, 202, 303, 404, 505]
    seeds_o = [606, 707, 808, 909, 1010]

    match_rows: list[dict] = []
    summary_rows: list[dict] = []

    for searcher in ("minimax", "alphabeta"):
        wins = draws = losses = 0
        for side, seeds in ((PLAYER_X, seeds_x), (PLAYER_O, seeds_o)):
            for seed in seeds:
                ax = searcher if side == PLAYER_X else "random"
                ao = "random" if side == PLAYER_X else searcher
                outcome = _play_match(ax, ao, depth=depth, seed=seed)

                if outcome["is_draw"]:
                    res_label = "EMPATE"
                    draws += 1
                elif outcome["winner"] == side:
                    res_label = "VICTORIA"
                    wins += 1
                else:
                    res_label = "DERROTA"
                    losses += 1

                match_rows.append(
                    {
                        "agente": searcher,
                        "profundidad": depth,
                        "lado": side,
                        "semilla": seed,
                        "resultado": res_label,
                        "ganador": outcome["winner"] or "NINGUNO",
                        "motivo": outcome["reason"].value if hasattr(outcome["reason"], "value") else outcome["reason"],
                        "plies": outcome["plies"],
                    }
                )

        summary_rows.append(
            {
                "agente": searcher,
                "total_partidas": 10,
                "victorias": wins,
                "empates": draws,
                "derrotas": losses,
                "pct_victorias": round(wins * 10.0, 1),
                "pct_empates": round(draws * 10.0, 1),
                "pct_derrotas": round(losses * 10.0, 1),
            }
        )
    return match_rows, summary_rows


def run_exp3_particular_metric() -> list[dict]:
    """Evalúa llegada inmediata vs. captura y carrera de peones entre profundidad 2 y 3."""
    tactical = PRESET_POSITIONS["pos_2_tactica"].to_state()
    # Carrera entre peones: X en C3 (dist=2) y O en D3 (dist=2), turno X
    pawn_race = GameState.from_matrix(
        [
            [".", ".", ".", ".", "."],
            [".", ".", ".", ".", "."],
            [".", ".", "X", "O", "."],
            [".", ".", ".", ".", "."],
            [".", ".", ".", ".", "."],
        ],
        turn=PLAYER_X,
    )

    rows: list[dict] = []
    for scenario_id, scenario_name, state in (
        ("llegada_vs_captura", "Prioridad llegada inmediata vs captura", tactical),
        ("carrera_peones", "Carrera entre peones (dist X=2 vs dist O=2)", pawn_race),
    ):
        for depth in (2, 3):
            for agent_id in ("minimax", "alphabeta"):
                res, med_ms = _measure_median_decision(agent_id, state, depth)
                next_state = apply_move(state, res.move)
                rows.append(
                    {
                        "escenario_id": scenario_id,
                        "escenario": scenario_name,
                        "profundidad": depth,
                        "agente": agent_id,
                        "jugada": res.move.to_notation(),
                        "es_captura": res.move.is_capture,
                        "es_llegada": res.move.to_row == 4,
                        "valor": res.metrics.value,
                        "nodos": res.metrics.nodes_visited,
                        "podas": res.metrics.prunes,
                        "tiempo_mediana_ms": med_ms,
                        "dist_X_antes": state.min_distance_to_goal(PLAYER_X),
                        "dist_O_antes": state.min_distance_to_goal(PLAYER_O),
                        "dist_X_despues": next_state.min_distance_to_goal(PLAYER_X),
                        "dist_O_despues": next_state.min_distance_to_goal(PLAYER_O),
                    }
                )
    return rows


def run_exp4_classical_vs_minimax() -> list[dict]:
    """Compara BFS y DLS/DFS frente a Minimax hasta profundidad 2 y 3 en la posición inicial."""
    initial = create_initial_state()
    rows: list[dict] = []
    for depth in (2, 3):
        bfs = run_bfs_bounded(initial, max_depth=depth)
        dls = run_dfs_dls_bounded(initial, max_depth=depth, label="DLS/DFS")
        mm = agent_registry.get("minimax").select_move(initial, depth=depth)

        for summary in (bfs, dls):
            rows.append(
                {
                    "algoritmo": summary.algorithm,
                    "profundidad_max": summary.max_depth,
                    "nodos_nivel_0": summary.nodes_by_level.get(0, 0),
                    "nodos_nivel_1": summary.nodes_by_level.get(1, 0),
                    "nodos_nivel_2": summary.nodes_by_level.get(2, 0),
                    "nodos_nivel_3": summary.nodes_by_level.get(3, 0),
                    "total_nodos_visitados": summary.total_nodes,
                }
            )
        rows.append(
            {
                "algoritmo": "Minimax (llamadas recursivas)",
                "profundidad_max": depth,
                "nodos_nivel_0": 1,
                "nodos_nivel_1": "-",
                "nodos_nivel_2": "-",
                "nodos_nivel_3": "-",
                "total_nodos_visitados": mm.metrics.nodes_visited,
            }
        )
    return rows


def _write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    exp1 = run_exp1_positions_comparison()
    exp2_matches, exp2_summary = run_exp2_matches_vs_random(depth=2)
    exp3 = run_exp3_particular_metric()
    exp4 = run_exp4_classical_vs_minimax()

    _write_csv(RESULTS_DIR / "exp1_minimax_vs_alphabeta.csv", exp1)
    _write_csv(RESULTS_DIR / "exp2_partidas_vs_random.csv", exp2_matches)
    _write_csv(RESULTS_DIR / "exp2_resumen_vs_random.csv", exp2_summary)
    _write_csv(RESULTS_DIR / "exp3_metrica_particular.csv", exp3)
    _write_csv(RESULTS_DIR / "exp4_busqueda_clasica_vs_minimax.csv", exp4)

    print("Experimentos completados. Archivos generados en:", RESULTS_DIR.resolve())
    for row in exp2_summary:
        print("Resumen vs Random:", row)


if __name__ == "__main__":
    main()