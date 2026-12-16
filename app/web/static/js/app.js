/**
 * Coordinador principal de la aplicación web Breakthrough 5x5 AI Challenge.
 * Gestiona:
 * - Estado pre-partida (solo Configuración y Posiciones visibles; tablero oculto).
 * - Transición a partida iniciada (oculta configuración en barra lateral desplegable,
 *   habilita tablero y paneles ocultables de Última Decisión e Historial).
 * - Modal Top 10 oculto hasta seleccionarse desde la barra superior.
 */

import { api } from "./api.js";
import { BoardRenderer } from "./board.js";
import { LeaderboardManager } from "./leaderboard.js";
import { COLOR_PALETTES, PIECE_STYLES, renderPieceSvg } from "./pieces.js";
import { SearchTreeViewer } from "./treeViewer.js";

const DEFAULT_JSON_SAMPLE = {
  name: "Posición personalizada",
  turn: "X",
  board: [
    ["X", ".", "X", ".", "X"],
    [".", "X", ".", "X", "."],
    [".", ".", ".", ".", "."],
    [".", "O", ".", "O", "."],
    ["O", ".", "O", ".", "O"],
  ],
};

class BreakthroughApp {
  constructor() {
    this.meta = null;
    this.sessionId = null;
    this.snapshot = null;
    this.gameStarted = false;
    this.isAutoAiRunning = false;
    this.autoAiTimeoutId = null;
    this.isAiRequestInFlight = false;
    this.matchRecordedForSession = false;

    this.panelState = {
      configSidebarOpen: false,
      decisionVisible: true,
      historyVisible: true,
    };

    this.visualConfig = {
      pieceStyle: "pawns",
      colors: {
        X: COLOR_PALETTES.X[0], // Blanco por defecto
        O: COLOR_PALETTES.O[0], // Negro por defecto
      },
    };

    this.leaderboard = new LeaderboardManager(
      document.getElementById("leaderboardBody"),
    );
    this.treeViewer = new SearchTreeViewer();
    this.board = new BoardRenderer({
      gridEl: document.getElementById("boardGrid"),
      overlayEl: document.getElementById("gameEndOverlay"),
      confettiEl: document.getElementById("confettiLayer"),
      onMoveSelected: (move) => this.handleHumanMove(move),
    });

    this.bindStaticControls();
  }

  async init() {
    this.populateStyleAndColorPickers();
    this.leaderboard.render();
    this.applyGameStartedUI(false);

    try {
      this.meta = await api.getMeta();
      this.populateAgentSelects(this.meta.agents);
      this.populatePresetSelect(this.meta.presets);
      this.updateModeVisibility();
    } catch (err) {
      this.showToast(
        `No se pudo inicializar el entorno: ${err.message}`,
        "error",
      );
    }
  }

  applyGameStartedUI(started) {
    this.gameStarted = started;
    document.body.classList.toggle("pre-game", !started);
    document.body.classList.toggle("in-game", started);

    document.querySelectorAll(".pre-game-only").forEach((el) => {
      el.classList.toggle("hidden", started);
    });
    document.querySelectorAll(".in-game-only").forEach((el) => {
      el.classList.toggle("hidden", !started);
    });

    const startBtn = document.getElementById("btnStartGame");
    startBtn.textContent = started ? "▶ Nueva partida" : "▶ Iniciar partida";

    if (started) {
      this.setConfigSidebarOpen(false);
      this.syncRightPanels();
    }
  }

  setConfigSidebarOpen(isOpen) {
    this.panelState.configSidebarOpen = isOpen;
    const panel = document.getElementById("configPanel");
    const backdrop = document.getElementById("sidebarBackdrop");
    const toggleBtn = document.getElementById("btnToggleConfigSidebar");

    panel.classList.toggle("sidebar-open", isOpen);
    backdrop.classList.toggle("hidden", !isOpen);
    toggleBtn.classList.toggle("active", isOpen);
  }

