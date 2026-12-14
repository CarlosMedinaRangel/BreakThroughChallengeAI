/**
 * Visor Gráfico del Árbol de Búsqueda de la IA:
 * - Renderizado SVG automático basado en la estructura `SearchNodeTrace`.
 * - Modo Automático (actualiza con cada decisión de IA).
 * - Grabación del pensamiento (persistido en localStorage y exportable a JSON).
 * - Revisión paso a paso (Anterior / Siguiente / Reproducir / Pausa).
 * - Modo Comparación lado a lado entre dos pasos grabados.
 */

const RECORDINGS_KEY = "breakthrough_ai_thought_recordings_v1";

const NODE_COLORS = {
  ROOT: { fill: "#4c1d95", stroke: "#a78bfa" },
  MAX: { fill: "#1e3a8a", stroke: "#60a5fa" },
  MIN: { fill: "#881337", stroke: "#fb7185" },
  TERMINAL: { fill: "#064e3b", stroke: "#34d399" },
  CUTOFF: { fill: "#334155", stroke: "#94a3b8" },
  PREVIEW: { fill: "#1e293b", stroke: "#64748b" },
};

export class SearchTreeViewer {
  constructor() {
    this.autoSync = true;
    this.isRecording = false;
    this.isCompareMode = false;
    this.zoom = 1;
    this.playbackTimer = null;

    this.recordedSteps = this.loadRecordings();
    this.currentStepIndex = this.recordedSteps.length > 0 ? this.recordedSteps.length - 1 : -1;
    this.currentTree =
      this.currentStepIndex >= 0 ? this.recordedSteps[this.currentStepIndex] : null;
    this.selectedNodeId = null;

    this.bindElements();
    this.bindEvents();
    this.refreshSelectors();
    if (this.currentTree) {
      this.renderActiveStep();
    }
  }

  bindElements() {
    this.modalEl = document.getElementById("treeModal");
    this.chkAuto = document.getElementById("chkTreeAuto");
    this.btnToggleRecord = document.getElementById("btnToggleRecord");
    this.recBadgeHeader = document.getElementById("recBadgeHeader");
    this.btnCompareMode = document.getElementById("btnTreeCompareMode");
    this.btnExport = document.getElementById("btnExportRecording");
    this.btnClear = document.getElementById("btnClearRecording");

    this.btnPrev = document.getElementById("btnStepPrev");
    this.btnPlayPause = document.getElementById("btnPlayPause");
    this.btnNext = document.getElementById("btnStepNext");
    this.stepSelector = document.getElementById("stepSelector");
    this.recordingCounter = document.getElementById("recordingCounter");

    this.singlePane = document.getElementById("treeSinglePane");
    this.comparePane = document.getElementById("treeComparePane");
    this.svgMain = document.getElementById("treeSvg");
    this.emptyState = document.getElementById("treeEmptyState");
    this.inspectorContent = document.getElementById("nodeInspectorContent");

    this.compareSelectA = document.getElementById("compareStepA");
    this.compareSelectB = document.getElementById("compareStepB");
    this.compareStatsA = document.getElementById("compareStatsA");
    this.compareStatsB = document.getElementById("compareStatsB");
    this.svgCompareA = document.getElementById("treeSvgA");
    this.svgCompareB = document.getElementById("treeSvgB");
  }

