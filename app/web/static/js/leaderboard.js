/**
 * Gestión de la tabla de puntuaciones Top 10 persistida en localStorage del navegador.
 * Registra resultados de jugadores humanos (Victoria: +3 pts, Empate: +1 pt, Derrota: 0 pts).
 */

const STORAGE_KEY = "breakthrough_ai_leaderboard_v1";

export class LeaderboardManager {
  constructor(tbodyEl) {
    this.tbodyEl = tbodyEl;
    this.records = this.load();
  }

  load() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      const parsed = raw ? JSON.parse(raw) : {};
      return typeof parsed === "object" && parsed !== null ? parsed : {};
    } catch {
      return {};
    }
  }

  save() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(this.records));
    } catch {
      // Ignorar si localStorage está restringido
    }
  }

  ensurePlayer(name) {
    const clean = (name || "Jugador").trim().slice(0, 24) || "Jugador";
    if (!this.records[clean]) {
      this.records[clean] = { name: clean, wins: 0, draws: 0, losses: 0, points: 0 };
    }
    return this.records[clean];
  }

  recordMatch(snapshot) {
    const { status, players } = snapshot;
    if (!status.is_terminal) return;

    const px = players.X;
    const po = players.O;

    if (status.is_draw) {
      if (!px.is_ai) {
        const rec = this.ensurePlayer(px.name);
        rec.draws += 1;
        rec.points += 1;
      }
      if (!po.is_ai && po.name !== px.name) {
        const rec = this.ensurePlayer(po.name);
        rec.draws += 1;
        rec.points += 1;
      }
    } else {
      const winnerSlot = status.winner === "X" ? px : po;
      const loserSlot = status.winner === "X" ? po : px;

      if (!winnerSlot.is_ai) {
        const rec = this.ensurePlayer(winnerSlot.name);
        rec.wins += 1;
        rec.points += 3;
      }
      if (!loserSlot.is_ai) {
        const rec = this.ensurePlayer(loserSlot.name);
        rec.losses += 1;
      }
    }

    this.save();
    this.render();
  }

  getTop10() {
    return Object.values(this.records)
      .sort((a, b) => {
        if (b.points !== a.points) return b.points - a.points;
        if (b.wins !== a.wins) return b.wins - a.wins;
        return a.losses - b.losses;
      })
      .slice(0, 10);
  }

  clear() {
    this.records = {};
    this.save();
    this.render();
  }

  render() {
    const top = this.getTop10();
    if (top.length === 0) {
      this.tbodyEl.innerHTML =
        '<tr><td colspan="6" class="empty-cell">Sin partidas registradas aún.</td></tr>';
      return;
    }

    this.tbodyEl.innerHTML = top
      .map(
        (entry, idx) => `
        <tr>
          <td><strong>${idx + 1}</strong></td>
          <td title="${this.escapeHtml(entry.name)}">${this.escapeHtml(entry.name)}</td>
          <td>${entry.wins}</td>
          <td>${entry.draws}</td>
          <td>${entry.losses}</td>
          <td><strong>${entry.points}</strong></td>
        </tr>`
      )
      .join("");
  }

  escapeHtml(text) {
    return String(text)
      .replaceAll("&", "&amp;")
      .replaceAll("<", "&lt;")
      .replaceAll(">", "&gt;")
      .replaceAll('"', "&quot;");
  }
}