  syncRightPanels() {
    const decisionCard = document.getElementById("decisionCard");
    const historyCard = document.getElementById("historyCard");
    const rightPanel = document.getElementById("rightPanel");
    const appLayout = document.getElementById("appLayout");

    const btnDecision = document.getElementById("btnToggleDecision");
    const btnHistory = document.getElementById("btnToggleHistory");

    decisionCard.classList.toggle("hidden", !this.panelState.decisionVisible);
    historyCard.classList.toggle("hidden", !this.panelState.historyVisible);

    btnDecision.classList.toggle("active", this.panelState.decisionVisible);
    btnHistory.classList.toggle("active", this.panelState.historyVisible);

    const anyRightVisible =
      this.panelState.decisionVisible || this.panelState.historyVisible;
    if (this.gameStarted) {
      rightPanel.classList.toggle("hidden", !anyRightVisible);
      appLayout.classList.toggle("right-panel-hidden", !anyRightVisible);
    }
  }

  populateStyleAndColorPickers() {
    const styleSelect = document.getElementById("pieceStyleSelect");
    styleSelect.innerHTML = PIECE_STYLES.map(
      (s) => `<option value="${s.id}">${s.label}</option>`,
    ).join("");
    styleSelect.value = this.visualConfig.pieceStyle;

    styleSelect.addEventListener("change", () => {
      this.visualConfig.pieceStyle = styleSelect.value;
      this.refreshVisualsOnly();
    });

    for (const player of ["X", "O"]) {
      const container = document.getElementById(`colorSwatches${player}`);
      container.innerHTML = "";
      COLOR_PALETTES[player].forEach((colorObj, idx) => {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = `swatch-btn ${idx === 0 ? "active" : ""}`;
        btn.style.background = colorObj.fill;
        btn.title = colorObj.label;
        btn.setAttribute(
          "aria-label",
          `Color ${colorObj.label} para ${player}`,
        );
        btn.addEventListener("click", () => {
          container
            .querySelectorAll(".swatch-btn")
            .forEach((b) => b.classList.remove("active"));
          btn.classList.add("active");
          this.visualConfig.colors[player] = colorObj;
          this.checkColorContrast();
          this.refreshVisualsOnly();
        });
        container.appendChild(btn);
      });
    }
  }

  checkColorContrast() {
    const warn = document.getElementById("colorWarning");
    const same =
      this.visualConfig.colors.X.fill.toLowerCase() ===
      this.visualConfig.colors.O.fill.toLowerCase();
    warn.classList.toggle("hidden", !same);
  }

  populateAgentSelects(agents) {
    const html = agents
      .map((a) => `<option value="${a.agent_id}">${a.display_name}</option>`)
      .join("");

    const selX = document.getElementById("agentSelectX");
    const selO = document.getElementById("agentSelectO");
    selX.innerHTML = html;
    selO.innerHTML = html;
    selX.value = "minimax";
    selO.value = "alphabeta";
    this.syncDepthSelectors();
  }

  syncDepthSelectors() {
    for (const side of ["X", "O"]) {
      const agentEl = document.getElementById(`agentSelect${side}`);
      const depthEl = document.getElementById(`depthSelect${side}`);
      if (!agentEl || !depthEl) continue;
      const metaAgent = this.meta?.agents?.find((a) => a.agent_id === agentEl.value);
      const supportsDepth = metaAgent ? metaAgent.supports_depth : agentEl.value !== "random";
      depthEl.disabled = !supportsDepth;
      depthEl.title = supportsDepth
        ? "Profundidad de búsqueda (plies)"
        : "El agente aleatorio no utiliza profundidad de búsqueda";
    }
  }

  populatePresetSelect(presets) {
    const sel = document.getElementById("presetSelect");
    const options = [
      `<option value="">Tablero Inicial Estándar (5×5)</option>`,
      ...presets.map(
        (p) => `<option value="${p.position_id}">${p.name}</option>`,
      ),
    ];
    sel.innerHTML = options.join("");

    const updateDesc = () => {
      if (!sel.value) {
        document.getElementById("presetDescription").textContent =
          "Tablero oficial 5×5 con X en filas 1-2 y O en filas 4-5. X realiza la primera jugada.";
        return;
      }
      const found = presets.find((p) => p.position_id === sel.value);
      document.getElementById("presetDescription").textContent = found
        ? `${found.description} ${found.expected_note}`
        : "";
    };
    sel.addEventListener("change", updateDesc);
    updateDesc();
  }

