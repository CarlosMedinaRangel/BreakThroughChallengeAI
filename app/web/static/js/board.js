/**
 * Renderizado interactivo del tablero 5x5, resaltado de jugadas legales,
 * efectos visuales de victoria y overlay dividido en 2 (ganador/perdedor) o empate central.
 */

import { renderPieceSvg } from "./pieces.js";

const WIN_REASON_LABELS = {
  reached_goal: "Llegada a la fila opuesta",
  opponent_eliminated: "Eliminación total de piezas rivales",
  opponent_blocked: "Bloqueo sin movimientos legales",
  draw_turn_limit: "Límite máximo de turnos alcanzado",
};

export class BoardRenderer {
  constructor({ gridEl, overlayEl, confettiEl, onMoveSelected }) {
    this.gridEl = gridEl;
    this.overlayEl = overlayEl;
    this.confettiEl = confettiEl;
    this.onMoveSelected = onMoveSelected;

    this.selectedCell = null; // { row, col }
    this.lastMove = null;
    this.snapshot = null;
    this.visualConfig = null;
  }

  clearSelection() {
    this.selectedCell = null;
  }

  hideOverlay() {
    this.overlayEl.classList.add("hidden");
  }

  render(snapshot, visualConfig, animateLastMove = false) {
    this.snapshot = snapshot;
    this.visualConfig = visualConfig;

    const board = snapshot.state.board;
    const turn = snapshot.state.turn;
    const status = snapshot.status;
    const legalMoves = snapshot.legal_moves || [];
    const activeSlot = snapshot.players[turn];
    const canHumanInteract = !status.is_terminal && !activeSlot.is_ai;

    this.lastMove =
      snapshot.history && snapshot.history.length > 0
        ? snapshot.history[snapshot.history.length - 1].move
        : null;

    // Movimientos legales desde la pieza seleccionada
    const targetsMap = new Map();
    if (this.selectedCell && canHumanInteract) {
      for (const mv of legalMoves) {
        if (mv.from_row === this.selectedCell.row && mv.from_col === this.selectedCell.col) {
          targetsMap.set(`${mv.to_row},${mv.to_col}`, mv);
        }
      }
    }

    const movableOrigins = new Set(
      canHumanInteract ? legalMoves.map((m) => `${m.from_row},${m.from_col}`) : []
    );

    this.gridEl.innerHTML = "";

    for (let r = 0; r < 5; r++) {
      for (let c = 0; c < 5; c++) {
        const cellVal = board[r][c];
        const cellEl = document.createElement("div");
        const isLight = (r + c) % 2 === 0;
        cellEl.className = `cell ${isLight ? "light" : "dark"}`;
        cellEl.dataset.row = String(r);
        cellEl.dataset.col = String(c);

        if (r === 0) cellEl.classList.add("goal-for-o");
        if (r === 4) cellEl.classList.add("goal-for-x");

        if (this.lastMove) {
          if (this.lastMove.from_row === r && this.lastMove.from_col === c) {
            cellEl.classList.add("last-move-from");
          }
          if (this.lastMove.to_row === r && this.lastMove.to_col === c) {
            cellEl.classList.add("last-move-to");
          }
        }

        const key = `${r},${c}`;
        const isSelected =
          this.selectedCell && this.selectedCell.row === r && this.selectedCell.col === c;
        if (isSelected) {
          cellEl.classList.add("selected");
        }

        if (movableOrigins.has(key)) {
          cellEl.classList.add("selectable");
        }

        const targetMove = targetsMap.get(key);
        if (targetMove) {
          cellEl.classList.add(targetMove.is_capture ? "capture-target" : "legal-target");
        }

        if (cellVal === "X" || cellVal === "O") {
          const colorObj = visualConfig.colors[cellVal];
          cellEl.innerHTML = renderPieceSvg(cellVal, visualConfig.pieceStyle, colorObj);
          if (
            animateLastMove &&
            this.lastMove &&
            this.lastMove.to_row === r &&
            this.lastMove.to_col === c
          ) {
            const svg = cellEl.querySelector("svg");
            if (svg) svg.classList.add("piece-enter");
          }
        }

        cellEl.addEventListener("click", () => this.handleCellClick(r, c, canHumanInteract, targetsMap, movableOrigins));
        this.gridEl.appendChild(cellEl);
      }
    }
  }

  handleCellClick(row, col, canHumanInteract, targetsMap, movableOrigins) {
    if (!canHumanInteract) return;

    const key = `${row},${col}`;
    const targetMove = targetsMap.get(key);

    if (targetMove) {
      this.selectedCell = null;
      this.onMoveSelected(targetMove);
      return;
    }

    if (this.selectedCell && this.selectedCell.row === row && this.selectedCell.col === col) {
      this.selectedCell = null;
      this.render(this.snapshot, this.visualConfig, false);
      return;
    }

    if (movableOrigins.has(key)) {
      this.selectedCell = { row, col };
      this.render(this.snapshot, this.visualConfig, false);
    } else if (this.selectedCell) {
      this.selectedCell = null;
      this.render(this.snapshot, this.visualConfig, false);
    }
  }

  showEndResult(snapshot) {
    const { status, players } = snapshot;
    if (!status.is_terminal) {
      this.hideOverlay();
      return;
    }

    const splitContainer = document.getElementById("splitResultContainer");
    const drawContainer = document.getElementById("drawResultContainer");
    const reasonText = WIN_REASON_LABELS[status.reason] || status.reason;

    this.overlayEl.classList.remove("hidden");

    if (status.is_draw) {
      splitContainer.classList.add("hidden");
      drawContainer.classList.remove("hidden");
      document.getElementById("drawReasonText").textContent = reasonText;
      return;
    }

    drawContainer.classList.add("hidden");
    splitContainer.classList.remove("hidden");

    const halfX = document.getElementById("splitHalfX");
    const halfO = document.getElementById("splitHalfO");
    const xWon = status.winner === "X";

    halfX.className = `split-half split-x ${xWon ? "is-winner" : "is-loser"}`;
    halfO.className = `split-half split-o ${!xWon ? "is-winner" : "is-loser"}`;

    document.getElementById("splitBadgeX").textContent = xWon ? "🏆 ¡VICTORIA!" : "DERROTA";
    document.getElementById("splitNameX").textContent = players.X.name;
    document.getElementById("splitSubX").textContent = xWon
      ? `Bando X · ${reasonText}`
      : "Bando X · Mejor suerte la próxima";

    document.getElementById("splitBadgeO").textContent = !xWon ? "🏆 ¡VICTORIA!" : "DERROTA";
    document.getElementById("splitNameO").textContent = players.O.name;
    document.getElementById("splitSubO").textContent = !xWon
      ? `Bando O · ${reasonText}`
      : "Bando O · Mejor suerte la próxima";

    this.triggerConfetti();
  }

  triggerConfetti() {
    this.confettiEl.innerHTML = "";
    const palette = ["#3b82f6", "#10b981", "#f59e0b", "#f43f5e", "#a855f7", "#38bdf8"];
    for (let i = 0; i < 34; i++) {
      const piece = document.createElement("span");
      piece.className = "confetti-piece";
      piece.style.left = `${Math.random() * 100}%`;
      piece.style.background = palette[i % palette.length];
      piece.style.animationDelay = `${Math.random() * 0.45}s`;
      piece.style.transform = `rotate(${Math.random() * 360}deg)`;
      this.confettiEl.appendChild(piece);
    }
    setTimeout(() => {
      this.confettiEl.innerHTML = "";
    }, 2800);
  }
}
