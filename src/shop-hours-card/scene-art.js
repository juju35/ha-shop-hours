// ---------------------------------------------------------------------------
// The drawings of the header (scene.js): the goods in the windows, a house of the street with its shop, and a large shop
// front. By day and by night; the shutter follows the shop. They end up in an image of their own (see `picture`), so the
// ids of their patterns are seen by no other card.
// ---------------------------------------------------------------------------
const box = (x, y, w, h, fill, more = "") => `<rect x="${+x.toFixed(1)}" y="${+y.toFixed(1)}" width="${+w.toFixed(1)}" height="${+h.toFixed(1)}" fill="${fill}"${more ? ` ${more}` : ""}/>`;
const shape = (d, fill, more = "") => `<path d="${d}" fill="${fill}"${more ? ` ${more}` : ""}/>`;
const stroke = (d, color, w = 1, more = "") => `<path d="${d}" fill="none" stroke="${color}" stroke-width="${w}"${more ? ` ${more}` : ""}/>`;
const disc = (x, y, r, fill, more = "") => `<circle cx="${+x.toFixed(1)}" cy="${+y.toFixed(1)}" r="${r}" fill="${fill}"${more ? ` ${more}` : ""}/>`;
const at = (x, y, body) => `<g transform="translate(${+x.toFixed(1)} ${+y.toFixed(1)})">${body}</g>`;
// A colour under the light of the night.
const dusk = (hex) => `#${[1, 3, 5].map((i, c) => Math.round(Number.parseInt(hex.slice(i, i + 2), 16) * 0.5 + [16, 20, 40][c] * 0.5).toString(16).padStart(2, "0")).join("")}`;
const tone = (hex, night) => (night ? dusk(hex) : hex);