  bindStaticControls() {
    document.getElementById("modeSelect").addEventListener("change", () => {
      this.updateModeVisibility();
    });
    document.getElementById("agentSelectX").addEventListener("change", () => {
      this.syncDepthSelectors();
    });
    document.getElementById("agentSelectO").addEventListener("change", () => {
      this.syncDepthSelectors();
    });

    document
      .getElementById("btnStartGame")
      .addEventListener("click", () => this.startNewGame());
    document
      .getElementById("btnStartGameHero")
      .addEventListener("click", () => this.startNewGame());
    document
      .getElementById("btnResetGame")
      .addEventListener("click", () => this.resetCurrentGame());
    document
      .getElementById("btnOverlayRestart")
      .addEventListener("click", () => this.resetCurrentGame());
    document
      .getElementById("btnOverlayDismiss")
      .addEventListener("click", () => this.board.hideOverlay());

    // Barra lateral de configuración durante la partida
    document
      .getElementById("btnToggleConfigSidebar")
      .addEventListener("click", () => {
        this.setConfigSidebarOpen(!this.panelState.configSidebarOpen);
      });
    document
      .getElementById("btnCloseConfigSidebar")
      .addEventListener("click", () => {
        this.setConfigSidebarOpen(false);
      });
    document.getElementById("sidebarBackdrop").addEventListener("click", () => {
      this.setConfigSidebarOpen(false);
    });

    // Ocultar / mostrar paneles de Última Decisión e Historial
    document
      .getElementById("btnToggleDecision")
      .addEventListener("click", () => {
        this.panelState.decisionVisible = !this.panelState.decisionVisible;
        this.syncRightPanels();
      });
    document
      .getElementById("btnCloseDecision")
      .addEventListener("click", () => {
        this.panelState.decisionVisible = false;
        this.syncRightPanels();
      });
    document
      .getElementById("btnToggleHistory")
      .addEventListener("click", () => {
        this.panelState.historyVisible = !this.panelState.historyVisible;
        this.syncRightPanels();
      });
    document.getElementById("btnCloseHistory").addEventListener("click", () => {
      this.panelState.historyVisible = false;
      this.syncRightPanels();
    });

    // Modal Top 10 (oculto por defecto)
    document
      .getElementById("btnOpenLeaderboard")
      .addEventListener("click", () => {
        this.leaderboard.render();
        document.getElementById("leaderboardModal").classList.remove("hidden");
      });
    document
      .getElementById("btnClearLeaderboard")
      .addEventListener("click", () => {
        if (confirm("¿Seguro que deseas borrar la tabla Top 10 local?")) {
          this.leaderboard.clear();
        }
      });

    document
      .getElementById("btnStepAI")
      .addEventListener("click", () => this.requestAIMove());
    document
      .getElementById("btnToggleAutoAI")
      .addEventListener("click", () => this.toggleAutoAI());

    document
      .getElementById("btnLoadPreset")
      .addEventListener("click", () => this.loadSelectedPreset());
    document
      .getElementById("btnRunCompare")
      .addEventListener("click", () => this.runAgentComparison());

    document
      .getElementById("btnOpenTree")
      .addEventListener("click", () => this.treeViewer.open());
    document
      .getElementById("btnPreviewStructuralTree")
      .addEventListener("click", () => this.requestStructuralTreePreview());

    // Modal JSON
    const jsonModal = document.getElementById("jsonModal");
    const jsonInput = document.getElementById("jsonPositionInput");
    document
      .getElementById("btnOpenJsonModal")
      .addEventListener("click", () => {
        jsonInput.value = JSON.stringify(DEFAULT_JSON_SAMPLE, null, 2);
        document.getElementById("jsonErrorText").classList.add("hidden");
        jsonModal.classList.remove("hidden");
      });
    document
      .getElementById("btnApplyJsonPosition")
      .addEventListener("click", () => this.applyCustomJsonPosition());

    // Cierre genérico de modales
    document.querySelectorAll("[data-close]").forEach((el) => {
      el.addEventListener("click", () => {
        const targetId = el.dataset.close;
        if (targetId === "treeModal") {
          this.treeViewer.close();
        } else {
          document.getElementById(targetId).classList.add("hidden");
        }
      });
    });
  }

