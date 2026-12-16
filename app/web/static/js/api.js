/**
 * Cliente HTTP desacoplado para comunicarse con los endpoints REST de Breakthrough.
 */

async function requestJson(url, options = {}) {
  const response = await fetch(url, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });

  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const err = new Error(data.detail || `Error HTTP ${response.status}`);
    err.status = response.status;
    err.payload = data;
    throw err;
  }
  return data;
}

export const api = {
  getMeta() {
    return requestJson("/api/meta");
  },

  createGame(payload) {
    return requestJson("/api/game/new", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  resetGame(sessionId) {
    return requestJson(`/api/game/${sessionId}/reset`, {
      method: "POST",
    });
  },

  playHumanMove(sessionId, move) {
    return requestJson(`/api/game/${sessionId}/move`, {
      method: "POST",
      body: JSON.stringify(move),
    });
  },

  playAIMove(sessionId, recordTree = true) {
    return requestJson(`/api/game/${sessionId}/ai-move`, {
      method: "POST",
      body: JSON.stringify({ record_tree: recordTree }),
    });
  },

  loadPosition(sessionId, payload) {
    return requestJson(`/api/game/${sessionId}/load-position`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  compareAgents(sessionId, payload) {
    return requestJson(`/api/game/${sessionId}/compare`, {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  previewStructuralTree(sessionId, depth = 2, branchLimit = 4) {
    return requestJson(`/api/game/${sessionId}/preview-tree`, {
      method: "POST",
      body: JSON.stringify({ depth, branch_limit: branchLimit }),
    });
  },

  getLabResults() {
    return requestJson("/api/lab/results");
  },

  runUnitTests() {
    return requestJson("/api/lab/run-tests", {
      method: "POST",
    });
  },

  runExperiments() {
    return requestJson("/api/lab/run-experiments", {
      method: "POST",
    });
  },

  getCsvDownloadUrl(filename) {
    return `/api/lab/download/${encodeURIComponent(filename)}`;
  },
};