  bindEvents() {
    this.chkAuto.addEventListener("change", () => {
      this.autoSync = this.chkAuto.checked;
    });

    this.btnToggleRecord.addEventListener("click", () => {
      this.isRecording = !this.isRecording;
      this.btnToggleRecord.classList.toggle("recording", this.isRecording);
      this.btnToggleRecord.textContent = this.isRecording
        ? "⏹ Detener grabación"
        : "⏺ Grabar pensamiento";
      this.recBadgeHeader.classList.toggle("hidden", !this.isRecording);
    });

    this.btnCompareMode.addEventListener("click", () => {
      this.isCompareMode = !this.isCompareMode;
      this.singlePane.classList.toggle("hidden", this.isCompareMode);
      this.comparePane.classList.toggle("hidden", !this.isCompareMode);
      this.btnCompareMode.textContent = this.isCompareMode ? "👁 Vista única" : "⇄ Comparar pasos";
      if (this.isCompareMode) {
        this.renderComparison();
      } else {
        this.renderActiveStep();
      }
    });

    this.btnPrev.addEventListener("click", () => this.goToStep(this.currentStepIndex - 1));
    this.btnNext.addEventListener("click", () => this.goToStep(this.currentStepIndex + 1));
    this.btnPlayPause.addEventListener("click", () => this.togglePlayback());

    this.stepSelector.addEventListener("change", () => {
      this.goToStep(Number(this.stepSelector.value));
    });

    this.compareSelectA.addEventListener("change", () => this.renderComparison());
    this.compareSelectB.addEventListener("change", () => this.renderComparison());

    document.getElementById("btnZoomIn").addEventListener("click", () => {
      this.zoom = Math.min(1.8, +(this.zoom + 0.15).toFixed(2));
      this.renderActiveStep();
    });
    document.getElementById("btnZoomOut").addEventListener("click", () => {
      this.zoom = Math.max(0.5, +(this.zoom - 0.15).toFixed(2));
      this.renderActiveStep();
    });
    document.getElementById("btnZoomReset").addEventListener("click", () => {
      this.zoom = 1;
      this.renderActiveStep();
    });

    this.btnExport.addEventListener("click", () => this.exportRecordings());
    this.btnClear.addEventListener("click", () => {
      this.stopPlayback();
      this.recordedSteps = [];
      this.currentStepIndex = -1;
      this.currentTree = null;
      this.saveRecordings();
      this.refreshSelectors();
      this.renderActiveStep();
    });
  }

  open() {
    this.modalEl.classList.remove("hidden");
    if (this.isCompareMode) {
      this.renderComparison();
    } else {
      this.renderActiveStep();
    }
  }

  close() {
    this.stopPlayback();
    this.modalEl.classList.add("hidden");
  }

  loadRecordings() {
    try {
      const raw = localStorage.getItem(RECORDINGS_KEY);
      const parsed = raw ? JSON.parse(raw) : [];
      return Array.isArray(parsed) ? parsed : [];
    } catch {
      return [];
    }
  }

  saveRecordings() {
    try {
      // Guardar hasta las últimas 30 trazas para no exceder cuota de localStorage
      const trimmed = this.recordedSteps.slice(-30);
      localStorage.setItem(RECORDINGS_KEY, JSON.stringify(trimmed));
    } catch {
      // Ignorar errores de cuota
    }
  }

  /**
   * Recibe una nueva traza (ya sea de un agente IA en vivo o de una vista previa estructural).
   */
  ingestThoughtStep(stepPayload, forceRecord = false) {
    const entry = {
      id: `step_${Date.now()}`,
      timestamp: new Date().toLocaleTimeString(),
      label: stepPayload.label || "Decisión IA",
      agentId: stepPayload.agentId || "preview",
      player: stepPayload.player || "X",
      ply: stepPayload.ply ?? 0,
      moveNotation: stepPayload.moveNotation || "—",
      nodesVisited: stepPayload.nodesVisited ?? 0,
      prunes: stepPayload.prunes ?? 0,
      depth: stepPayload.depth ?? 0,
      value: stepPayload.value ?? null,
      tree: stepPayload.tree,
    };

    if (this.isRecording || forceRecord) {
      this.recordedSteps.push(entry);
      this.saveRecordings();
      this.currentStepIndex = this.recordedSteps.length - 1;
      this.refreshSelectors();
    }

    if (this.autoSync || forceRecord) {
      this.currentTree = entry;
      this.renderActiveStep();
    }
  }

  refreshSelectors() {
    const count = this.recordedSteps.length;
    this.recordingCounter.textContent = `${count} ${count === 1 ? "paso" : "pasos"}`;

    const optionsHtml =
      count === 0
        ? '<option value="-1">Sin pasos grabados</option>'
        : this.recordedSteps
            .map(
              (s, idx) =>
                `<option value="${idx}">#${idx + 1} · ${s.label} (${s.moveNotation})</option>`
            )
            .join("");

    this.stepSelector.innerHTML = optionsHtml;
    this.compareSelectA.innerHTML = optionsHtml;
    this.compareSelectB.innerHTML = optionsHtml;

    if (count > 0) {
      this.currentStepIndex = Math.max(0, Math.min(this.currentStepIndex, count - 1));
      this.stepSelector.value = String(this.currentStepIndex);
      this.compareSelectA.value = String(Math.max(0, count - 2));
      this.compareSelectB.value = String(count - 1);
    }
  }

  goToStep(idx) {
    if (this.recordedSteps.length === 0) return;
    if (idx < 0 || idx >= this.recordedSteps.length) return;
    this.currentStepIndex = idx;
    this.stepSelector.value = String(idx);
    this.currentTree = this.recordedSteps[idx];
    this.selectedNodeId = null;
    this.renderActiveStep();
  }