  updateModeVisibility() {
    const mode = document.getElementById("modeSelect").value;
    const pill = document.getElementById("gameModePill");
    const labels = {
      hvh: "Humano vs Humano",
      hvai: "Humano vs IA",
      aivai: "IA vs IA",
    };
    pill.textContent = labels[mode];

    const xIsAI = mode === "aivai";
    const oIsAI = mode === "hvai" || mode === "aivai";

    document.getElementById("nameGroupX").classList.toggle("hidden", xIsAI);
    document.getElementById("agentGroupX").classList.toggle("hidden", !xIsAI);

    document.getElementById("nameGroupO").classList.toggle("hidden", oIsAI);
    document.getElementById("agentGroupO").classList.toggle("hidden", !oIsAI);

    document
      .getElementById("aiControlsRow")
      .classList.toggle("hidden", mode === "hvh");
    document
      .getElementById("btnToggleAutoAI")
      .classList.toggle("hidden", mode !== "aivai");
  }

  buildPlayerPayload(customPosition = null) {
    const mode = document.getElementById("modeSelect").value;
    const agentX = document.getElementById("agentSelectX").value;
    const agentO = document.getElementById("agentSelectO").value;
    const depthX = Number(document.getElementById("depthSelectX").value);
    const depthO = Number(document.getElementById("depthSelectO").value);

    const agentLabel = (id) => {
      const found = this.meta?.agents?.find((a) => a.agent_id === id);
      return found ? found.display_name : id;
    };

    const nameX =
      document.getElementById("playerXName").value.trim() || "Jugador 1";
    const nameO =
      document.getElementById("playerOName").value.trim() || "Jugador 2";

    const player_x =
      mode === "aivai"
        ? {
            controller: agentX,
            name: `IA · ${agentLabel(agentX)}`,
            depth: depthX,
          }
        : { controller: "human", name: nameX, depth: 2 };

    const player_o =
      mode === "hvh"
        ? { controller: "human", name: nameO, depth: 2 }
        : {
            controller: agentO,
            name: `IA · ${agentLabel(agentO)}`,
            depth: depthO,
          };

    const selectedPreset = document.getElementById("presetSelect").value;
    return {
      mode,
      player_x,
      player_o,
      preset_id: customPosition ? null : selectedPreset || null,
      custom_position: customPosition,
    };
  }

  async startNewGame(customPosition = null) {
    this.stopAutoAI();
    this.board.clearSelection();
    this.board.hideOverlay();
    this.matchRecordedForSession = false;

    try {
      const payload = this.buildPlayerPayload(customPosition);
      const snapshot = await api.createGame(payload);
      this.sessionId = snapshot.session_id;
      this.applyGameStartedUI(true);
      this.applySnapshot(snapshot, false);
      this.showToast(`Partida iniciada: ${snapshot.position_name}`, "info");
    } catch (err) {
      this.showToast(err.message, "error");
    }
  }

  async resetCurrentGame() {
    if (!this.sessionId) {
      await this.startNewGame();
      return;
    }
    this.stopAutoAI();
    this.board.clearSelection();
    this.board.hideOverlay();
    this.matchRecordedForSession = false;

    try {
      const snapshot = await api.resetGame(this.sessionId);
      this.applySnapshot(snapshot, false);
      this.showToast("Partida reiniciada.", "info");
    } catch (err) {
      this.showToast(err.message, "error");
    }
  }

  async handleHumanMove(move) {
    if (!this.sessionId || !this.gameStarted || this.isAiRequestInFlight)
      return;
    try {
      const snapshot = await api.playHumanMove(this.sessionId, {
        from_row: move.from_row,
        from_col: move.from_col,
        to_row: move.to_row,
        to_col: move.to_col,
      });
      this.applySnapshot(snapshot, true);

      const nextTurn = snapshot.state.turn;
      if (!snapshot.status.is_terminal && snapshot.players[nextTurn].is_ai) {
        this.autoAiTimeoutId = setTimeout(() => this.requestAIMove(), 260);
      }
    } catch (err) {
      this.showToast(err.message, "error");
    }
  }