// ── The goods: each stands on y = 0, from x = 0, with the width it takes ──
const bread = { w: 15, art: shape("M0 0Q1-5 7-5T14 0Z", "#c98339") + stroke("M3.6-3.4l1.6 1.7M7-4.2l1.6 1.8M10-3.2l1.2 1.4", "#f2cf93", 0.9) };
const baguettes = { w: 15, art: [0, 4, 8].map((d) => shape(`M${d + 1} 0l2.2-13q1.6-1.6 2.4.3l-1.4 12.7Z`, d === 4 ? "#d99a4e" : "#c98339") + stroke(`M${d + 2.6}-4l1.8-1M${d + 3.2}-8l1.8-1`, "#f4d8a4", 0.7)).join("") + shape("M0-5H14L12.4 .5H1.6Z", "#8b5a30") + stroke("M.5-3H13.5", "#c08b57", 0.8) };
const cake = (c) => ({ w: 11, art: shape("M.5 0q0-7 4.5-7t4.5 7Z", c) + stroke("M1.2-2.6q2 1.6 3.8 0t3.8 0", "#fff8ea", 1) + disc(5, -7.2, 1.4, "#c0342f") });
const bottle = (c, h = 10) => ({ w: 6.5, art: shape(`M.5 0V${-h + 4}q0-1.5 1.5-2V${-h}h2v2q1.5.5 1.5 2V0Z`, c) + box(0.5, -h / 2, 5, 2.4, "#fff", 'opacity=".8"') });
const packet = (c, mark = "#fff") => ({ w: 8, art: box(0.5, -8, 6.5, 8, c, 'rx=".6"') + box(0.5, -5, 6.5, 2, mark, 'opacity=".85"') });
const remedy = { w: 9, art: box(0.5, -8.5, 8, 8.5, "#fff", 'stroke="#2f8a5b" stroke-width=".7"') + shape("M3.5-7h2v1.8h1.8v2H5.5v1.8h-2v-1.8H1.7v-2h1.8Z", "#2f9d63") };
const crate = (c) => ({ w: 15, art: [2.5, 7, 11.5].map((x) => disc(x, -5.6, 2.4, c) + stroke(`M${x}-7.8l.8-1.2`, "#4f7a34", 0.8)).join("") + disc(4.8, -7.4, 2.2, c) + disc(9.2, -7.4, 2.2, c) + box(0, -4.6, 14, 4.6, "#b07a45") + stroke("M0-2.4H14M4.7-4.6V0M9.4-4.6V0", "#8a5a30", 0.7) });
const ham = { w: 13, art: shape("M1-3.4q0-5 5.4-5t6 4.4q0 4-5.6 4T1-3.4Z", "#d97f78") + shape("M3.6-3.6q.4-2.8 3.4-2.8t3.2 2.4q-.2 2-3.2 2t-3.4-1.6Z", "#f3b9ae") + disc(6.8, -4, 1, "#fff6ea") };
const sausages = { w: 13, art: [0, 1, 2].map((i) => stroke(`M${1.5 + i * 4}-9q-1.6 4.4 0 8.4`, i % 2 ? "#a8433a" : "#8f332e", 2.8, 'stroke-linecap="round"')).join("") + stroke("M.5-10.4H11", "#8a8f96", 0.9) };
const glasses = { w: 15, art: [3.6, 10.4].map((x) => disc(x, -4, 2.8, "#cfe6f0", 'stroke="#2c3440" stroke-width="1.1"')).join("") + stroke("M6.4-4.4h1.2M.8-4.6L0-6.4M13.2-4.6L14-6.4", "#2c3440", 1.1) };
const dish = { w: 16, art: shape("M1.5-1.8q0-7 6-7t6 7Z", "#d7dde2") + disc(7.5, -9.4, 1, "#aab3bb") + box(0, -1.8, 15, 1.6, "#f4f6f7", 'rx=".8"') + stroke("M4-5.4q1-1.8 3-2", "#fff", 0.9) };
const cup = (c) => ({ w: 11, art: shape("M1-6H8V-3q0 3-3.5 3T1-3Z", c) + stroke("M8-5q2.4-.4 2.2 1.4T7.6-1.9", c, 1.1) + stroke("M3.4-7.4q-1-1.4 0-2.6M5.8-7.4q-1-1.4 0-2.6", "#fff", 0.8, 'opacity=".8"') });
const mirror = { w: 12, art: `${box(4.4, -2, 2.2, 2, "#8a6a4a")}<ellipse cx="5.5" cy="-7" rx="4.6" ry="5.4" fill="#dff1f8" stroke="#b98a4e" stroke-width="1.3"/>${stroke("M3.4-6.4l3-3.4", "#fff", 1)}` };
const shirt = (c) => ({ w: 14, art: shape("M4-11L0-8.4L1.8-5.6L3.4-6.4V0h6.2v-6.4l1.6.8L13-8.4L9-11Q6.5-9 4-11Z", c) + stroke("M6.5-9.4V-1", "#fff", 0.6, 'opacity=".6"') });
const shoe = (c) => ({ w: 13, art: shape("M.5 0V-4.6l3.4-.4q1.6 2.6 5 2.8 3 .4 3 2.2Z", c) + stroke("M.5 0H12", "#fff", 1) });
const books = { w: 15, art: [["#c0453a", 10], ["#2f6fb0", 8.6], ["#e0a92e", 10.6], ["#4f8f6a", 9], ["#7a4f8f", 10]].map(([c, h], i) => box(i * 2.9, -h, 2.6, h, c) + box(i * 2.9, -h + 1.6, 2.6, 0.8, "#fff", 'opacity=".65"')).join("") };
const plant = (c) => ({ w: 12, art: stroke("M5.5-4Q5-8 2.6-9.4M5.5-4V-10M5.5-4Q6-8 8.6-9.4", "#4f8a3a", 1) + [[2.4, -10], [5.5, -11.6], [8.8, -10]].map(([x, y]) => disc(x, y, 2, c) + disc(x, y, 0.7, "#ffe28a")).join("") + shape("M2-4.6h7L8 0H3Z", "#c0694a") });
const paint = (c) => ({ w: 10, art: box(0.5, -8, 8, 8, "#c9d0d6", 'rx=".8"') + box(0.5, -5.8, 8, 3.8, c) + stroke("M1-8q3.5-4 7 0", "#7b858e", 0.8) });
const hammer = { w: 10, art: stroke("M5 0V-9", "#a8733f", 1.8) + shape("M1-11.4H7.4L9-9.4V-8.4H1Z", "#5d6a75") };
const parcel = { w: 14, art: box(0.5, -9, 12, 9, "#c08b57") + box(5.2, -9, 2.6, 9, "#e3c391") + box(1.6, -3.4, 2.8, 2, "#fff") };
const letter = { w: 13, art: box(0.5, -7.4, 11, 7.4, "#fffdf4", 'stroke="#b9ab8c" stroke-width=".6"') + stroke("M.7-7.2L6-3.2L11.3-7.2", "#c99a1e", 0.9) };
const notice = (c) => ({ w: 15, art: box(0.5, -11, 13, 11, "#fffdf6", 'stroke="#c6ccd2" stroke-width=".6"') + box(0.5, -11, 13, 3.4, c) + stroke("M2.4-5.4h9M2.4-3.2h6", "#9aa4ad", 0.9) });
const coins = { w: 13, art: [0, 1, 2, 3].map((i) => box(1, -2.4 - i * 2, 5, 1.8, i % 2 ? "#e9bd45" : "#d9a62c", 'rx=".8"')).join("") + [0, 1].map((i) => box(7, -2.4 - i * 2, 5, 1.8, i ? "#e9bd45" : "#d9a62c", 'rx=".8"')).join("") };
const bin = (c) => ({ w: 11, art: shape("M1-9h8L8.2 0H1.8Z", c) + box(0.2, -10.6, 9.6, 2, c, 'rx=".8"') + box(0.2, -10.6, 9.6, 0.7, "#fff", 'opacity=".4"') + stroke("M3.4-4.8L5-7L6.6-4.8ZM5-7V-3", "#fff", 0.8) });
const gift = (c) => ({ w: 12, art: box(0.5, -8, 10, 8, c) + box(4.5, -8, 2, 8, "#ffe9b8") + stroke("M5.5-8q-4-3.6-3.6-.4M5.5-8q4-3.6 3.6-.4", "#ffe9b8", 1.1) });