  togglePlayback() {
    if (this.playbackTimer) {
      this.stopPlayback();
      return;
    }
    if (this.recordedSteps.length <= 1) return;

    if (this.currentStepIndex >= this.recordedSteps.length - 1) {
      this.goToStep(0);
    }
    this.btnPlayPause.textContent = "⏸ Pausar";
    this.playbackTimer = setInterval(() => {
      if (this.currentStepIndex < this.recordedSteps.length - 1) {
        this.goToStep(this.currentStepIndex + 1);
      } else {
        this.stopPlayback();
      }
    }, 1200);
  }

  stopPlayback() {
    if (this.playbackTimer) {
      clearInterval(this.playbackTimer);
      this.playbackTimer = null;
    }
    this.btnPlayPause.textContent = "▶ Reproducir";
  }

  renderActiveStep() {
    if (!this.currentTree || !this.currentTree.tree) {
      this.emptyState.classList.remove("hidden");
      this.svgMain.innerHTML = "";
      this.inspectorContent.classList.add("hidden");
      return;
    }
    this.emptyState.classList.add("hidden");
    this.renderTreeIntoSvg(this.svgMain, this.currentTree.tree, this.zoom, (node) =>
      this.showNodeDetails(node)
    );
  }

  renderComparison() {
    const idxA = Number(this.compareSelectA.value);
    const idxB = Number(this.compareSelectB.value);
    const stepA = this.recordedSteps[idxA];
    const stepB = this.recordedSteps[idxB];

    if (stepA && stepA.tree) {
      this.compareStatsA.textContent =
        `${stepA.agentId} | Jugada: ${stepA.moveNotation} | Nodos: ${stepA.nodesVisited} | Podas: ${stepA.prunes} | Prof: ${stepA.depth}`;
      this.renderTreeIntoSvg(this.svgCompareA, stepA.tree, 0.85, () => {});
    } else {
      this.compareStatsA.textContent = "Graba al menos un paso para comparar.";
      this.svgCompareA.innerHTML = "";
    }

    if (stepB && stepB.tree) {
      this.compareStatsB.textContent =
        `${stepB.agentId} | Jugada: ${stepB.moveNotation} | Nodos: ${stepB.nodesVisited} | Podas: ${stepB.prunes} | Prof: ${stepB.depth}`;
      this.renderTreeIntoSvg(this.svgCompareB, stepB.tree, 0.85, () => {});
    } else {
      this.compareStatsB.textContent = "Graba otro paso para comparar lado a lado.";
      this.svgCompareB.innerHTML = "";
    }
  }

