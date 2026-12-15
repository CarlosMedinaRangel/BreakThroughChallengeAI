"""Pruebas unitarias y de integración alineadas a la Sección 7 del PDF.

Cubre:
1. Reglas obligatorias (captura diagonal, diagonal a vacío, prohibición de captura recta,
   retroceso y salto, victoria por llegada, eliminación, bloqueo y límite de plies).
2. Las 4 posiciones predefinidas del PDF y carga JSON.
3. Inmutabilidad estructural entre ramas hermanas y durante búsquedas profundas.
4. Equivalencia determinista entre Minimax y Alfa-Beta en múltiples posiciones y profundidades,
   conteo de podas, trazas de árbol, reproducibilidad de RandomAgent y flujo de API.
"""

from __future__ import annotations

import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.agents import agent_registry
from app.agents.classical_search import run_bfs_bounded, run_dfs_dls_bounded
from app.agents.stubs import build_structural_tree_preview
from app.core.constants import PLAYER_O, PLAYER_X, WinReason
from app.core.game_manager import GameManager, PlayerSlotConfig
from app.core.models import GameState, Move
from app.core.positions import PRESET_POSITIONS, load_position_from_payload
from app.core.rules import (
    apply_move,
    create_initial_state,
    evaluate_terminal,
    get_legal_moves,
    is_legal_move,
)
from app.main import app