// For each kind: the colour of the front, and what is on its two shelves.
export const FRONTS = {
  bakery: { c: "#8c2f45", goods: [[bread, bread, baguettes, baguettes, bread], [cake("#e8b86a"), cake("#7a4526"), cake("#e58aa0"), bread, cake("#e8b86a"), bread]] },
  supermarket: { c: "#2f6fb0", goods: [[packet("#e2483d"), packet("#f2a03d"), bottle("#4f9a6a", 11), bottle("#3a78b8", 11), packet("#7a4f8f"), packet("#e2483d")], [crate("#e2483d"), crate("#f2a03d"), crate("#6db84a")]] },
  greengrocer: { c: "#4d7f35", goods: [[crate("#e2483d"), crate("#f4cf4a"), crate("#6db84a")], [crate("#f2a03d"), crate("#8e3b6e"), crate("#e2483d")]] },
  butcher: { c: "#a33a34", goods: [[sausages, sausages, ham, sausages], [ham, ham, sausages, ham]] },
  pharmacy: { c: "#2f8a5b", goods: [[bottle("#7cc7a0"), bottle("#f3d36b", 8), remedy, bottle("#e88f9c"), bottle("#8fb9e8", 9), remedy], [remedy, packet("#8fb9e8"), bottle("#7cc7a0"), remedy, packet("#f3d36b"), remedy]] },
  health: { c: "#2a7f93", goods: [[glasses, remedy, glasses, glasses], [notice("#2a7f93"), glasses, remedy, notice("#2a7f93")]] },
  restaurant: { c: "#7a3b2a", goods: [[bottle("#5a2438", 11), bottle("#3f6b3f", 11), dish, bottle("#5a2438", 11), dish], [dish, dish, cup("#f4f6f7"), dish]] },
  cafe: { c: "#6d4a2c", goods: [[cup("#f4f6f7"), cup("#d0496a"), cake("#7a4526"), cup("#4b8a8c"), cup("#f4f6f7")], [cup("#e0a92e"), cake("#e8b86a"), cup("#f4f6f7"), cup("#d0496a"), cake("#e58aa0")]] },
  hairdresser: { c: "#7a4f8f", goods: [[bottle("#e58aa0", 11), bottle("#8fb9e8"), mirror, bottle("#f3d36b", 11), mirror], [mirror, bottle("#7cc7a0", 11), bottle("#e58aa0"), mirror, bottle("#8fb9e8", 11)]] },
  clothes: { c: "#3d4f7a", goods: [[shirt("#d0496a"), shirt("#3a78b8"), shirt("#e0a92e"), shirt("#4f8f6a")], [shoe("#6d4a2c"), shirt("#7a4f8f"), shoe("#2c3440"), shoe("#c0453a")]] },
  books: { c: "#35606b", goods: [[books, books, books, books], [books, notice("#c0453a"), books, notice("#35606b")]] },
  florist: { c: "#57803c", goods: [[plant("#e8537a"), plant("#f2a03d"), plant("#8e5fb0"), plant("#e8537a"), plant("#fff")], [plant("#f4cf4a"), plant("#e8537a"), plant("#fff"), plant("#f2a03d"), plant("#8e5fb0")]] },
  hardware: { c: "#b0561f", goods: [[hammer, paint("#3a78b8"), paint("#e2483d"), hammer, paint("#6db84a")], [paint("#f4cf4a"), paint("#7a4f8f"), hammer, paint("#e2483d"), hammer]] },
  post: { c: "#a87c10", goods: [[letter, letter, parcel, letter], [parcel, letter, parcel, parcel]] },
  bank: { c: "#2b4a78", goods: [[notice("#2b4a78"), coins, notice("#4f8f6a")], [coins, notice("#c99a1e"), coins, coins]] },
  recycling: { c: "#3f7a58", goods: [[bin("#3a78b8"), bin("#e0a92e"), bin("#4f9a6a"), bin("#c0453a")], [bin("#4f9a6a"), bin("#3a78b8"), bin("#e0a92e"), bin("#6d4a2c")]] },
  office: { c: "#5b6472", goods: [[notice("#3a5f9a"), notice("#c0453a"), notice("#3a5f9a")], [notice("#5b6472"), books, notice("#3a5f9a")]] },
  other: { c: "#5a5f9a", goods: [[gift("#d0496a"), plant("#f2a03d"), gift("#3a78b8"), gift("#4f8f6a")], [gift("#e0a92e"), gift("#7a4f8f"), plant("#e8537a"), gift("#d0496a")]] },
};
// One shelf, as far as it goes.
const shelf = (goods, x, y, w, k = 1) => {
  let out = "";
  let left = w / k;
  let along = 0;
  for (let i = 0; i < 12; i++) {
    const { w: wide, art } = goods[i % goods.length];
    if (wide > left + 1) break;
    out += at(along, 0, art);
    along += wide;
    left -= wide;
  }
  return `<g transform="translate(${+(x + (w - along * k) / 2).toFixed(1)} ${y}) scale(${k})">${out}</g>`;
};