  /**
   * Calcula un layout jerárquico ordenado (Reingold-Tilford simplificado por hojas)
   * y dibuja el árbol en el SVG destino.
   */
  renderTreeIntoSvg(svgEl, rootNode, zoomScale, onSelectNode) {
    const NODE_W = 104;
    const NODE_H = 54;
    const H_GAP = 24;
    const V_GAP = 88;
    const PAD = 36;

    let leafCursor = 0;
    let maxDepth = 0;
    const nodes = [];
    const edges = [];

    const layout = (node, depth) => {
      maxDepth = Math.max(maxDepth, depth);
      const children = node.children || [];
      let xCenter;

      if (children.length === 0) {
        xCenter = PAD + leafCursor * (NODE_W + H_GAP) + NODE_W / 2;
        leafCursor += 1;
      } else {
        const childCoords = children.map((ch) => layout(ch, depth + 1));
        xCenter = (childCoords[0].x + childCoords[childCoords.length - 1].x) / 2;
        for (const chCoord of childCoords) {
          edges.push({
            fromX: xCenter,
            fromY: PAD + depth * (NODE_H + V_GAP) + NODE_H,
            toX: chCoord.x,
            toY: chCoord.y,
            pruned: chCoord.node.pruned,
            best: node.is_best_path && chCoord.node.is_best_path,
          });
        }
      }

      const yTop = PAD + depth * (NODE_H + V_GAP);
      const positioned = { node, x: xCenter, y: yTop };
      nodes.push(positioned);
      return positioned;
    };

    layout(rootNode, 0);

    const width = Math.max(520, PAD * 2 + Math.max(1, leafCursor) * (NODE_W + H_GAP));
    const height = Math.max(320, PAD * 2 + (maxDepth + 1) * (NODE_H + V_GAP));

    svgEl.setAttribute("width", String(Math.round(width * zoomScale)));
    svgEl.setAttribute("height", String(Math.round(height * zoomScale)));
    svgEl.setAttribute("viewBox", `0 0 ${width} ${height}`);

    const edgesMarkup = edges
      .map((e) => {
        const midY = (e.fromY + e.toY) / 2;
        const cls = e.pruned
          ? "tree-edge pruned-edge"
          : e.best
          ? "tree-edge best-edge"
          : "tree-edge";
        return `<path class="${cls}" d="M ${e.fromX} ${e.fromY} C ${e.fromX} ${midY}, ${e.toX} ${midY}, ${e.toX} ${e.toY}" />`;
      })
      .join("");

    const nodesMarkup = nodes
      .map(({ node, x, y }) => {
        const style = node.pruned
          ? { fill: "#334155", stroke: "#f87171" }
          : NODE_COLORS[node.node_type] || NODE_COLORS.PREVIEW;
        const strokeColor = node.is_best_path ? "#f59e0b" : style.stroke;
        const title = node.move_notation || "RAÍZ";
        const valText =
          node.value !== null && node.value !== undefined
            ? `v=${Number(node.value).toFixed(1)}`
            : node.pruned
            ? "PODADO"
            : `${node.node_type} (${node.player_turn})`;

        return `
          <g class="tree-node-group ${this.selectedNodeId === node.node_id ? "selected" : ""}"
             data-node-id="${node.node_id}" transform="translate(${x - NODE_W / 2}, ${y})">
            <rect class="tree-node-rect" width="${NODE_W}" height="${NODE_H}"
              fill="${style.fill}" stroke="${strokeColor}"
              ${node.pruned ? 'stroke-dasharray="5 3"' : ""} />
            <text x="${NODE_W / 2}" y="22" text-anchor="middle" fill="#f8fafc" font-size="12" font-weight="700">
              ${title}
            </text>
            <text x="${NODE_W / 2}" y="40" text-anchor="middle" fill="#cbd5e1" font-size="10.5">
              ${valText}
            </text>
          </g>`;
      })
      .join("");

    svgEl.innerHTML = `<g>${edgesMarkup}</g><g>${nodesMarkup}</g>`;

    const nodeLookup = new Map(nodes.map((n) => [n.node.node_id, n.node]));
    svgEl.querySelectorAll(".tree-node-group").forEach((groupEl) => {
      groupEl.addEventListener("click", () => {
        const id = groupEl.dataset.nodeId;
        this.selectedNodeId = id;
        svgEl.querySelectorAll(".tree-node-group").forEach((g) => g.classList.remove("selected"));
        groupEl.classList.add("selected");
        const found = nodeLookup.get(id);
        if (found) onSelectNode(found);
      });
    });
  }

  showNodeDetails(node) {
    this.inspectorContent.classList.remove("hidden");
    const miniBoardHtml = node.board_preview
      ? `<div class="mini-board">${node.board_preview
          .flat()
          .map(
            (c) =>
              `<span class="mini-cell ${c === "X" ? "cell-x" : c === "O" ? "cell-o" : ""}">${
                c === "." ? "" : c
              }</span>`
          )
          .join("")}</div>`
      : "";

    this.inspectorContent.innerHTML = `
      <div class="inspector-kv"><span>ID Nodo</span><strong>${node.node_id}</strong></div>
      <div class="inspector-kv"><span>Jugada</span><strong>${node.move_notation || "Estado raíz"}</strong></div>
      <div class="inspector-kv"><span>Tipo</span><strong>${node.node_type}</strong></div>
      <div class="inspector-kv"><span>Turno</span><strong>${node.player_turn}</strong></div>
      <div class="inspector-kv"><span>Profundidad</span><strong>${node.depth}</strong></div>
      <div class="inspector-kv"><span>Valor</span><strong>${node.value ?? "Sin evaluar"}</strong></div>
      <div class="inspector-kv"><span>Alfa (α) / Beta (β)</span><strong>${node.alpha ?? "—"} / ${node.beta ?? "—"}</strong></div>
      <div class="inspector-kv"><span>¿Podado?</span><strong>${node.pruned ? "Sí" : "No"}</strong></div>
      ${miniBoardHtml}
    `;
  }

  exportRecordings() {
    const blob = new Blob([JSON.stringify(this.recordedSteps, null, 2)], {
      type: "application/json",
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "breakthrough_pensamiento_ia.json";
    a.click();
    URL.revokeObjectURL(url);
  }
}
