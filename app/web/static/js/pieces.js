/**
 * Catálogo de estilos de piezas SVG (7 tipos) y paletas de colores (6 por jugador).
 * - Por defecto: Peones, Blancos (X) y Negros (O).
 * - Obligatorios: Peones + X y O (estilo 3 en raya) + 5 tipos extra.
 */

export const COLOR_PALETTES = {
  X: [
    { id: "white", label: "Blanco", fill: "#f8fafc", stroke: "#475569" },
    { id: "cobalt", label: "Azul Cobalto", fill: "#3b82f6", stroke: "#dbeafe" },
    { id: "crimson", label: "Rojo Carmesí", fill: "#ef4444", stroke: "#fee2e2" },
    { id: "emerald", label: "Verde Esmeralda", fill: "#10b981", stroke: "#d1fae5" },
    { id: "amber", label: "Ámbar Dorado", fill: "#f59e0b", stroke: "#fef3c7" },
    { id: "violet", label: "Violeta", fill: "#8b5cf6", stroke: "#ede9fe" },
  ],
  O: [
    { id: "black", label: "Negro", fill: "#111827", stroke: "#cbd5e1" },
    { id: "coral", label: "Rosa Coral", fill: "#f43f5e", stroke: "#ffe4e6" },
    { id: "cyan", label: "Cian", fill: "#06b6d4", stroke: "#cffafe" },
    { id: "orange", label: "Naranja", fill: "#f97316", stroke: "#ffedd5" },
    { id: "lime", label: "Lima", fill: "#84cc16", stroke: "#ecfccb" },
    { id: "fuchsia", label: "Fucsia", fill: "#d946ef", stroke: "#fae8ff" },
  ],
};

export const PIECE_STYLES = [
  { id: "pawns", label: "Peones (Clásico)" },
  { id: "xo", label: "X y O (Tres en raya)" },
  { id: "crowns", label: "Coronas" },
  { id: "shields", label: "Escudos" },
  { id: "stars", label: "Estrellas" },
  { id: "robots", label: "Robots IA" },
  { id: "diamonds", label: "Gemas / Diamantes" },
];

export function renderPieceSvg(player, styleId, colorObj) {
  const fill = colorObj.fill;
  const stroke = colorObj.stroke;

  switch (styleId) {
    case "xo":
      if (player === "X") {
        return `
          <svg class="piece-svg" viewBox="0 0 64 64" aria-label="Pieza X">
            <path d="M16 16 L48 48 M48 16 L16 48"
              stroke="${fill}" stroke-width="11" stroke-linecap="round" />
            <path d="M16 16 L48 48 M48 16 L16 48"
              stroke="${stroke}" stroke-width="2.2" stroke-linecap="round" opacity="0.55" />
          </svg>`;
      }
      return `
        <svg class="piece-svg" viewBox="0 0 64 64" aria-label="Pieza O">
          <circle cx="32" cy="32" r="19" fill="none" stroke="${fill}" stroke-width="10" />
          <circle cx="32" cy="32" r="19" fill="none" stroke="${stroke}" stroke-width="2" opacity="0.55" />
        </svg>`;

    case "crowns":
      return `
        <svg class="piece-svg" viewBox="0 0 64 64" aria-label="Corona ${player}">
          <path d="M10 46 L14 20 L25 32 L32 14 L39 32 L50 20 L54 46 Z"
            fill="${fill}" stroke="${stroke}" stroke-width="3" stroke-linejoin="round" />
          <rect x="12" y="48" width="40" height="6" rx="3" fill="${fill}" stroke="${stroke}" stroke-width="2.5" />
          <circle cx="32" cy="12" r="3" fill="${stroke}" />
        </svg>`;

    case "shields":
      return `
        <svg class="piece-svg" viewBox="0 0 64 64" aria-label="Escudo ${player}">
          <path d="M32 8 L52 16 V32 C52 45 43 53 32 58 C21 53 12 45 12 32 V16 Z"
            fill="${fill}" stroke="${stroke}" stroke-width="3.2" stroke-linejoin="round" />
          <text x="32" y="39" text-anchor="middle" font-size="20" font-weight="800" fill="${stroke}">${player}</text>
        </svg>`;

    case "stars":
      return `
        <svg class="piece-svg" viewBox="0 0 64 64" aria-label="Estrella ${player}">
          <polygon points="32,7 39,23 57,24 43,36 47,54 32,45 17,54 21,36 7,24 25,23"
            fill="${fill}" stroke="${stroke}" stroke-width="3" stroke-linejoin="round" />
        </svg>`;

    case "robots":
      return `
        <svg class="piece-svg" viewBox="0 0 64 64" aria-label="Robot ${player}">
          <line x1="32" y1="8" x2="32" y2="17" stroke="${stroke}" stroke-width="3" stroke-linecap="round" />
          <circle cx="32" cy="8" r="3.5" fill="${fill}" stroke="${stroke}" stroke-width="2" />
          <rect x="14" y="18" width="36" height="32" rx="8" fill="${fill}" stroke="${stroke}" stroke-width="3" />
          <circle cx="25" cy="31" r="4" fill="${stroke}" />
          <circle cx="39" cy="31" r="4" fill="${stroke}" />
          <rect x="23" y="40" width="18" height="4" rx="2" fill="${stroke}" />
        </svg>`;

    case "diamonds":
      return `
        <svg class="piece-svg" viewBox="0 0 64 64" aria-label="Diamante ${player}">
          <polygon points="32,7 55,27 32,57 9,27"
            fill="${fill}" stroke="${stroke}" stroke-width="3" stroke-linejoin="round" />
          <polyline points="16,27 32,16 48,27 32,48 16,27"
            fill="none" stroke="${stroke}" stroke-width="1.8" opacity="0.65" />
        </svg>`;

    case "pawns":
    default:
      return `
        <svg class="piece-svg" viewBox="0 0 64 64" aria-label="Peón ${player}">
          <circle cx="32" cy="18" r="10" fill="${fill}" stroke="${stroke}" stroke-width="3" />
          <path d="M23 30 H41 L38 44 H26 Z" fill="${fill}" stroke="${stroke}" stroke-width="3" stroke-linejoin="round" />
          <path d="M16 52 C16 46 21 44 26 44 H38 C43 44 48 46 48 52 V55 H16 Z"
            fill="${fill}" stroke="${stroke}" stroke-width="3" stroke-linejoin="round" />
        </svg>`;
  }
}
