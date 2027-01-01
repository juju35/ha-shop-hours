// ---------------------------------------------------------------------------
// The header's scene: the street of the shops, a house for each, or the front of the only one. Shutters up or down, lights
// by night, as the shops are.
// ---------------------------------------------------------------------------
import { esc } from "./helpers.js";
import { HOUSE, house, picture, SHOP_W, shopFront } from "./scene-art.js";

// What never moves is an image; the texts, the cloud and the signs are drawn over it in a light inline SVG, without ids:
// several cards share a page safely. Every animation lasts a divisor of 6 s, so that a 6 s recording loops.
const SKY = { day: "linear-gradient(#9ad3f5, #f4ead6 80px)", night: "linear-gradient(#101b38, #45456d 80px)" };
const paving = (joint, a, b) => `linear-gradient(${joint}, ${joint}) 0 0 / 100% 1.5px no-repeat, repeating-linear-gradient(90deg, ${a} 0 13px, ${joint} 13px 14px, ${b} 14px 25px, ${joint} 25px 26px)`;
const PAVING = { day: paving("#a39480", "#cbbda7", "#d6cab6"), night: paving("#3b3e50", "#5a5d70", "#646779") };
export const sceneStyle = (night) => {
  const key = night ? "night" : "day";
  return `  .banner { background: ${SKY[key]}; }
  .strip { background: ${PAVING[key]}; }`;
};

// How many houses the street shows.
export const MAX_HOUSES = 4;
const SIGNS = { ok: "#2e7d32", warn: "#b25b00", na: "#b3261e" };
const DOTS = { ok: "#35b04a", warn: "#f59e0b", na: "#d0392f" };

// The pictures already drawn: a card is drawn again every minute, its houses seldom change.
const drawn = new Map();
const once = (key, draw) => {
  if (!drawn.has(key)) {
    if (drawn.size > 60) drawn.clear();
    drawn.set(key, draw());
  }
  return drawn.get(key);
};

const FONT = 'text-anchor="middle" font-family="Roboto,Arial,sans-serif" font-weight="700"';
// A text within a width: smaller when it is long, cut when it would be too small to be read.
const fitted = (x, y, text, width, size, fill, least = 5) => {
  let shown = String(text);
  const most = Math.floor(width / (least * 0.68));
  if (shown.length > most) shown = `${shown.slice(0, most - 1).trim()}…`;
  const s = Math.min(size, width / (shown.length * 0.68));
  return `<text x="${x}" y="${+(y + s * 0.36).toFixed(1)}" ${FONT} font-size="${s.toFixed(1)}" fill="${fill}">${esc(shown)}</text>`;
};

/** Behind: the hills, the stars, a cloud that drifts. */
export const skySvg = (night) => `<svg class="far" viewBox="0 0 300 80" preserveAspectRatio="none" aria-hidden="true" focusable="false"><path d="M0 66Q50 52 110 61T230 55T300 62V80H0Z" fill="${night ? "#26345a" : "#b9d6bf"}"/><path d="M0 74Q70 64 140 71T300 68V80H0Z" fill="${night ? "#1f2d4d" : "#98c48d"}"/></svg><svg class="cloud" viewBox="0 0 34 16" aria-hidden="true" focusable="false"><path d="M7 13q-7 0-7-6t7-5q2-4 9-2q7-1 10 3q7-1 7 5q0 5-6 5Z" fill="${night ? "#2c3a5e" : "#fff"}"/><path d="M2 10q9 3 15 0q7 3 15-1q-1 4-5 4H7q-4 0-5-3Z" fill="${night ? "#223050" : "#cfdde8"}"/></svg>${night ? '<svg class="stars" viewBox="0 0 240 40" aria-hidden="true" focusable="false"><path d="M14 9h.1M62 5h.1M104 12h.1M150 6h.1M196 10h.1M222 24h.1M176 30h.1" stroke="#fff" stroke-opacity=".8" stroke-width="1.7" stroke-linecap="round"/></svg>' : ""}`;

/** The street: a house for each of the first shops (`kind`, `level`, `sign`). */
export const streetSvg = (night, shops) => {
  const shown = shops.slice(0, MAX_HOUSES);
  const w = shown.length * HOUSE + 4;
  const key = `${night}|${shown.map((s) => `${s.kind}:${s.level}`).join()}`;
  const src = once(key, () => picture(w, night, shown.map((s, i) => house(i, s.kind, s.level, night)).join("")));
  const over = shown.map((s, i) => `${fitted(i * HOUSE + 31.5, 49.8, s.sign, 51, 7.4, "#fff")}<circle class="lamp ${s.level}" cx="${i * HOUSE + 51.2}" cy="63.5" r="3.5" fill="${DOTS[s.level]}" stroke="#fff"/>`).join("");
  return `<img class="art" src="${src}" width="${w}" height="80" alt="" draggable="false"><svg class="art" width="${w}" height="80" viewBox="0 0 ${w} 80" aria-hidden="true" focusable="false">${over}</svg>`;
};

/** The front of a shop: what it is over the window, the sign on its door, a notice on the shutter on a public holiday. */
export const shopSvg = (night, shop, { door, note }) => {
  const src = once(`${night}|${shop.kind}:${shop.level}|large`, () => picture(SHOP_W, night, shopFront(shop.kind, shop.level, night)));
  const c = SIGNS[shop.level];
  const sign = `<g class="sign"><path d="M133 49L149 42L165 49" fill="none" stroke="#5a4632" stroke-width=".9"/><circle cx="149" cy="42" r="1.2" fill="#d8b25a"/><rect x="129" y="49" width="40" height="13" rx="2" fill="${c}"/><rect x="130.2" y="50.2" width="37.6" height="10.6" rx="1.3" fill="none" stroke="#fff" stroke-opacity=".7" stroke-width=".6"/>${fitted(149, 55.5, door, 34, 8, "#fff", 4)}</g>`;
  const paper = note && shop.level === "na" ? `<g transform="rotate(-2 67 52)"><rect x="33" y="43" width="68" height="17" fill="#fffdf4" stroke="#b9ab8c" stroke-width=".6"/>${fitted(67, 51.5, note, 62, 8.4, "#b3261e")}</g>` : "";
  return `<img class="art" src="${src}" width="${SHOP_W}" height="80" alt="" draggable="false"><svg class="art" width="${SHOP_W}" height="80" viewBox="0 0 ${SHOP_W} 80" aria-hidden="true" focusable="false"><g class="name-board">${fitted(100, 16.8, shop.sign, 170, 9.6, night ? "#ffe2a0" : "#fff3da")}</g>${paper}${sign}</svg>`;
};