const defs = (n) => `<defs>
<linearGradient id="lit" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="${n ? "#ffd98a" : "#dff1f8"}"/><stop offset="1" stop-color="${n ? "#f2ab4c" : "#9fc8da"}"/></linearGradient>
<linearGradient id="dark" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="${n ? "#26304c" : "#7d97a5"}"/><stop offset="1" stop-color="${n ? "#182038" : "#566f7e"}"/></linearGradient>
<pattern id="brick" width="12" height="7" patternUnits="userSpaceOnUse"><path d="M0 .4H12M0 3.9H12M3 .4V3.9M9 3.9V7.4" stroke="#000" stroke-opacity=".17" stroke-width=".7"/><path d="M0 1.1H12M0 4.6H12" stroke="#fff" stroke-opacity=".13" stroke-width=".5"/></pattern>
<pattern id="tile" width="5" height="3.6" patternUnits="userSpaceOnUse"><path d="M0 3.3q2.5 1.7 5 0M0 .2V3M5 .2V3" stroke="#000" stroke-opacity=".28" stroke-width=".7" fill="none"/></pattern>
<pattern id="slat" width="6" height="3.6" patternUnits="userSpaceOnUse"><rect width="6" height="3.6" fill="${n ? "#5b657b" : "#aab4be"}"/><path d="M0 .5H6" stroke="#fff" stroke-opacity="${n ? 0.18 : 0.6}" stroke-width=".8"/><path d="M0 3.2H6" stroke="#000" stroke-opacity=".32" stroke-width=".8"/></pattern>
<pattern id="wood" width="9" height="80" patternUnits="userSpaceOnUse"><path d="M.5 0V80" stroke="#000" stroke-opacity=".25" stroke-width=".9"/><path d="M1.5 0V80" stroke="#fff" stroke-opacity=".12" stroke-width=".6"/><path d="M5 0q1.5 20 0 40t0 40" stroke="#000" stroke-opacity=".08" stroke-width=".7" fill="none"/></pattern></defs>`;
/** A drawing as the address of an image. */
export const picture = (w, night, body) => {
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="80" viewBox="0 0 ${w} 80">${defs(night)}${body}</svg>`;
  return `data:image/svg+xml,${svg.replace(/\n/g, "").replace(/"/g, "'").replace(/[%#<>]/g, encodeURIComponent)}`;
};

const shutter = (x, y, w, h) => (h <= 0 ? "" : box(x, y, w, h, "url(#slat)") + box(x, y + h - 2.4, w, 2.6, "#6a7480") + box(x + w / 2 - 4, y + h - 1.8, 8, 1.4, "#3b444e", 'rx=".7"'));
// How far the shutter is down: up while it is open, begun when it closes soon.
const DOWN = { ok: 0, warn: 0.38, na: 1 };

// ── A house of the street and its shop, 59 wide ──
export const HOUSE = 60;
const HOUSES = [
  { top: 24, wall: "#eef0e4", roof: "#6f8290", shutters: "#4f8f6a", lit: 1 },
  { top: 20, wall: "#f0d3ae", roof: "#b8553c", shutters: "#5d8a9c", lit: 0, brick: true },
  { top: 26, wall: "#d8e2ea", roof: "#8d5a48", shutters: "#d0784c", lit: 1 },
  { top: 22, wall: "#f4e7c6", roof: "#5f7180", shutters: "#8a7a5c", lit: 0 },
];
export const house = (i, kind, level, n) => {
  const o = HOUSES[i % HOUSES.length];
  const front = FRONTS[kind];
  const x = i * HOUSE + 2;
  const w = HOUSE - 1;
  const { top } = o;
  const glass = level === "na" ? "url(#dark)" : "url(#lit)";
  const c = tone(front.c, n);
  const roof = `M${x - 2} ${top}L${x + 5} ${top - 13}H${x + w - 5}L${x + w + 2} ${top}Z`;
  let s = box(x, top, w, 80 - top, tone(o.wall, n)) + (o.brick ? box(x, top, w, 80 - top, "url(#brick)") : "");
  s += shape(roof, tone(o.roof, n)) + shape(roof, "url(#tile)") + box(x - 2, top - 0.6, w + 4, 2, n ? "#3d4358" : "#fff6e6");
  s += box(x + w - 15, top - 19, 6, 10, tone("#b06a50", n)) + box(x + w - 16, top - 20, 8, 2, "#6b5147");
  for (const k of [0, 1]) {
    const a = x + 8 + k * (w - 28);
    s += box(a, top + 5, 12, 11, n ? (k === o.lit ? "#ffcf73" : "#25304e") : "#8dbdd4", 'stroke="#fff" stroke-width="1"') + stroke(`M${a + 6} ${top + 5}v11M${a} ${top + 10}h12`, "#fff", 0.7);
    s += box(a - 4, top + 4.5, 3.2, 12, tone(o.shutters, n)) + box(a + 12.8, top + 4.5, 3.2, 12, tone(o.shutters, n));
  }
  s += box(x + 2, 45, w - 4, 35, c) + box(x + 2, 45, w - 4, 9.5, "#000", 'opacity=".16"') + box(x + 2, 45, w - 4, 0.9, "#fff", 'opacity=".3"');
  s += box(x + 5, 57, w - 23, 19, glass, 'stroke="#fff" stroke-opacity=".75" stroke-width=".9"');
  if (level !== "na") s += shelf(front.goods[1], x + 6, 75.6, w - 25, 0.95);
  s += shutter(x + 4.6, 56.5, w - 22.2, 20 * DOWN[level]);
  s += box(x + w - 15, 56, 10.5, 24, n ? "#1f2336" : "#3a4652") + box(x + w - 13.3, 58, 7, 14, glass);
  if (level === "na") s += shutter(x + w - 15, 56, 10.5, 24);
  return s;
};

// ── A large shop front, 218 wide: the first floor, the sign, the window, the door, a tree in its pot ──
export const SHOP_W = 218;
const awning = (x, y, w, h, c, n) => {
  const m = Math.round(w / 8);
  const q = w / m;
  let s = "";
  for (let i = 0; i < m; i++) {
    const a = x + i * q;
    s += shape(`M${(a + 3 - (i * 6) / m).toFixed(1)} ${y}h${(q - 6 / m).toFixed(1)}L${(a + q).toFixed(1)} ${y + h}v3q${(-q / 2).toFixed(1)} 4.6 ${(-q).toFixed(1)} 0v-3Z`, i % 2 ? (n ? "#c9c3ba" : "#fffaf1") : c);
  }
  return s + box(x + 3, y, w - 6, 2.2, "#fff", 'opacity=".25"') + box(x, y + h + 3, w, 3.5, "#000", 'opacity=".13"');
};
const pot = (x, n) => {
  let s = shape(`M${x - 8} 66h16l-2.4 14h-11.2Z`, n ? "#6e4030" : "#c0694a") + box(x - 9, 64, 18, 3.4, n ? "#7d4a38" : "#d47d5c") + stroke(`M${x} 64V46`, n ? "#3a2c24" : "#7a5636", 2) + disc(x, 39, 11, n ? "#24472f" : "#4c8f3c");
  for (const [a, b] of [[-6, -4], [-1, -8], [5, -5], [-7, 3], [0, 0], [6, 2], [-3, 7], [4, 7]]) s += shape(`M${x + a - 2.4} ${39 + b}q2.4-3.4 4.8 0q-2.4 2.6-4.8 0`, n ? "#3b6a43" : "#7cc058");
  return s;
};
export const shopFront = (kind, level, n) => {
  const front = FRONTS[kind];
  const glass = level === "na" ? "url(#dark)" : "url(#lit)";
  const c = tone(front.c, n);
  const cream = n ? "#cfc6b6" : "#f4e6cf";
  let s = box(0, 0, 218, 80, n ? "#6f5f63" : "#ecd9bd") + box(0, 0, 218, 80, "url(#brick)");
  for (let y = 0; y < 80; y += 10) s += box(0, y, (y / 10) % 2 ? 9 : 6, 9.2, n ? "#837479" : "#f8ecd6", 'stroke="#000" stroke-opacity=".15" stroke-width=".5"');
  for (const x of [38, 142]) {
    s += box(x, 0, 26, 6, n ? "#f6c566" : "#8fc0d6") + box(x - 11, 0, 10, 7, tone("#4b8a8c", n)) + box(x + 27, 0, 10, 7, tone("#4b8a8c", n)) + box(x - 3, 6, 32, 2.2, n ? "#948689" : "#fff6e6");
    for (let i = 0; i < 5; i++) s += disc(x + 2 + i * 5.4, 5.2 - (i % 2), 2.1, i % 2 ? "#e8537a" : "#f2a03d");
  }
  s += box(10, 11, 180, 69, c) + box(10, 11, 180, 69, "url(#wood)") + box(8, 10, 184, 13.5, c, 'rx="1"') + box(8, 10, 184, 13.5, "#fff", 'opacity=".1" rx="1"') + box(8, 10, 184, 1.2, "#fff", 'opacity=".35"');
  s += box(18, 33, 98, 36, cream) + box(20, 35, 94, 32, glass);
  if (level !== "na") s += box(20, 49.5, 94, 1.6, "#9c6b3e") + box(20, 65, 94, 2, "#9c6b3e") + shelf(front.goods[0], 21, 49.5, 92) + shelf(front.goods[1], 21, 65, 92);
  s += shape("M24 67L42 35H50L32 67Z", "#fff", 'opacity=".2"') + stroke("M67 35V67", cream, 2) + shutter(19, 34, 96, 34 * DOWN[level]);
  s += box(16, 69, 102, 3, cream) + [20, 52, 84].map((x) => box(x, 73.5, 28, 5, "none", 'stroke="#fff" stroke-opacity=".3" stroke-width=".8"')).join("");
  s += box(126, 31, 46, 49, cream) + box(129, 34, 40, 46, c) + box(129, 34, 40, 46, "#000", 'opacity=".2"') + box(133, 37, 32, 30, glass) + shape("M136 67L152 37H157L141 67Z", "#fff", 'opacity=".2"');
  s += box(133, 70, 32, 7, "none", 'stroke="#fff" stroke-opacity=".28" stroke-width=".8"') + box(166, 55, 1.8, 9, "#e0b85c", 'rx=".9"');
  s += awning(12, 23.5, 110, 9, c, n) + awning(123, 23.5, 52, 6.5, c, n) + box(124, 78, 50, 2.4, n ? "#7b7f92" : "#b8aa94") + pot(202, n);
  return s + stroke("M181 30h7M184 30v3", "#2d3540", 1.4) + shape("M180.5 33h7l-1.2 8h-4.6Z", n ? "#ffe39a" : "#f8f2dc", 'stroke="#2d3540" stroke-width=".9"');
};
