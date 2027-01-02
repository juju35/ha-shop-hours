// ---------------------------------------------------------------------------
// From the entities of the integration to what the cards show: the shops, how they are now, the hours of a day
// ---------------------------------------------------------------------------
import { unavailableState } from "./helpers.js";

export const KINDS = ["bakery", "supermarket", "greengrocer", "butcher", "pharmacy", "health", "restaurant", "cafe", "hairdresser", "clothes", "books", "florist", "hardware", "post", "bank", "recycling", "office", "other"];

// "09:30" in minutes; past midnight the hours go on ("26:00").
export const minutesOf = (clock) => {
  const [h, m] = String(clock).split(":").map(Number);
  return h * 60 + m;
};

// The entities of the shops: the ones of the options in their order, else all those of the integration.
export const shopIds = (hass, config) => {
  const wanted = [config?.shops ?? []].flat().filter((id) => typeof id === "string");
  if (wanted.length) return wanted.filter((id) => hass?.states?.[id]);
  return Object.values(hass?.entities || {})
    .filter((e) => e.platform === "shop_hours" && e.entity_id.startsWith("binary_sensor.") && !e.hidden && hass.states?.[e.entity_id])
    .map((e) => e.entity_id);
};

// A latitude and a longitude, or null.
const placeOf = (position) => (Array.isArray(position) && position.length === 2 && position.every(Number.isFinite) ? position : null);

/** The way to a shop, from where one is. Nothing when its place is not known. */
export const routeTo = (shop) => (shop.place ? `https://www.google.com/maps/dir/?api=1&destination=${shop.place.join(",")}` : "");

/** A shop as it is now. `level`: ok (open), warn (it closes or opens soon), na (closed). */
export const shopOf = (hass, id, now) => {
  const state = hass.states[id];
  const { attributes: a } = state;
  const device = hass.devices?.[hass.entities?.[id]?.device_id];
  const gone = unavailableState(state);
  const open = state.state === "on";
  const change = a.next_change ? Date.parse(a.next_change) : null;
  const soon = !gone && change !== null && change - now <= (a.notice ?? 30) * 60000;
  const week = (Array.isArray(a.week) ? a.week : []).map((d) => ({ ...d, spans: (d.hours ?? []).map((span) => span.map(minutesOf)) }));
  return {
    id, gone, open, change, soon, week,
    name: device?.name_by_user || device?.name || a.friendly_name || id,
    kind: KINDS.includes(a.kind) ? a.kind : "other",
    metres: Number.isFinite(a.distance) ? a.distance : null,
    place: placeOf(a.position),
    phone: typeof a.phone === "string" ? a.phone : "",
    level: gone ? "na" : open ? (soon ? "warn" : "ok") : "na",
  };
};

/** What to dial for a number as it is written: "+33 (0)2 99 …, ext. 5" is "+33299…". Nothing when it holds none. */
export const dialled = (phone) => {
  const written = String(phone ?? "").trim().match(/^\+?[\d\s()./-]+/)?.[0] ?? "";
  const digits = (written.startsWith("+") ? written.replace("(0)", "") : written).replace(/\D/g, "");
  return digits.length > 1 ? (written.startsWith("+") ? "+" : "") + digits : "";
};

// Open ones first, the first to close on top; then the closed ones, the first to open on top.
export const inOrder = (shops) => {
  const last = (s) => s.change ?? Number.MAX_SAFE_INTEGER;
  return [...shops].sort((a, b) => a.gone - b.gone || b.open - a.open || last(a) - last(b) || a.name.localeCompare(b.name));
};

// The hours the bars go through: from 6 to 22, further when a shop opens earlier or closes later.
export const axisOf = (shops) => {
  const all = shops.flatMap((s) => s.week[0]?.spans ?? []);
  const from = Math.min(6, ...all.map(([a]) => Math.floor(a / 60)));
  const to = Math.max(22, ...all.map(([, b]) => Math.ceil(b / 60)));
  return { from: from * 60, to: Math.min(to, 30) * 60 };
};
