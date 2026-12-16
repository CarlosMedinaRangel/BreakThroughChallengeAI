"""Motor de reglas único y determinista para Breakthrough reducido 5x5.

Todos los jugadores (humanos y agentes IA) consumen exclusivamente estas funciones,
garantizando uniformidad de reglas e independencia de estados entre ramas del árbol.
"""

from __future__ import annotations

from app.core.constants import (
    BOARD_SIZE,
    DEFAULT_MAX_PLIES,
    DIRECTIONS,
    EMPTY,
    GOAL_ROWS,
    PLAYER_O,
    PLAYER_X,
    VALID_CELLS,
    WinReason,
)
from app.core.models import GameState, GameStatus, Move

_STATUS_IN_PROGRESS = GameStatus(False, None, False, WinReason.IN_PROGRESS)
_STATUS_X_GOAL = GameStatus(True, PLAYER_X, False, WinReason.REACHED_GOAL)
_STATUS_O_GOAL = GameStatus(True, PLAYER_O, False, WinReason.REACHED_GOAL)
_STATUS_X_ELIM = GameStatus(True, PLAYER_X, False, WinReason.OPPONENT_ELIMINATED)
_STATUS_O_ELIM = GameStatus(True, PLAYER_O, False, WinReason.OPPONENT_ELIMINATED)
_STATUS_X_BLOCKED = GameStatus(True, PLAYER_O, False, WinReason.OPPONENT_BLOCKED)
_STATUS_O_BLOCKED = GameStatus(True, PLAYER_X, False, WinReason.OPPONENT_BLOCKED)
_STATUS_DRAW_LIMIT = GameStatus(True, None, True, WinReason.DRAW_TURN_LIMIT)


def get_opponent(player: str) -> str:
    """Devuelve el jugador contrario."""
    if player == PLAYER_X:
        return PLAYER_O
    if player == PLAYER_O:
        return PLAYER_X
    raise ValueError(f"Jugador inválido: {player!r}. Debe ser 'X' u 'O'.")


def validate_board_matrix(matrix: list[list[str]]) -> None:
    """Valida que una matriz represente un tablero 5x5 bien formado."""
    if not isinstance(matrix, list) or len(matrix) != BOARD_SIZE:
        raise ValueError(f"El tablero debe tener exactamente {BOARD_SIZE} filas.")
    for r_idx, row in enumerate(matrix):
        if not isinstance(row, list) or len(row) != BOARD_SIZE:
            raise ValueError(f"La fila {r_idx + 1} debe tener exactamente {BOARD_SIZE} columnas.")
        for c_idx, cell in enumerate(row):
            if cell not in VALID_CELLS:
                raise ValueError(
                    f"Símbolo inválido {cell!r} en ({r_idx + 1}, {c_idx + 1}). "
                    f"Permitidos: {sorted(VALID_CELLS)}."
                )


def create_initial_state(max_plies: int | None = DEFAULT_MAX_PLIES) -> GameState:
    """Crea el tablero inicial oficial de Breakthrough 5x5."""
    matrix = [
        [PLAYER_X] * BOARD_SIZE,
        [PLAYER_X] * BOARD_SIZE,
        [EMPTY] * BOARD_SIZE,
        [PLAYER_O] * BOARD_SIZE,
        [PLAYER_O] * BOARD_SIZE,
    ]
    return GameState.from_matrix(matrix=matrix, turn=PLAYER_X, ply_count=0, max_plies=max_plies)


def _has_reached_goal(state: GameState, player: str) -> bool:
    goal_row = GOAL_ROWS[player]
    return player in state.board[goal_row]


