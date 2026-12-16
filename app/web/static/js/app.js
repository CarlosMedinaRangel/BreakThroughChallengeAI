/**
 * Coordinador principal de la aplicación web Breakthrough 5x5 AI Challenge.
 * - Pre-partida centrada y modo en-partida a 1 sola pantalla sin scroll vertical.
 * - Pestañas laterales ancladas al borde (Config/Casos, Decisión, Historial).
 * - Comparador flexible Modelo A (prof. A) vs Modelo B (prof. B).
 * - Laboratorio integrado de Pruebas Unitarias y Métricas Experimentales CSV.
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

function escapeHtml(val) {
  return String(val ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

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

    this.labDatasets = [];
    this.labLoadedOnce = false;

    this.panelState = {
      configSidebarOpen: false,
      decisionVisible: window.innerWidth > 1060,
      historyVisible: window.innerWidth > 1060,
    };

    this.visualConfig = {
      pieceStyle: "pawns",
      colors: {
        X: COLOR_PALETTES.X[0],
        O: COLOR_PALETTES.O[0],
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
    const edgeTab = document.getElementById("edgeTabConfig");

    panel.classList.toggle("sidebar-open", isOpen);
    backdrop.classList.toggle("hidden", !isOpen);
    edgeTab?.classList.toggle("active", isOpen);
  }

  syncRightPanels() {
    const decisionCard = document.getElementById("decisionCard");
    const historyCard = document.getElementById("historyCard");
    const rightPanel = document.getElementById("rightPanel");
    const appLayout = document.getElementById("appLayout");

    const tabDecision = document.getElementById("edgeTabDecision");
    const tabHistory = document.getElementById("edgeTabHistory");

    decisionCard.classList.toggle("hidden", !this.panelState.decisionVisible);
    historyCard.classList.toggle("hidden", !this.panelState.historyVisible);

    tabDecision?.classList.toggle("active", this.panelState.decisionVisible);
    tabHistory?.classList.toggle("active", this.panelState.historyVisible);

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
    const cmpA = document.getElementById("compareAgentA");
    const cmpB = document.getElementById("compareAgentB");

    selX.innerHTML = html;
    selO.innerHTML = html;
    cmpA.innerHTML = html;
    cmpB.innerHTML = html;

    selX.value = "minimax";
    selO.value = "alphabeta";
    cmpA.value = "minimax";
    cmpB.value = "alphabeta";
    this.syncDepthSelectors();
  }

  syncDepthSelectors() {
    const pairs = [
      ["agentSelectX", "depthSelectX"],
      ["agentSelectO", "depthSelectO"],
      ["compareAgentA", "compareDepthA"],
      ["compareAgentB", "compareDepthB"],
    ];
    for (const [agentSelId, depthSelId] of pairs) {
      const agentEl = document.getElementById(agentSelId);
      const depthEl = document.getElementById(depthSelId);
      if (!agentEl || !depthEl) continue;
      const metaAgent = this.meta?.agents?.find(
        (a) => a.agent_id === agentEl.value,
      );
      const supportsDepth = metaAgent
        ? metaAgent.supports_depth
        : agentEl.value !== "random";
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
    for (const id of [
      "agentSelectX",
      "agentSelectO",
      "compareAgentA",
      "compareAgentB",
    ]) {
      document.getElementById(id).addEventListener("change", () => {
        this.syncDepthSelectors();
      });
    }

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

    document
      .getElementById("edgeTabConfig")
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

    document
      .getElementById("edgeTabDecision")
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
      .getElementById("edgeTabHistory")
      .addEventListener("click", () => {
        this.panelState.historyVisible = !this.panelState.historyVisible;
        this.syncRightPanels();
      });
    document
      .getElementById("btnCloseHistory")
      .addEventListener("click", () => {
        this.panelState.historyVisible = false;
        this.syncRightPanels();
      });

    document
      .getElementById("btnOpenLab")
      .addEventListener("click", () => this.openLabModal());
    document
      .getElementById("labTabBtnTests")
      .addEventListener("click", () => this.switchLabTab("tests"));
    document
      .getElementById("labTabBtnMetrics")
      .addEventListener("click", () => this.switchLabTab("metrics"));
    document
      .getElementById("btnRunUnitTests")
      .addEventListener("click", () => this.runLabUnitTests());
    document
      .getElementById("btnRunExperiments")
      .addEventListener("click", () => this.runLabExperiments());
    document
      .getElementById("labDatasetSelect")
      .addEventListener("change", () => this.renderSelectedLabDataset());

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
      .addEventListener("click", () => this.treeViewer.open(false));
    document
      .getElementById("btnPreviewStructuralTree")
      .addEventListener("click", () => this.requestStructuralTreePreview());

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
        this.autoAiTimeoutId = setTimeout(() => this.requestAIMove(), 240);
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
        this.autoAiTimeoutId = setTimeout(() => this.requestAIMove(), 380);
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

    const agentA = document.getElementById("compareAgentA").value;
    const depthA = Number(document.getElementById("compareDepthA").value);
    const agentB = document.getElementById("compareAgentB").value;
    const depthB = Number(document.getElementById("compareDepthB").value);

    const labelA = `${agentA} (d=${agentA === "random" ? "—" : depthA})`;
    const labelB = `${agentB} (d=${agentB === "random" ? "—" : depthB})`;

    box.classList.remove("hidden");
    box.textContent = `Comparando ${labelA} vs ${labelB}...`;

    try {
      const res = await api.compareAgents(this.sessionId, {
        entries: [
          { agent_id: agentA, depth: depthA, label: `A · ${labelA}` },
          { agent_id: agentB, depth: depthB, label: `B · ${labelB}` },
        ],
        record_tree: true,
      });

      const [resA, resB] = res.results;
      let hasTrees = false;

      for (const r of res.results) {
        if (r.tree) {
          hasTrees = true;
          this.treeViewer.ingestThoughtStep(
            {
              label: r.label || `${r.agent_id} (d=${r.requested_depth})`,
              agentId: r.agent_id,
              player: res.turn,
              ply: this.snapshot?.state?.ply_count ?? 0,
              moveNotation: r.move?.notation || "—",
              nodesVisited: r.metrics?.nodes_visited ?? 0,
              prunes: r.metrics?.prunes ?? 0,
              depth: r.metrics?.depth ?? r.requested_depth ?? 0,
              value: r.metrics?.value ?? null,
              tree: r.tree,
            },
            true,
          );
        }
      }

      let diffSummary = "";
      if (resA?.metrics && resB?.metrics) {
        const sameMove = resA.move?.notation === resB.move?.notation;
        const nA = resA.metrics.nodes_visited ?? 0;
        const nB = resB.metrics.nodes_visited ?? 0;
        let redText = "";
        if (nA > 0 && nB > 0) {
          const pct = (100 * (1 - nB / nA)).toFixed(2);
          redText = ` · Δ nodos B vs A: <strong>${pct}%</strong> (${nA} → ${nB})`;
        }
        diffSummary = `<div>Jugada: <strong>${sameMove ? "Idéntica (" + (resA.move?.notation || "—") + ")" : "Distinta"}</strong>${redText}</div>`;
      }

      const cardsHtml = res.results
        .map((r) => {
          if (r.implemented === false) {
            return `<div class="compare-mini-card"><strong>${escapeHtml(r.label)}</strong><span>${escapeHtml(r.message)}</span></div>`;
          }
          const m = r.metrics || {};
          return `
            <div class="compare-mini-card">
              <strong>${escapeHtml(r.label)}</strong>
              <span>Jugada: <code>${escapeHtml(r.move?.notation || "—")}</code></span>
              <span>Valor: ${escapeHtml(m.value ?? "—")}</span>
              <span>Nodos: ${escapeHtml(m.nodes_visited ?? 0)} · Podas: ${escapeHtml(m.prunes ?? 0)}</span>
              <span>Tiempo: ${escapeHtml(m.time_ms ?? 0)} ms</span>
            </div>`;
        })
        .join("");

      const openSideBtn = hasTrees
        ? `<button id="btnOpenSideBySideTrees" class="btn btn-accent btn-xs btn-full" type="button">🌳 Ver árboles A vs B lado a lado</button>`
        : "";

      box.innerHTML = `
        <div><strong>${escapeHtml(res.position_name)}</strong> (Turno ${escapeHtml(res.turn)})</div>
        <div>Dist. meta X: ${res.min_distance_x ?? "—"} | Dist. meta O: ${res.min_distance_o ?? "—"}</div>
        ${diffSummary}
        <div class="compare-pair-grid">${cardsHtml}</div>
        ${openSideBtn}
      `;

      const sideBtn = document.getElementById("btnOpenSideBySideTrees");
      if (sideBtn) {
        sideBtn.addEventListener("click", () => {
          this.setConfigSidebarOpen(false);
          this.treeViewer.open(true);
        });
      }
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

  async openLabModal() {
    document.getElementById("labModal").classList.remove("hidden");
    if (!this.labLoadedOnce) {
      this.labLoadedOnce = true;
      await this.loadLabResults();
    }
  }

  switchLabTab(tabName) {
    const isTests = tabName === "tests";
    document
      .getElementById("labTabBtnTests")
      .classList.toggle("active", isTests);
    document
      .getElementById("labTabBtnMetrics")
      .classList.toggle("active", !isTests);
    document.getElementById("labPaneTests").classList.toggle("hidden", !isTests);
    document
      .getElementById("labPaneMetrics")
      .classList.toggle("hidden", isTests);
  }

  async runLabUnitTests() {
    const btn = document.getElementById("btnRunUnitTests");
    const statusPill = document.getElementById("labTestsStatusPill");
    const timePill = document.getElementById("labTestsTimePill");
    const listEl = document.getElementById("labTestsList");

    btn.disabled = true;
    statusPill.className = "pill";
    statusPill.textContent = "Ejecutando pruebas...";
    listEl.innerHTML = `<div class="empty-lab-state">Ejecutando suite <code>tests/test_rules_skeleton.py</code>...</div>`;

    try {
      const data = await api.runUnitTests();
      statusPill.className = `pill ${data.success ? "pill-ok" : "pill-fail"}`;
      statusPill.textContent = data.success
        ? `✓ ${data.passed}/${data.total} aprobadas`
        : `✕ ${data.failed} fallidas`;
      timePill.textContent = `${data.elapsed_ms} ms`;

      document.getElementById("labTestsKpis").classList.remove("hidden");
      document.getElementById("kpiTestTotal").textContent = String(data.total);
      document.getElementById("kpiTestPassed").textContent = String(data.passed);
      document.getElementById("kpiTestFailed").textContent = String(data.failed);
      document.getElementById("kpiTestElapsed").textContent = `${data.elapsed_ms} ms`;

      listEl.innerHTML = data.cases
        .map((c) => {
          const ok = c.status === "ok";
          return `
            <div class="lab-test-row ${ok ? "pass" : "fail"}">
              <div>
                <div class="lab-test-name">${ok ? "✅" : "❌"} ${escapeHtml(c.name)}</div>
                <div class="lab-test-desc">${escapeHtml(c.description || c.suite)}</div>
              </div>
              <span class="pill ${ok ? "pill-ok" : "pill-fail"}">${escapeHtml(c.status.toUpperCase())}</span>
            </div>`;
        })
        .join("");

      const rawBox = document.getElementById("labTestsRawBox");
      rawBox.classList.remove("hidden");
      document.getElementById("labTestsRawOutput").textContent = data.raw_output;
    } catch (err) {
      statusPill.className = "pill pill-fail";
      statusPill.textContent = "Error al ejecutar";
      listEl.innerHTML = `<div class="empty-lab-state">${escapeHtml(err.message)}</div>`;
    } finally {
      btn.disabled = false;
    }
  }

  async loadLabResults() {
    try {
      const data = await api.getLabResults();
      this.applyLabDatasets(data.summary, data.datasets);
    } catch (err) {
      document.getElementById("labCsvTableWrap").innerHTML =
        `<div class="empty-lab-state">${escapeHtml(err.message)}</div>`;
    }
  }

  async runLabExperiments() {
    const btn = document.getElementById("btnRunExperiments");
    btn.disabled = true;
    const prevText = btn.textContent;
    btn.textContent = "⏳ Ejecutando...";
    try {
      const data = await api.runExperiments();
      this.applyLabDatasets(data.summary, data.datasets);
      this.showToast(
        `Experimentos regenerados en ${(data.elapsed_ms / 1000).toFixed(2)} s.`,
        "info",
      );
    } catch (err) {
      this.showToast(err.message, "error");
    } finally {
      btn.disabled = false;
      btn.textContent = prevText;
    }
  }

  applyLabDatasets(summary, datasets) {
    this.labDatasets = datasets || [];
    document.getElementById("kpiAvgReduction").textContent =
      summary?.avg_ab_node_reduction_pct !== undefined
        ? `${summary.avg_ab_node_reduction_pct}%`
        : "—";
    document.getElementById("kpiMaxReduction").textContent =
      summary?.max_ab_node_reduction_pct !== undefined
        ? `${summary.max_ab_node_reduction_pct}%`
        : "—";
    document.getElementById("kpiWinMinimax").textContent =
      summary?.win_rate_vs_random?.minimax !== undefined
        ? `${summary.win_rate_vs_random.minimax}%`
        : "—";
    document.getElementById("kpiWinAlphaBeta").textContent =
      summary?.win_rate_vs_random?.alphabeta !== undefined
        ? `${summary.win_rate_vs_random.alphabeta}%`
        : "—";

    const sel = document.getElementById("labDatasetSelect");
    const currentVal = sel.value;
    sel.innerHTML = this.labDatasets
      .map(
        (d) =>
          `<option value="${escapeHtml(d.filename)}">${escapeHtml(d.title)} (${d.row_count} filas)</option>`,
      )
      .join("");
    if (currentVal && this.labDatasets.some((d) => d.filename === currentVal)) {
      sel.value = currentVal;
    }
    this.renderSelectedLabDataset();
  }

  renderSelectedLabDataset() {
    const sel = document.getElementById("labDatasetSelect");
    const ds = this.labDatasets.find((d) => d.filename === sel.value);
    const metaEl = document.getElementById("labDatasetMeta");
    const wrapEl = document.getElementById("labCsvTableWrap");
    const dlEl = document.getElementById("btnDownloadCsv");

    if (!ds) {
      metaEl.textContent = "";
      wrapEl.innerHTML = `<div class="empty-lab-state">No hay archivos CSV disponibles. Pulsa "Re-ejecutar experimentos".</div>`;
      dlEl.href = "#";
      return;
    }

    metaEl.textContent = `${ds.description} · Archivo: ${ds.filename} · Actualizado: ${ds.updated_at}`;
    dlEl.href = api.getCsvDownloadUrl(ds.filename);
    dlEl.setAttribute("download", ds.filename);

    const headHtml = ds.headers
      .map((h) => `<th>${escapeHtml(h)}</th>`)
      .join("");
    const bodyHtml = ds.rows
      .map(
        (row) =>
          `<tr>${ds.headers.map((h) => `<td>${escapeHtml(row[h])}</td>`).join("")}</tr>`,
      )
      .join("");

    wrapEl.innerHTML = `
      <table class="lab-data-table">
        <thead><tr>${headHtml}</tr></thead>
        <tbody>${bodyHtml}</tbody>
      </table>`;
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
        ? `IA (${slot.controller}, d=${slot.depth}) · ${p}`
        : `Humano · ${p}`;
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