  async requestAIMove() {
    if (
      !this.sessionId ||
      !this.snapshot ||
      this.snapshot.status.is_terminal ||
      this.isAiRequestInFlight
    ) {
      if (!this.snapshot || this.snapshot.status.is_terminal) {
        this.stopAutoAI();
      }
      return;
    }

    const activeTurn = this.snapshot.state.turn;
    if (!this.snapshot.players[activeTurn]?.is_ai) {
      this.stopAutoAI();
      return;
    }

    this.isAiRequestInFlight = true;
    const stepBtn = document.getElementById("btnStepAI");
    if (stepBtn) stepBtn.disabled = true;

    try {
      const snapshot = await api.playAIMove(this.sessionId, true);
      this.applySnapshot(snapshot, true);

      if (snapshot.last_decision && snapshot.last_decision.tree) {
        this.treeViewer.ingestThoughtStep({
          label: `Ply ${snapshot.state.ply_count} · ${snapshot.last_decision.agent_id}`,
          agentId: snapshot.last_decision.agent_id,
          player: snapshot.last_decision.player,
          ply: snapshot.state.ply_count,
          moveNotation: snapshot.last_decision.move?.notation || "—",
          nodesVisited: snapshot.last_decision.metrics?.nodes_visited ?? 0,
          prunes: snapshot.last_decision.metrics?.prunes ?? 0,
          depth: snapshot.last_decision.metrics?.depth ?? 0,
          value: snapshot.last_decision.metrics?.value ?? null,
          tree: snapshot.last_decision.tree,
        });
      }

      if (
        this.isAutoAiRunning &&
        !snapshot.status.is_terminal &&
        snapshot.players[snapshot.state.turn]?.is_ai
      ) {
        this.autoAiTimeoutId = setTimeout(() => this.requestAIMove(), 450);
      }
    } catch (err) {
      this.stopAutoAI();
      this.showToast(err.message, err.status === 501 ? "info" : "error");
    } finally {
      this.isAiRequestInFlight = false;
      if (stepBtn) stepBtn.disabled = false;
    }
  }

  toggleAutoAI() {
    if (this.isAutoAiRunning) {
      this.stopAutoAI();
      return;
    }
    if (!this.snapshot || this.snapshot.status.is_terminal) return;

    this.isAutoAiRunning = true;
    const btn = document.getElementById("btnToggleAutoAI");
    if (btn) btn.textContent = "⏸ Pausar IA vs IA";
    this.requestAIMove();
  }

  stopAutoAI() {
    this.isAutoAiRunning = false;
    if (this.autoAiTimeoutId !== null) {
      clearTimeout(this.autoAiTimeoutId);
      this.autoAiTimeoutId = null;
    }
    const btn = document.getElementById("btnToggleAutoAI");
    if (btn) btn.textContent = "▶ Auto IA vs IA";
  }

  async loadSelectedPreset() {
    if (!this.gameStarted || !this.sessionId) {
      await this.startNewGame();
      return;
    }

    this.stopAutoAI();
    this.board.clearSelection();
    this.board.hideOverlay();
    this.matchRecordedForSession = false;

    const presetId = document.getElementById("presetSelect").value || null;
    try {
      const snapshot = await api.loadPosition(this.sessionId, {
        preset_id: presetId,
      });
      this.applySnapshot(snapshot, false);
      this.setConfigSidebarOpen(false);
      this.showToast(`Posición cargada: ${snapshot.position_name}`, "info");
    } catch (err) {
      this.showToast(err.message, "error");
    }
  }

  async applyCustomJsonPosition() {
    const errBox = document.getElementById("jsonErrorText");
    errBox.classList.add("hidden");
    try {
      const parsed = JSON.parse(
        document.getElementById("jsonPositionInput").value,
      );
      document.getElementById("jsonModal").classList.add("hidden");

      if (!this.gameStarted || !this.sessionId) {
        await this.startNewGame(parsed);
        return;
      }

      const snapshot = await api.loadPosition(this.sessionId, {
        custom_position: parsed,
      });
      this.board.clearSelection();
      this.board.hideOverlay();
      this.matchRecordedForSession = false;
      this.applySnapshot(snapshot, false);
      this.setConfigSidebarOpen(false);
      this.showToast(
        `Posición JSON cargada: ${snapshot.position_name}`,
        "info",
      );
    } catch (err) {
      errBox.textContent = `JSON inválido: ${err.message}`;
      errBox.classList.remove("hidden");
    }
  }