def _generate_pseudo_legal_moves(state: GameState, player: str) -> list[Move]:
    """Genera movimientos válidos en orden determinista lexicográfico."""
    board = state.board
    moves: list[Move] = []
    append = moves.append

    if player == PLAYER_X:
        opponent = PLAYER_O
        for r in range(4):
            row = board[r]
            nr = r + 1
            next_row = board[nr]
            for c in range(5):
                if row[c] != PLAYER_X:
                    continue
                if c > 0:
                    target = next_row[c - 1]
                    if target != PLAYER_X:
                        append(Move(r, c, nr, c - 1, target == opponent))
                if next_row[c] == EMPTY:
                    append(Move(r, c, nr, c, False))
                if c < 4:
                    target = next_row[c + 1]
                    if target != PLAYER_X:
                        append(Move(r, c, nr, c + 1, target == opponent))
    else:
        opponent = PLAYER_X
        for r in range(1, 5):
            row = board[r]
            nr = r - 1
            next_row = board[nr]
            for c in range(5):
                if row[c] != PLAYER_O:
                    continue
                if c > 0:
                    target = next_row[c - 1]
                    if target != PLAYER_O:
                        append(Move(r, c, nr, c - 1, target == opponent))
                if next_row[c] == EMPTY:
                    append(Move(r, c, nr, c, False))
                if c < 4:
                    target = next_row[c + 1]
                    if target != PLAYER_O:
                        append(Move(r, c, nr, c + 1, target == opponent))

    return moves


def evaluate_terminal_and_moves(state: GameState) -> tuple[GameStatus, list[Move]]:
    """Evalúa terminalidad y genera movimientos legales en una sola pasada rápida."""
    board = state.board
    if PLAYER_X in board[4]:
        return _STATUS_X_GOAL, []
    if PLAYER_O in board[0]:
        return _STATUS_O_GOAL, []

    has_x = False
    has_o = False
    for r in range(5):
        row = board[r]
        if not has_x and PLAYER_X in row:
            has_x = True
        if not has_o and PLAYER_O in row:
            has_o = True
        if has_x and has_o:
            break

    if not has_o:
        return _STATUS_X_ELIM, []
    if not has_x:
        return _STATUS_O_ELIM, []

    moves = _generate_pseudo_legal_moves(state, state.turn)
    if not moves:
        return (_STATUS_X_BLOCKED if state.turn == PLAYER_X else _STATUS_O_BLOCKED), []

    if state.max_plies is not None and state.ply_count >= state.max_plies:
        return _STATUS_DRAW_LIMIT, []

    return _STATUS_IN_PROGRESS, moves


def evaluate_terminal_fast(state: GameState) -> GameStatus:
    """Versión optimizada de `evaluate_terminal` para hojas de búsqueda."""
    board = state.board
    if PLAYER_X in board[4]:
        return _STATUS_X_GOAL
    if PLAYER_O in board[0]:
        return _STATUS_O_GOAL

    has_x = False
    has_o = False
    for r in range(5):
        row = board[r]
        if not has_x and PLAYER_X in row:
            has_x = True
        if not has_o and PLAYER_O in row:
            has_o = True
        if has_x and has_o:
            break

    if not has_o:
        return _STATUS_X_ELIM
    if not has_x:
        return _STATUS_O_ELIM

    turn = state.turn
    has_move = False
    if turn == PLAYER_X:
        for r in range(4):
            row = board[r]
            next_row = board[r + 1]
            for c in range(5):
                if row[c] == PLAYER_X:
                    if (
                        next_row[c] == EMPTY
                        or (c > 0 and next_row[c - 1] != PLAYER_X)
                        or (c < 4 and next_row[c + 1] != PLAYER_X)
                    ):
                        has_move = True
                        break
            if has_move:
                break
    else:
        for r in range(1, 5):
            row = board[r]
            next_row = board[r - 1]
            for c in range(5):
                if row[c] == PLAYER_O:
                    if (
                        next_row[c] == EMPTY
                        or (c > 0 and next_row[c - 1] != PLAYER_O)
                        or (c < 4 and next_row[c + 1] != PLAYER_O)
                    ):
                        has_move = True
                        break
            if has_move:
                break

    if not has_move:
        return _STATUS_X_BLOCKED if turn == PLAYER_X else _STATUS_O_BLOCKED

    if state.max_plies is not None and state.ply_count >= state.max_plies:
        return _STATUS_DRAW_LIMIT

    return _STATUS_IN_PROGRESS


