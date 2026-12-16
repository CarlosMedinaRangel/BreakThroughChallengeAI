/**
 * Visor Gráfico de Alto Rendimiento del Árbol de Búsqueda IA:
 * - Plegado/expansión interactiva por nodo con badges `+N` / `−`.
 * - Modos rápidos: Compacto (raíz + nivel 1 + ruta óptima), Expandir todo, Solo mejor ruta.
 * - Pan (arrastrar) y zoom suave con rueda del ratón o botones + Auto-Ajuste (Fit).
 * - Grabación del pensamiento en localStorage, reproducción y comparación lado a lado.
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

function countSubtreeNodes(node) {
  let count = 1;
  for (const ch of node.children || []) {
    count += countSubtreeNodes(ch);
  }
  return count;
}

class PanZoomController {
  constructor(wrapEl, svgEl, onZoomChange = null) {
    this.wrapEl = wrapEl;
    this.svgEl = svgEl;
    this.onZoomChange = onZoomChange;
    this.scale = 1;
    this.tx = 20;
    this.ty = 20;
    this.contentW = 600;
    this.contentH = 360;
    this.isDragging = false;
    this.dragStartX = 0;
    this.dragStartY = 0;
    this.startTx = 0;
    this.startTy = 0;

    this.bindPointerEvents();
  }

  bindPointerEvents() {
    this.wrapEl.addEventListener("wheel", (e) => {
      e.preventDefault();
      const rect = this.wrapEl.getBoundingClientRect();
      const mx = e.clientX - rect.left;
      const my = e.clientY - rect.top;
      const factor = e.deltaY < 0 ? 1.12 : 0.89;
      this.zoomAt(mx, my, this.scale * factor);
    }, { passive: false });

    this.wrapEl.addEventListener("pointerdown", (e) => {
      if (e.target.closest(".tree-node-group") || e.target.closest(".tree-collapse-badge")) {
        return;
      }
      this.isDragging = true;
      this.dragStartX = e.clientX;
      this.dragStartY = e.clientY;
      this.startTx = this.tx;
      this.startTy = this.ty;
      this.wrapEl.classList.add("is-panning");
      this.wrapEl.setPointerCapture?.(e.pointerId);
    });

    this.wrapEl.addEventListener("pointermove", (e) => {
      if (!this.isDragging) return;
      this.tx = this.startTx + (e.clientX - this.dragStartX);
      this.ty = this.startTy + (e.clientY - this.dragStartY);
      this.applyTransform();
    });

    const endDrag = () => {
      if (!this.isDragging) return;
      this.isDragging = false;
      this.wrapEl.classList.remove("is-panning");
    };
    this.wrapEl.addEventListener("pointerup", endDrag);
    this.wrapEl.addEventListener("pointercancel", endDrag);
  }

  setContentBounds(w, h) {
    this.contentW = Math.max(200, w);
    this.contentH = Math.max(160, h);
  }

  zoomAt(cx, cy, nextScale) {
    const clamped = Math.max(0.2, Math.min(2.4, nextScale));
    const ratio = clamped / this.scale;
    this.tx = cx - (cx - this.tx) * ratio;
    this.ty = cy - (cy - this.ty) * ratio;
    this.scale = clamped;
    this.applyTransform();
  }

  zoomCenter(nextScale) {
    const rect = this.wrapEl.getBoundingClientRect();
    this.zoomAt(rect.width / 2, rect.height / 2, nextScale);
  }

  fitToView() {
    const rect = this.wrapEl.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    const pad = 24;
    const scaleX = (rect.width - pad * 2) / this.contentW;
    const scaleY = (rect.height - pad * 2) / this.contentH;
    this.scale = Math.max(0.22, Math.min(1.15, Math.min(scaleX, scaleY)));
    this.tx = (rect.width - this.contentW * this.scale) / 2;
    this.ty = Math.max(pad, (rect.height - this.contentH * this.scale) / 2);
    this.applyTransform();
  }

  resetZoom() {
    const rect = this.wrapEl.getBoundingClientRect();
    this.scale = 1;
    this.tx = Math.max(16, (rect.width - this.contentW) / 2);
    this.ty = 20;
    this.applyTransform();
  }

  applyTransform() {
    const vp = this.svgEl.querySelector("g.tree-viewport");
    if (vp) {
      vp.setAttribute("transform", `translate(${this.tx.toFixed(1)}, ${this.ty.toFixed(1)}) scale(${this.scale.toFixed(3)})`);
    }
    if (this.onZoomChange) {
      this.onZoomChange(this.scale);
    }
  }
}

export class SearchTreeViewer {
  constructor() {
    this.autoSync = true;
    this.isRecording = false;
    this.isCompareMode = false;
    this.playbackTimer = null;

    this.recordedSteps = this.loadRecordings();
    this.currentStepIndex = this.recordedSteps.length > 0 ? this.recordedSteps.length - 1 : -1;
    this.currentTree =
      this.currentStepIndex >= 0 ? this.recordedSteps[this.currentStepIndex] : null;
    this.selectedNodeId = null;

    this.collapsedIds = new Set();
    this.bestOnlyMode = false;
    this.collapsedA = new Set();
    this.collapsedB = new Set();

    this.bindElements();
    this.pzMain = new PanZoomController(this.canvasWrapMain, this.svgMain, (scale) => {
      if (this.btnZoomReset) {
        this.btnZoomReset.textContent = `${Math.round(scale * 100)}%`;
      }
    });
    this.pzA = new PanZoomController(this.canvasWrapA, this.svgCompareA);
    this.pzB = new PanZoomController(this.canvasWrapB, this.svgCompareB);

    this.bindEvents();
    this.refreshSelectors();
    if (this.currentTree?.tree) {
      this.applyCompactCollapse(this.currentTree.tree, this.collapsedIds);
      this.renderActiveStep(true);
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

    this.btnCompact = document.getElementById("btnTreeCompact");
    this.btnExpandAll = document.getElementById("btnTreeExpandAll");
    this.btnBestOnly = document.getElementById("btnTreeBestOnly");
    this.btnFit = document.getElementById("btnTreeFit");

    this.btnPrev = document.getElementById("btnStepPrev");
    this.btnPlayPause = document.getElementById("btnPlayPause");
    this.btnNext = document.getElementById("btnStepNext");
    this.btnZoomReset = document.getElementById("btnZoomReset");
    this.stepSelector = document.getElementById("stepSelector");
    this.recordingCounter = document.getElementById("recordingCounter");
    this.nodeStatsPill = document.getElementById("treeNodeStats");

    this.singlePane = document.getElementById("treeSinglePane");
    this.comparePane = document.getElementById("treeComparePane");
    this.canvasWrapMain = document.getElementById("treeCanvasWrap");
    this.canvasWrapA = document.getElementById("treeCanvasWrapA");
    this.canvasWrapB = document.getElementById("treeCanvasWrapB");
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
      this.btnToggleRecord.textContent = this.isRecording ? "⏹ Detener" : "⏺ Grabar";
      this.recBadgeHeader.classList.toggle("hidden", !this.isRecording);
    });

    this.btnCompareMode.addEventListener("click", () => {
      this.setCompareMode(!this.isCompareMode);
    });

    this.btnCompact.addEventListener("click", () => {
      if (!this.currentTree?.tree) return;
      this.bestOnlyMode = false;
      this.applyCompactCollapse(this.currentTree.tree, this.collapsedIds);
      this.renderActiveStep(true);
    });

    this.btnExpandAll.addEventListener("click", () => {
      if (!this.currentTree?.tree) return;
      this.bestOnlyMode = false;
      this.collapsedIds.clear();
      this.renderActiveStep(true);
    });

    this.btnBestOnly.addEventListener("click", () => {
      if (!this.currentTree?.tree) return;
      this.bestOnlyMode = !this.bestOnlyMode;
      this.btnBestOnly.classList.toggle("btn-accent", this.bestOnlyMode);
      this.btnBestOnly.classList.toggle("btn-secondary", !this.bestOnlyMode);
      this.renderActiveStep(true);
    });

    this.btnFit.addEventListener("click", () => {
      if (this.isCompareMode) {
        this.pzA.fitToView();
        this.pzB.fitToView();
      } else {
        this.pzMain.fitToView();
      }
    });

    this.btnPrev.addEventListener("click", () => this.goToStep(this.currentStepIndex - 1));
    this.btnNext.addEventListener("click", () => this.goToStep(this.currentStepIndex + 1));
    this.btnPlayPause.addEventListener("click", () => this.togglePlayback());

    this.stepSelector.addEventListener("change", () => {
      this.goToStep(Number(this.stepSelector.value));
    });

    this.compareSelectA.addEventListener("change", () => {
      this.collapsedA.clear();
      this.renderComparison(true);
    });
    this.compareSelectB.addEventListener("change", () => {
      this.collapsedB.clear();
      this.renderComparison(true);
    });

    document.getElementById("btnZoomIn").addEventListener("click", () => {
      this.pzMain.zoomCenter(this.pzMain.scale * 1.18);
    });
    document.getElementById("btnZoomOut").addEventListener("click", () => {
      this.pzMain.zoomCenter(this.pzMain.scale * 0.84);
    });
    this.btnZoomReset.addEventListener("click", () => {
      this.pzMain.resetZoom();
    });

    this.btnExport.addEventListener("click", () => this.exportRecordings());
    this.btnClear.addEventListener("click", () => {
      this.stopPlayback();
      this.recordedSteps = [];
      this.currentStepIndex = -1;
      this.currentTree = null;
      this.collapsedIds.clear();
      this.saveRecordings();
      this.refreshSelectors();
      this.renderActiveStep(false);
    });
  }

  setCompareMode(enabled) {
    this.isCompareMode = enabled;
    this.singlePane.classList.toggle("hidden", enabled);
    this.comparePane.classList.toggle("hidden", !enabled);
    this.btnCompareMode.textContent = enabled ? "👁 Vista única" : "⇄ Comparar pasos";
    if (enabled) {
      this.renderComparison(true);
    } else {
      this.renderActiveStep(true);
    }
  }

  open(compareMode = false) {
    this.modalEl.classList.remove("hidden");
    this.setCompareMode(compareMode);
    requestAnimationFrame(() => {
      if (this.isCompareMode) {
        this.pzA.fitToView();
        this.pzB.fitToView();
      } else {
        this.pzMain.fitToView();
      }
    });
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
      const trimmed = this.recordedSteps.slice(-24);
      localStorage.setItem(RECORDINGS_KEY, JSON.stringify(trimmed));
    } catch {
      // Ignorar errores de cuota
    }
  }

  applyCompactCollapse(rootNode, targetSet) {
    targetSet.clear();
    const total = countSubtreeNodes(rootNode);
    if (total <= 25) return;

    const visit = (node, depth) => {
      const children = node.children || [];
      if (children.length === 0) return;
      if (depth >= 1 && !node.is_best_path) {
        targetSet.add(node.node_id);
        return;
      }
      for (const ch of children) {
        visit(ch, depth + 1);
      }
    };
    visit(rootNode, 0);
  }

  ingestThoughtStep(stepPayload, forceRecord = false) {
    const entry = {
      id: `step_${Date.now()}_${Math.floor(Math.random() * 1000)}`,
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
      this.bestOnlyMode = false;
      this.btnBestOnly?.classList.remove("btn-accent");
      this.btnBestOnly?.classList.add("btn-secondary");
      if (entry.tree) {
        this.applyCompactCollapse(entry.tree, this.collapsedIds);
      }
      this.renderActiveStep(true);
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
    if (this.currentTree?.tree) {
      this.applyCompactCollapse(this.currentTree.tree, this.collapsedIds);
    }
    this.renderActiveStep(true);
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

  renderActiveStep(autoFit = false) {
    if (!this.currentTree || !this.currentTree.tree) {
      this.emptyState.classList.remove("hidden");
      this.svgMain.innerHTML = "";
      this.inspectorContent.classList.add("hidden");
      this.nodeStatsPill.classList.add("hidden");
      return;
    }
    this.emptyState.classList.add("hidden");
    const stats = this.renderTreeIntoSvg({
      svgEl: this.svgMain,
      pz: this.pzMain,
      rootNode: this.currentTree.tree,
      collapsedSet: this.collapsedIds,
      bestOnly: this.bestOnlyMode,
      onSelectNode: (node) => this.showNodeDetails(node),
      onToggleCollapse: (nodeId) => {
        if (this.collapsedIds.has(nodeId)) this.collapsedIds.delete(nodeId);
        else this.collapsedIds.add(nodeId);
        this.renderActiveStep(false);
      },
      autoFit,
    });
    this.nodeStatsPill.textContent = `${stats.visibleNodes} / ${stats.totalNodes} nodos`;
    this.nodeStatsPill.classList.remove("hidden");
  }

  renderComparison(autoFit = false) {
    const idxA = Number(this.compareSelectA.value);
    const idxB = Number(this.compareSelectB.value);
    const stepA = this.recordedSteps[idxA];
    const stepB = this.recordedSteps[idxB];

    if (stepA && stepA.tree) {
      if (autoFit) this.applyCompactCollapse(stepA.tree, this.collapsedA);
      this.compareStatsA.textContent =
        `${stepA.label} | Jugada: ${stepA.moveNotation} | Nodos: ${stepA.nodesVisited} | Podas: ${stepA.prunes} | Prof: ${stepA.depth}`;
      this.renderTreeIntoSvg({
        svgEl: this.svgCompareA,
        pz: this.pzA,
        rootNode: stepA.tree,
        collapsedSet: this.collapsedA,
        bestOnly: false,
        onSelectNode: () => {},
        onToggleCollapse: (nid) => {
          if (this.collapsedA.has(nid)) this.collapsedA.delete(nid);
          else this.collapsedA.add(nid);
          this.renderComparison(false);
        },
        autoFit,
      });
    } else {
      this.compareStatsA.textContent = "Graba al menos un paso para comparar.";
      this.svgCompareA.innerHTML = "";
    }

    if (stepB && stepB.tree) {
      if (autoFit) this.applyCompactCollapse(stepB.tree, this.collapsedB);
      this.compareStatsB.textContent =
        `${stepB.label} | Jugada: ${stepB.moveNotation} | Nodos: ${stepB.nodesVisited} | Podas: ${stepB.prunes} | Prof: ${stepB.depth}`;
      this.renderTreeIntoSvg({
        svgEl: this.svgCompareB,
        pz: this.pzB,
        rootNode: stepB.tree,
        collapsedSet: this.collapsedB,
        bestOnly: false,
        onSelectNode: () => {},
        onToggleCollapse: (nid) => {
          if (this.collapsedB.has(nid)) this.collapsedB.delete(nid);
          else this.collapsedB.add(nid);
          this.renderComparison(false);
        },
        autoFit,
      });
    } else {
      this.compareStatsB.textContent = "Graba otro paso para comparar lado a lado.";
      this.svgCompareB.innerHTML = "";
    }
  }

  renderTreeIntoSvg({
    svgEl,
    pz,
    rootNode,
    collapsedSet,
    bestOnly,
    onSelectNode,
    onToggleCollapse,
    autoFit,
  }) {
    const NODE_W = 104;
    const NODE_H = 54;
    const H_GAP = 22;
    const V_GAP = 86;
    const PAD = 34;

    const totalNodes = countSubtreeNodes(rootNode);
    let leafCursor = 0;
    let maxDepth = 0;
    const nodes = [];
    const edges = [];

    const getVisibleChildren = (node) => {
      const allChildren = node.children || [];
      if (allChildren.length === 0) return [];
      if (bestOnly) {
        return allChildren.filter((c) => c.is_best_path);
      }
      if (collapsedSet.has(node.node_id)) return [];
      return allChildren;
    };

    const layout = (node, depth) => {
      maxDepth = Math.max(maxDepth, depth);
      const visChildren = getVisibleChildren(node);
      let xCenter;

      if (visChildren.length === 0) {
        xCenter = PAD + leafCursor * (NODE_W + H_GAP) + NODE_W / 2;
        leafCursor += 1;
      } else {
        const childCoords = visChildren.map((ch) => layout(ch, depth + 1));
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
      const allChildrenCount = (node.children || []).length;
      const isCollapsed = !bestOnly && allChildrenCount > 0 && collapsedSet.has(node.node_id);
      const hiddenDesc = isCollapsed ? countSubtreeNodes(node) - 1 : 0;

      const positioned = {
        node,
        x: xCenter,
        y: yTop,
        hasChildren: allChildrenCount > 0 && !bestOnly,
        isCollapsed,
        hiddenDesc,
      };
      nodes.push(positioned);
      return positioned;
    };

    layout(rootNode, 0);

    const width = Math.max(360, PAD * 2 + Math.max(1, leafCursor) * (NODE_W + H_GAP));
    const height = Math.max(260, PAD * 2 + (maxDepth + 1) * (NODE_H + V_GAP));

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
      .map(({ node, x, y, hasChildren, isCollapsed, hiddenDesc }) => {
        const style = node.pruned
          ? { fill: "#334155", stroke: "#f87171" }
          : NODE_COLORS[node.node_type] || NODE_COLORS.PREVIEW;
        const strokeColor = node.is_best_path ? "#f59e0b" : style.stroke;
        const title = node.move_notation || "RAÍZ";
        const valText =
          node.value !== null && node.value !== undefined && typeof node.value === "number"
            ? `v=${node.value.toFixed(1)}`
            : node.value !== null && node.value !== undefined
            ? `v=${node.value}`
            : node.pruned
            ? "PODADO"
            : `${node.node_type} (${node.player_turn})`;

        const badgeMarkup = hasChildren
          ? `<g class="tree-collapse-badge" data-toggle-id="${node.node_id}" transform="translate(${NODE_W / 2 - 22}, ${NODE_H - 9})">
               <rect width="44" height="18"></rect>
               <text x="22" y="12.5" text-anchor="middle">${isCollapsed ? `+${hiddenDesc}` : "−"}</text>
             </g>`
          : "";

        return `
          <g class="tree-node-group ${this.selectedNodeId === node.node_id ? "selected" : ""}"
             data-node-id="${node.node_id}" transform="translate(${x - NODE_W / 2}, ${y})">
            <rect class="tree-node-rect" width="${NODE_W}" height="${NODE_H}"
              fill="${style.fill}" stroke="${strokeColor}"
              ${node.pruned ? 'stroke-dasharray="5 3"' : ""} />
            <text x="${NODE_W / 2}" y="21" text-anchor="middle" fill="#f8fafc" font-size="11.5" font-weight="700">
              ${title}
            </text>
            <text x="${NODE_W / 2}" y="38" text-anchor="middle" fill="#cbd5e1" font-size="10">
              ${valText}
            </text>
            ${badgeMarkup}
          </g>`;
      })
      .join("");

    svgEl.innerHTML = `<g class="tree-viewport"><g>${edgesMarkup}</g><g>${nodesMarkup}</g></g>`;
    pz.setContentBounds(width, height);
    if (autoFit) {
      pz.fitToView();
    } else {
      pz.applyTransform();
    }

    const nodeLookup = new Map(nodes.map((n) => [n.node.node_id, n.node]));
    svgEl.querySelectorAll(".tree-collapse-badge").forEach((badgeEl) => {
      badgeEl.addEventListener("click", (ev) => {
        ev.stopPropagation();
        const tid = badgeEl.dataset.toggleId;
        if (tid) onToggleCollapse(tid);
      });
    });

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

    return { visibleNodes: nodes.length, totalNodes };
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

    const childCount = (node.children || []).length;
    const isCollapsed = this.collapsedIds.has(node.node_id);
    const toggleBtnHtml =
      childCount > 0 && !this.bestOnlyMode
        ? `<button id="btnInspectorToggleBranch" class="btn btn-secondary btn-xs btn-full" type="button">
             ${isCollapsed ? `⊞ Expandir rama (${countSubtreeNodes(node) - 1} nodos)` : "🗜 Plegar rama"}
           </button>`
        : "";

    this.inspectorContent.innerHTML = `
      ${toggleBtnHtml}
      <div class="inspector-kv"><span>ID Nodo</span><strong>${node.node_id}</strong></div>
      <div class="inspector-kv"><span>Jugada</span><strong>${node.move_notation || "Estado raíz"}</strong></div>
      <div class="inspector-kv"><span>Tipo</span><strong>${node.node_type}</strong></div>
      <div class="inspector-kv"><span>Turno</span><strong>${node.player_turn}</strong></div>
      <div class="inspector-kv"><span>Profundidad</span><strong>${node.depth}</strong></div>
      <div class="inspector-kv"><span>Valor</span><strong>${node.value ?? "Sin evaluar"}</strong></div>
      <div class="inspector-kv"><span>Alfa (α) / Beta (β)</span><strong>${node.alpha ?? "—"} / ${node.beta ?? "—"}</strong></div>
      <div class="inspector-kv"><span>¿Podado?</span><strong>${node.pruned ? "Sí" : "No"}</strong></div>
      <div class="inspector-kv"><span>Hijos directos</span><strong>${childCount}</strong></div>
      ${miniBoardHtml}
    `;

    const btnToggle = document.getElementById("btnInspectorToggleBranch");
    if (btnToggle) {
      btnToggle.addEventListener("click", () => {
        if (this.collapsedIds.has(node.node_id)) this.collapsedIds.delete(node.node_id);
        else this.collapsedIds.add(node.node_id);
        this.renderActiveStep(false);
        this.showNodeDetails(node);
      });
    }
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
