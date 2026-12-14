"""Pruebas unitarias alineadas estrictamente a la Sección 7 del PDF.

Casos específicos verificados:
1. Captura diagonal
2. Movimiento diagonal a vacío
3. Prohibición de captura recta y retroceso (y salto)
4. Victoria por llegada (y por eliminación)
5. Bloqueo sin acciones
Además de las 4 posiciones predefinidas del PDF, inmutabilidad entre ramas hermanas
y contratos base de agentes.
"""

from __future__ import annotations

import unittest
from unittest.mock import patch

from app.agents import AgentNotImplementedError, agent_registry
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
        """Caso específico PDF: Prohibición de captura recta y retroceso (y salto)."""
        board = [
            [".", ".", ".", ".", "."],
            ["X", ".", ".", ".", "."],
            ["O", ".", ".", ".", "."],
            [".", ".", ".", ".", "."],
            [".", ".", ".", ".", "O"],
        ]
        state = GameState.from_matrix(board, turn=PLAYER_X)
        # Prohibición de captura recta A2 -> A3
        self.assertFalse(is_legal_move(state, Move(1, 0, 2, 0)))
        # Prohibición de retroceso A2 -> A1
        self.assertFalse(is_legal_move(state, Move(1, 0, 0, 0)))
        # Prohibición de salto A2 -> A4
        self.assertFalse(is_legal_move(state, Move(1, 0, 3, 0)))
        # Única jugada válida: diagonal a vacío A2 -> B3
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

    def test_case_blocked_no_actions(self) -> None:
        """Caso específico PDF: Bloqueo sin acciones legales."""
        board = [
            [".", ".", ".", ".", "."],
            ["X", ".", ".", ".", "."],
            ["O", ".", ".", ".", "."],
            [".", ".", ".", ".", "."],
            [".", ".", ".", ".", "O"],
        ]
        state = GameState.from_matrix(board, turn=PLAYER_X)
        with patch("app.core.rules._generate_pseudo_legal_moves", return_value=[]):
            status = evaluate_terminal(state)
            self.assertTrue(status.is_terminal)
            self.assertEqual(status.winner, PLAYER_O)
            self.assertEqual(status.reason, WinReason.OPPONENT_BLOCKED)
            self.assertEqual(get_legal_moves(state), [])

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

    def test_agent_registry_and_stubs_ready_for_phase2(self) -> None:
        for agent_id in ("random", "minimax", "alphabeta"):
            self.assertTrue(agent_registry.has(agent_id))
            agent = agent_registry.get(agent_id)
            self.assertFalse(agent.is_implemented)
            with self.assertRaises(AgentNotImplementedError):
                agent.select_move(create_initial_state(), depth=2)

    def test_game_manager_human_session_flow(self) -> None:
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


if __name__ == "__main__":
    unittest.main()