  async runAgentComparison() {
    const box = document.getElementById("compareResultBox");
    if (!this.sessionId) {
      box.classList.remove("hidden");
      box.textContent =
        "Inicia una partida o carga un caso primero para ejecutar la comparación.";
      return;
    }
    const depth = Number(document.getElementById("compareDepth").value);
    box.classList.remove("hidden");
    box.textContent = "Ejecutando comparación...";

    try {
      const res = await api.compareAgents(this.sessionId, {
        agent_ids: ["minimax", "alphabeta"],
        depth,
        record_tree: true,
      });
      const mmRes = res.results.find((r) => r.agent_id === "minimax");
      const abRes = res.results.find((r) => r.agent_id === "alphabeta");
      let reductionHtml = "";
      if (mmRes?.metrics?.nodes_visited > 0 && abRes?.metrics) {
        const pct = (
          100 *
          (1 - abRes.metrics.nodes_visited / mmRes.metrics.nodes_visited)
        ).toFixed(2);
        reductionHtml = `<div><strong>Reducción de nodos α-β:</strong> ${pct}% (${mmRes.metrics.nodes_visited} → ${abRes.metrics.nodes_visited})</div>`;
      }

      const lines = res.results.map((r) => {
        if (r.implemented === false) {
          return `<div><strong>${r.agent_id}:</strong> ${r.message}</div>`;
        }
        if (r.tree) {
          this.treeViewer.ingestThoughtStep(
            {
              label: `Comp. ${r.agent_id} (d=${res.depth})`,
              agentId: r.agent_id,
              player: res.turn,
              ply: this.snapshot?.state?.ply_count ?? 0,
              moveNotation: r.move?.notation || "—",
              nodesVisited: r.metrics.nodes_visited ?? 0,
              prunes: r.metrics.prunes ?? 0,
              depth: r.metrics.depth ?? res.depth,
              value: r.metrics.value ?? null,
              tree: r.tree,
            },
            true,
          );
        }
        return `<div><strong>${r.agent_id}:</strong> jugada <code>${r.move?.notation}</code> · valor ${r.metrics.value} · nodos ${r.metrics.nodes_visited} · podas ${r.metrics.prunes} · ${r.metrics.time_ms} ms</div>`;
      });
      box.innerHTML = `
        <div><strong>${res.position_name}</strong> (Turno ${res.turn}, Prof. ${res.depth})</div>
        <div>Dist. meta X: ${res.min_distance_x ?? "—"} | Dist. meta O: ${res.min_distance_o ?? "—"}</div>
        ${reductionHtml}
        <div style="margin-top:6px;">${lines.join("")}</div>
      `;
    } catch (err) {
      box.textContent = err.message;
    }
  }

  async requestStructuralTreePreview() {
    if (!this.sessionId) {
      this.showToast(
        "Inicia primero una partida para generar la vista previa del árbol.",
        "info",
      );
      return;
    }
    try {
      const data = await api.previewStructuralTree(this.sessionId, 2, 4);
      this.treeViewer.ingestThoughtStep(
        {
          label: `Vista previa (${data.position_name})`,
          agentId: "estructura_reglas",
          player: data.turn,
          ply: this.snapshot?.state?.ply_count ?? 0,
          moveNotation: "Ramas legales",
          nodesVisited: data.nodes_visited,
          prunes: 0,
          depth: data.depth,
          value: null,
          tree: data.tree,
        },
        true,
      );
      this.showToast(data.note, "info");
    } catch (err) {
      this.showToast(err.message, "error");
    }
  }

  applySnapshot(snapshot, animateLastMove) {
    this.snapshot = snapshot;
    this.board.render(snapshot, this.visualConfig, animateLastMove);
    this.renderHud(snapshot);
    this.renderMetrics(snapshot);
    this.renderHistory(snapshot);

    if (snapshot.status.is_terminal) {
      this.stopAutoAI();
      this.board.showEndResult(snapshot);
      if (!this.matchRecordedForSession) {
        this.leaderboard.recordMatch(snapshot);
        this.matchRecordedForSession = true;
      }
    }
  }

  refreshVisualsOnly() {
    if (!this.snapshot) return;
    this.board.render(this.snapshot, this.visualConfig, false);
    this.renderHud(this.snapshot);
  }