class TestBreakthroughRules(unittest.TestCase):
    def test_initial_board_setup(self) -> None:
        state = create_initial_state()
        self.assertEqual(state.turn, PLAYER_X)
        self.assertEqual(state.piece_count(PLAYER_X), 10)
        self.assertEqual(state.piece_count(PLAYER_O), 10)
        self.assertEqual(state.min_distance_to_goal(PLAYER_X), 3)
        self.assertEqual(state.min_distance_to_goal(PLAYER_O), 3)
        self.assertEqual(len(get_legal_moves(state)), 13)

    def test_case_diagonal_capture(self) -> None:
        """Caso específico PDF: Captura diagonal."""
        board = [
            [".", ".", ".", ".", "."],
            [".", ".", "X", ".", "."],
            [".", "O", ".", ".", "."],
            [".", ".", ".", ".", "."],
            [".", ".", ".", ".", "O"],
        ]
        state = GameState.from_matrix(board, turn=PLAYER_X)
        capture_move = Move(1, 2, 2, 1, is_capture=True)
        self.assertTrue(is_legal_move(state, capture_move))

        next_state = apply_move(state, capture_move)
        self.assertEqual(next_state.board[2][1], PLAYER_X)
        self.assertEqual(next_state.board[1][2], ".")
        self.assertEqual(next_state.piece_count(PLAYER_O), 1)
        self.assertEqual(next_state.turn, PLAYER_O)

    def test_case_diagonal_to_empty(self) -> None:
        """Caso específico PDF: Movimiento diagonal a vacío."""
        board = [
            [".", ".", ".", ".", "."],
            [".", ".", "X", ".", "."],
            [".", ".", "O", ".", "."],
            [".", ".", ".", ".", "."],
            [".", ".", ".", ".", "O"],
        ]
        state = GameState.from_matrix(board, turn=PLAYER_X)
        diag_left = Move(1, 2, 2, 1, is_capture=False)
        diag_right = Move(1, 2, 2, 3, is_capture=False)
        self.assertTrue(is_legal_move(state, diag_left))
        self.assertTrue(is_legal_move(state, diag_right))

        next_state = apply_move(state, diag_right)
        self.assertEqual(next_state.board[2][3], PLAYER_X)
        self.assertEqual(next_state.piece_count(PLAYER_O), 2)

    def test_case_forbid_straight_capture_and_backward(self) -> None:
        """Caso específico PDF: Prohibición de captura recta, retroceso y salto."""
        board = [
            [".", ".", ".", ".", "."],
            ["X", ".", ".", ".", "."],
            ["O", ".", ".", ".", "."],
            [".", ".", ".", ".", "."],
            [".", ".", ".", ".", "O"],
        ]
        state = GameState.from_matrix(board, turn=PLAYER_X)
        self.assertFalse(is_legal_move(state, Move(1, 0, 2, 0)))
        self.assertFalse(is_legal_move(state, Move(1, 0, 0, 0)))
        self.assertFalse(is_legal_move(state, Move(1, 0, 3, 0)))
        self.assertEqual(len(get_legal_moves(state)), 1)
        self.assertTrue(is_legal_move(state, Move(1, 0, 2, 1)))

    def test_case_victory_by_arrival(self) -> None:
        """Caso específico PDF: Victoria por llegada a fila opuesta."""
        board = [
            [".", ".", ".", ".", "."],
            [".", ".", ".", ".", "."],
            [".", ".", ".", ".", "."],
            [".", "X", ".", ".", "."],
            [".", ".", ".", ".", "O"],
        ]
        state = GameState.from_matrix(board, turn=PLAYER_X)
        next_state = apply_move(state, Move(3, 1, 4, 1))
        status = evaluate_terminal(next_state)
        self.assertTrue(status.is_terminal)
        self.assertEqual(status.winner, PLAYER_X)
        self.assertEqual(status.reason, WinReason.REACHED_GOAL)
        self.assertEqual(get_legal_moves(next_state), [])

    def test_case_blocked_no_actions_rule(self) -> None:
        """Caso específico PDF: Bloqueo sin acciones legales y límite de plies.

        En una posición no terminal, una pieza propia más avanzada no tiene piezas
        aliadas en su siguiente fila. Al menos una diagonal dentro del tablero queda
        vacía o captura rival, por lo que el bloqueo no se espera en una partida normal.
        Se simula el generador vacío para cubrir `OPPONENT_BLOCKED` y también se prueba
        la terminación por `DRAW_TURN_LIMIT`.
        """
        board = [
            [".", ".", ".", ".", "."],
            ["X", ".", ".", ".", "."],
            ["O", "X", ".", ".", "."],
            [".", ".", ".", ".", "."],
            [".", ".", ".", ".", "O"],
        ]
        state = GameState.from_matrix(board, turn=PLAYER_X)
        with patch("app.core.rules._generate_pseudo_legal_moves", return_value=[]):
            status = evaluate_terminal(state)
            self.assertTrue(status.is_terminal)
            self.assertEqual(status.winner, PLAYER_O)
            self.assertEqual(status.reason, WinReason.OPPONENT_BLOCKED)

        draw_state = GameState.from_matrix(board, turn=PLAYER_X, ply_count=40, max_plies=40)
        draw_status = evaluate_terminal(draw_state)
        self.assertTrue(draw_status.is_terminal)
        self.assertTrue(draw_status.is_draw)
        self.assertIsNone(draw_status.winner)
        self.assertEqual(draw_status.reason, WinReason.DRAW_TURN_LIMIT)

    def test_victory_by_elimination(self) -> None:
        board = [
            [".", ".", ".", ".", "."],
            [".", "X", ".", ".", "."],
            [".", ".", "O", ".", "."],
            [".", ".", ".", ".", "."],
            [".", ".", ".", ".", "."],
        ]
        state = GameState.from_matrix(board, turn=PLAYER_X)
        next_state = apply_move(state, Move(1, 1, 2, 2))
        status = evaluate_terminal(next_state)
        self.assertTrue(status.is_terminal)
        self.assertEqual(status.winner, PLAYER_X)
        self.assertEqual(status.reason, WinReason.OPPONENT_ELIMINATED)

    def test_four_pdf_preset_positions(self) -> None:
        """Verifica que el catálogo contiene exactamente las 4 posiciones requeridas por el PDF."""
        self.assertEqual(len(PRESET_POSITIONS), 4)
        categories = {pos.category for pos in PRESET_POSITIONS.values()}
        self.assertEqual(categories, {"inicial_intermedia", "tactica", "terminal", "limite"})

        terminal_state = PRESET_POSITIONS["pos_3_terminal"].to_state()
        self.assertTrue(evaluate_terminal(terminal_state).is_terminal)

        edge_state = PRESET_POSITIONS["pos_4_limite"].to_state()
        self.assertEqual(len(get_legal_moves(edge_state)), 1)

    def test_sibling_branch_immutability(self) -> None:
        root = create_initial_state()
        moves = get_legal_moves(root)
        branch_a = apply_move(root, moves[0])
        branch_b = apply_move(root, moves[1])

        self.assertEqual(root.turn, PLAYER_X)
        self.assertEqual(root.ply_count, 0)
        self.assertNotEqual(branch_a.board, branch_b.board)
        self.assertEqual(branch_a.ply_count, 1)
        self.assertEqual(branch_b.ply_count, 1)

    def test_load_position_json_and_preview_tree(self) -> None:
        payload = {
            "name": "Caso Unitario JSON",
            "turn": "O",
            "board": [
                ["X", ".", ".", ".", "."],
                [".", "X", ".", ".", "."],
                [".", ".", ".", ".", "."],
                [".", ".", "O", ".", "."],
                [".", ".", ".", "O", "."],
            ],
        }
        state, meta = load_position_from_payload(payload)
        self.assertEqual(meta["name"], "Caso Unitario JSON")
        self.assertEqual(state.turn, PLAYER_O)

        tree, visited = build_structural_tree_preview(state, max_depth=2, branch_limit=3)
        self.assertEqual(tree.node_type, "ROOT")
        self.assertGreater(visited, 1)


