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
    """Crea el tablero inicial oficial de Breakthrough 5x5.

    - Filas 1 y 2 (índices 0 y 1): ocupadas por X (avanza hacia fila 5).
    - Fila 3 (índice 2): vacía.
    - Filas 4 y 5 (índices 3 y 4): ocupadas por O (avanza hacia fila 1).
    - X inicia la partida.
    """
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
    return any(cell == player for cell in state.board[goal_row])


def _generate_pseudo_legal_moves(state: GameState, player: str) -> list[Move]:
    """Genera movimientos válidos para `player` según geometría y reglas de captura.

    Reglas aplicadas:
    - Paso recto hacia adelante: permitido SOLO si la casilla destino está vacía.
    - Paso diagonal hacia adelante (izquierda/derecha): permitido si la casilla destino
      está vacía o contiene una pieza del oponente (captura).
    - Prohibido capturar recto, retroceder o saltar.
    - Orden determinista: recorre filas 0..4, columnas 0..4 y columnas destino -1, 0, +1.
    """
    dr = DIRECTIONS[player]
    opponent = get_opponent(player)
    moves: list[Move] = []

    for r in range(BOARD_SIZE):
        nr = r + dr
        if not (0 <= nr < BOARD_SIZE):
            continue
        for c in range(BOARD_SIZE):
            if state.board[r][c] != player:
                continue

            # 1) Diagonal izquierda (dc = -1): vacío o captura rival
            if c - 1 >= 0:
                target = state.board[nr][c - 1]
                if target == EMPTY or target == opponent:
                    moves.append(Move(r, c, nr, c - 1, is_capture=(target == opponent)))

            # 2) Recto adelante (dc = 0): SOLO a casilla vacía (prohibida captura recta)
            if state.board[nr][c] == EMPTY:
                moves.append(Move(r, c, nr, c, is_capture=False))

            # 3) Diagonal derecha (dc = +1): vacío o captura rival
            if c + 1 < BOARD_SIZE:
                target = state.board[nr][c + 1]
                if target == EMPTY or target == opponent:
                    moves.append(Move(r, c, nr, c + 1, is_capture=(target == opponent)))

    return moves


def evaluate_terminal(state: GameState) -> GameStatus:
    """Evalúa si el estado actual es terminal y determina ganador o empate.

    Orden de verificación:
    1. Llegada de X a fila 5 (índice 4).
    2. Llegada de O a fila 1 (índice 0).
    3. Eliminación total de piezas rivales.
    4. Falta de acciones legales para el jugador con el turno actual (bloqueo).
    5. Límite opcional de plies (empate por límite de reglas).
    """
    if _has_reached_goal(state, PLAYER_X):
        return GameStatus(True, PLAYER_X, False, WinReason.REACHED_GOAL)

    if _has_reached_goal(state, PLAYER_O):
        return GameStatus(True, PLAYER_O, False, WinReason.REACHED_GOAL)

    if state.piece_count(PLAYER_O) == 0:
        return GameStatus(True, PLAYER_X, False, WinReason.OPPONENT_ELIMINATED)

    if state.piece_count(PLAYER_X) == 0:
        return GameStatus(True, PLAYER_O, False, WinReason.OPPONENT_ELIMINATED)

    # Si el jugador en turno no tiene movimientos legales, gana su oponente por bloqueo
    if not _generate_pseudo_legal_moves(state, state.turn):
        return GameStatus(True, get_opponent(state.turn), False, WinReason.OPPONENT_BLOCKED)

    if state.max_plies is not None and state.ply_count >= state.max_plies:
        return GameStatus(True, None, True, WinReason.DRAW_TURN_LIMIT)

    return GameStatus(False, None, False, WinReason.IN_PROGRESS)


def get_legal_moves(state: GameState, player: str | None = None) -> list[Move]:
    """Devuelve la lista determinista de movimientos legales desde `state`.

    Si el estado es terminal, devuelve una lista vacía.
    """
    status = evaluate_terminal(state)
    if status.is_terminal:
        return []
    active_player = player if player is not None else state.turn
    return _generate_pseudo_legal_moves(state, active_player)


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


def apply_move(state: GameState, move: Move) -> GameState:
    """Aplica una acción legal y retorna un NUEVO `GameState` sin mutar `state`.

    También verifica la invariante del problema: todo avance reduce estrictamente
    en 1 la distancia de la pieza movida hacia su fila meta.
    """
    status = evaluate_terminal(state)
    if status.is_terminal:
        raise ValueError(f"No se puede mover en un estado terminal ({status.reason.value}).")

    legal_moves = _generate_pseudo_legal_moves(state, state.turn)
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

    # Verificar invariante de avance hacia la meta
    dist_before = state.distance_to_goal(matched.from_row, state.turn)
    dist_after = state.distance_to_goal(matched.to_row, state.turn)
    if dist_after != dist_before - 1:
        raise ValueError("Invariante violada: el movimiento no reduce la distancia a la meta.")

    # Copia limpia del tablero (inmutable, no altera estados hermanos)
    new_matrix = state.to_matrix()
    new_matrix[matched.from_row][matched.from_col] = EMPTY
    new_matrix[matched.to_row][matched.to_col] = state.turn

    return GameState.from_matrix(
        matrix=new_matrix,
        turn=get_opponent(state.turn),
        ply_count=state.ply_count + 1,
        max_plies=state.max_plies,
    )