  renderHud(snapshot) {
    const { state, status, players, legal_moves } = snapshot;
    const activeTurn = state.turn;

    document.getElementById("plyCounter").textContent = String(state.ply_count);
    document.getElementById("legalCount").textContent = String(
      legal_moves.length,
    );

    const turnPieceDot = document.getElementById("turnPiecePreview");
    turnPieceDot.innerHTML = renderPieceSvg(
      activeTurn,
      this.visualConfig.pieceStyle,
      this.visualConfig.colors[activeTurn],
    );

    if (status.is_terminal) {
      document.getElementById("turnPlayerText").textContent = status.is_draw
        ? "Partida finalizada (Empate)"
        : `Ganador: ${players[status.winner].name} (${status.winner})`;
    } else {
      document.getElementById("turnPlayerText").textContent =
        `${players[activeTurn].name} (${activeTurn})`;
    }

    for (const p of ["X", "O"]) {
      const slot = players[p];
      const card = document.getElementById(`hudCard${p}`);
      card.classList.toggle(
        "active-turn",
        !status.is_terminal && activeTurn === p,
      );

      document.getElementById(`hudAvatar${p}`).innerHTML = renderPieceSvg(
        p,
        this.visualConfig.pieceStyle,
        this.visualConfig.colors[p],
      );
      document.getElementById(`hudName${p}`).textContent = slot.name;
      document.getElementById(`hudRole${p}`).textContent = slot.is_ai
        ? `IA (${slot.controller}, d=${slot.depth}) · Bando ${p}`
        : `Humano · Bando ${p}`;
    }

    document.getElementById("hudPiecesX").textContent = String(state.pieces_x);
    document.getElementById("hudPiecesO").textContent = String(state.pieces_o);
    document.getElementById("hudDistX").textContent =
      state.min_distance_x === null ? "—" : String(state.min_distance_x);
    document.getElementById("hudDistO").textContent =
      state.min_distance_o === null ? "—" : String(state.min_distance_o);
  }

  renderMetrics(snapshot) {
    const dec = snapshot.last_decision;
    if (!dec) {
      document.getElementById("lastAgentPill").textContent = "—";
      document.getElementById("metricMove").textContent = "—";
      document.getElementById("metricValue").textContent = "—";
      document.getElementById("metricNodes").textContent = "0";
      document.getElementById("metricTime").textContent = "0.0";
      document.getElementById("metricPrunes").textContent = "0";
      document.getElementById("metricDepth").textContent = "—";
      return;
    }

    const m = dec.metrics || {};
    document.getElementById("lastAgentPill").textContent = dec.agent_id;
    document.getElementById("metricMove").textContent =
      dec.move?.notation || "—";
    document.getElementById("metricValue").textContent =
      m.value !== null && m.value !== undefined ? String(m.value) : "—";
    document.getElementById("metricNodes").textContent = String(
      m.nodes_visited ?? 0,
    );
    document.getElementById("metricTime").textContent = String(m.time_ms ?? 0);
    document.getElementById("metricPrunes").textContent = String(m.prunes ?? 0);
    document.getElementById("metricDepth").textContent = m.depth
      ? String(m.depth)
      : "—";
  }

  renderHistory(snapshot) {
    const list = document.getElementById("moveHistoryList");
    const history = snapshot.history || [];
    document.getElementById("historyCount").textContent = String(
      history.length,
    );

    if (history.length === 0) {
      list.innerHTML =
        '<li class="empty-state">Aún no hay jugadas registradas.</li>';
      return;
    }

    list.innerHTML = [...history]
      .reverse()
      .map(
        (h) => `
        <li>
          <span><strong>#${h.ply}</strong> · <span class="tag ${
            h.player === "X" ? "tag-x" : "tag-o"
          }">${h.player}</span> ${h.move.notation}</span>
          <span class="helper-text">${h.controller}</span>
        </li>`,
      )
      .join("");
  }

  showToast(message, type = "info") {
    const bar = document.getElementById("toastBar");
    if (!bar) return;
    bar.textContent = message;
    bar.className = `toast-bar toast-${type}`;
    bar.classList.remove("hidden");
    clearTimeout(this._toastTimer);
    this._toastTimer = setTimeout(() => {
      bar.classList.add("hidden");
    }, 4500);
  }
}

document.addEventListener("DOMContentLoaded", () => {
  const app = new BreakthroughApp();
  app.init();
});