class TestBreakthroughAgents(unittest.TestCase):
    def test_classical_search_node_counts_by_level(self) -> None:
        state = create_initial_state()
        bfs = run_bfs_bounded(state, max_depth=2)
        dls = run_dfs_dls_bounded(state, max_depth=2)

        self.assertEqual(bfs.nodes_by_level, {0: 1, 1: 13, 2: 156})
        self.assertEqual(dls.nodes_by_level, bfs.nodes_by_level)
        self.assertEqual(bfs.total_nodes, 170)
        self.assertEqual(dls.total_nodes, 170)
        self.assertEqual(bfs.max_depth, 2)

    def test_classical_search_rejects_negative_depth(self) -> None:
        state = create_initial_state()
        for search in (run_bfs_bounded, run_dfs_dls_bounded):
            with self.subTest(search=search.__name__):
                with self.assertRaisesRegex(ValueError, "entero no negativo"):
                    search(state, max_depth=-1)

    def test_agent_registry_agents_implemented(self) -> None:
        """Los tres agentes están registrados, implementados y devuelven jugadas legales."""
        state = create_initial_state()
        for agent_id in ("random", "minimax", "alphabeta"):
            self.assertTrue(agent_registry.has(agent_id))
            agent = agent_registry.get(agent_id)
            self.assertTrue(agent.is_implemented)
            result = agent.select_move(state, depth=2, seed=42)
            self.assertIsNotNone(result.move)
            self.assertIn(result.move, get_legal_moves(state))
            self.assertEqual(result.agent_id, agent_id)

    def test_minimax_and_alphabeta_exact_equivalence_across_positions_and_depths(self) -> None:
        """Minimax y Alfa-Beta coinciden en jugada y valor en todas las posiciones no terminales."""
        minimax = agent_registry.get("minimax")
        alphabeta = agent_registry.get("alphabeta")

        cases = [
            ("inicial", create_initial_state(), (1, 2, 3)),
            ("pos_1", PRESET_POSITIONS["pos_1_inicial_intermedia"].to_state(), (2, 3)),
            ("pos_2", PRESET_POSITIONS["pos_2_tactica"].to_state(), (2, 3)),
            ("pos_4", PRESET_POSITIONS["pos_4_limite"].to_state(), (2, 3)),
        ]

        for label, state, depths in cases:
            original_board = state.board
            for depth in depths:
                with self.subTest(case=label, depth=depth):
                    mm = minimax.select_move(state, depth=depth, record_tree=True)
                    ab = alphabeta.select_move(state, depth=depth, record_tree=True)

                    self.assertEqual(state.board, original_board)
                    self.assertEqual(mm.move.to_notation(), ab.move.to_notation())
                    self.assertAlmostEqual(mm.metrics.value, ab.metrics.value, places=6)
                    self.assertGreaterEqual(mm.metrics.nodes_visited, ab.metrics.nodes_visited)
                    self.assertEqual(mm.metrics.prunes, 0)
                    self.assertIsNotNone(mm.tree)
                    self.assertIsNotNone(ab.tree)

    def test_tactical_position_prioritizes_immediate_win_over_capture(self) -> None:
        """Métrica particular: ambos buscadores priorizan coronar en fila 5 frente a capturar."""
        tactical_state = PRESET_POSITIONS["pos_2_tactica"].to_state()
        for agent_id in ("minimax", "alphabeta"):
            res = agent_registry.get(agent_id).select_move(tactical_state, depth=2)
            self.assertEqual(res.move.to_row, 4)
            self.assertEqual(res.metrics.value, 1_000_000.0)

    def test_agents_on_terminal_state_return_none_move(self) -> None:
        """En estado terminal ningún agente intenta mover y se mantiene el estado intacto."""
        terminal_state = PRESET_POSITIONS["pos_3_terminal"].to_state()
        for agent_id in ("random", "minimax", "alphabeta"):
            res = agent_registry.get(agent_id).select_move(terminal_state, depth=2, seed=7)
            self.assertIsNone(res.move)
            self.assertEqual(res.metrics.nodes_visited, 0)

    def test_random_agent_reproducible_with_seed(self) -> None:
        """Misma semilla y mismo estado producen exactamente la misma secuencia de jugadas."""
        state = create_initial_state()
        agent = agent_registry.get("random")
        r1 = agent.select_move(state, seed=42)
        r2 = agent.select_move(state, seed=42)
        self.assertEqual(r1.move.to_notation(), r2.move.to_notation())

    def test_game_manager_and_api_endpoints(self) -> None:
        """Valida sesiones de GameManager y rutas REST principales mediante TestClient."""
        manager = GameManager()
        session = manager.create_session(
            mode="hvh",
            player_x=PlayerSlotConfig(controller="human", name="Ana"),
            player_o=PlayerSlotConfig(controller="human", name="Luis"),
        )
        snap = session.to_snapshot()
        self.assertEqual(snap["state"]["turn"], PLAYER_X)
        first_move = snap["legal_moves"][0]
        session = manager.apply_human_move(
            session.session_id,
            first_move["from_row"],
            first_move["from_col"],
            first_move["to_row"],
            first_move["to_col"],
        )
        self.assertEqual(session.current_state.turn, PLAYER_O)
        self.assertEqual(len(session.history), 1)
        session = manager.reset_session(session.session_id)
        self.assertEqual(session.current_state.ply_count, 0)
        self.assertEqual(len(session.history), 0)

        client = TestClient(app)
        meta_resp = client.get("/api/meta")
        self.assertEqual(meta_resp.status_code, 200)

        create_resp = client.post(
            "/api/game/new",
            json={
                "mode": "hvai",
                "player_x": {"controller": "human", "name": "Tester", "depth": 2},
                "player_o": {"controller": "alphabeta", "name": "AB", "depth": 2},
            },
        )
        self.assertEqual(create_resp.status_code, 200)
        sid = create_resp.json()["session_id"]

        cmp_resp = client.post(
            f"/api/game/{sid}/compare",
            json={"agent_ids": ["minimax", "alphabeta"], "depth": 2, "record_tree": False},
        )
        self.assertEqual(cmp_resp.status_code, 200)
        results = cmp_resp.json()["results"]
        self.assertEqual(len(results), 2)
        self.assertEqual(results[0]["move"]["notation"], results[1]["move"]["notation"])


if __name__ == "__main__":
    unittest.main()