def evaluate_terminal(state: GameState) -> GameStatus:
    """Evalúa si el estado actual es terminal y determina ganador o empate."""
    board = state.board
    if PLAYER_X in board[4]:
        return _STATUS_X_GOAL

    if PLAYER_O in board[0]:
        return _STATUS_O_GOAL

    has_x = False
    has_o = False
    for row in board:
        if not has_x and PLAYER_X in row:
            has_x = True
        if not has_o and PLAYER_O in row:
            has_o = True
        if has_x and has_o:
            break

    if not has_o:
        return _STATUS_X_ELIM

    if not has_x:
        return _STATUS_O_ELIM

    if not _generate_pseudo_legal_moves(state, state.turn):
        return _STATUS_X_BLOCKED if state.turn == PLAYER_X else _STATUS_O_BLOCKED

    if state.max_plies is not None and state.ply_count >= state.max_plies:
        return _STATUS_DRAW_LIMIT

    return _STATUS_IN_PROGRESS


def get_legal_moves(state: GameState, player: str | None = None) -> list[Move]:
    """Devuelve la lista determinista de movimientos legales desde `state`."""
    if player is None or player == state.turn:
        status, moves = evaluate_terminal_and_moves(state)
        return [] if status.is_terminal else moves

    status = evaluate_terminal(state)
    if status.is_terminal:
        return []
    return _generate_pseudo_legal_moves(state, player)


def is_legal_move(state: GameState, move: Move) -> bool:
    """Comprueba si `move` (por coordenadas origen/destino) es legal en `state`."""
    legal_moves = get_legal_moves(state)
    return any(
        m.from_row == move.from_row
        and m.from_col == move.from_col
        and m.to_row == move.to_row
        and m.to_col == move.to_col
        for m in legal_moves
    )


def apply_move_unchecked(state: GameState, move: Move) -> GameState:
    """Aplica una jugada ya garantizada como legal devolviendo un nuevo `GameState` inmutable."""
    board = state.board
    fr = move.from_row
    fc = move.from_col
    tr = move.to_row
    tc = move.to_col
    turn = state.turn

    from_row_list = list(board[fr])
    from_row_list[fc] = EMPTY
    to_row_list = list(board[tr])
    to_row_list[tc] = turn

    rows = list(board)
    rows[fr] = tuple(from_row_list)
    rows[tr] = tuple(to_row_list)

    return GameState(
        board=tuple(rows),
        turn=PLAYER_O if turn == PLAYER_X else PLAYER_X,
        ply_count=state.ply_count + 1,
        max_plies=state.max_plies,
    )


def apply_move(state: GameState, move: Move) -> GameState:
    """Aplica una acción legal y retorna un NUEVO `GameState` sin mutar `state`."""
    status, legal_moves = evaluate_terminal_and_moves(state)
    if status.is_terminal:
        raise ValueError(f"No se puede mover en un estado terminal ({status.reason.value}).")

    matched = next(
        (
            m
            for m in legal_moves
            if m.from_row == move.from_row
            and m.from_col == move.from_col
            and m.to_row == move.to_row
            and m.to_col == move.to_col
        ),
        None,
    )
    if matched is None:
        raise ValueError(
            f"Movimiento ilegal para {state.turn}: "
            f"({move.from_row + 1},{move.from_col + 1}) -> ({move.to_row + 1},{move.to_col + 1})."
        )

    dist_before = state.distance_to_goal(matched.from_row, state.turn)
    dist_after = state.distance_to_goal(matched.to_row, state.turn)
    if dist_after != dist_before - 1:
        raise ValueError("Invariante violada: el movimiento no reduce la distancia a la meta.")

    return apply_move_unchecked(state, matched)
