// Every capture of screenshots/: the stills (stills.mjs) and the GIFs (animations.mjs), each with its dark twin. The
// screenshots test reads it to flag a file of screenshots/ that no script produces any more.
// A light shot and its dark twin, both in English.
const pair = (file, extra = {}) => [
  { file, theme: "light", ...extra },
  { file: `${file}-dark`, theme: "dark", ...extra },
];

export const FULL = 480;
export const MINI = 480;
const mini = { tag: "shop-hours-mini-card", config: {}, width: MINI };
const one = (state) => ({ state, only: "bakery" });
export const SHOTS = [
  // Three shops open out of five, the hours of the day.
  ...pair("card", { tag: "shop-hours-card", config: {} }),
  // The week of one, opened, and made the favourite.
  ...pair("card-week", { tag: "shop-hours-card", config: {}, clicks: ['[data-arg="binary_sensor.pharmacy"]', '[data-action="favourite"]'] }),
  // A public holiday the hours do not speak of.
  ...pair("card-unsure", { tag: "shop-hours-card", config: {}, hass: { state: "unsure" } }),
  // A single shop: its front, and its week under the day.
  ...pair("card-one", { tag: "shop-hours-card", config: {}, hass: one("ok") }),
  // Without the illustration.
  ...pair("card-classic", { tag: "shop-hours-card", config: { illustration: false } }),
  // The mini card: the street in its four states.
  ...pair("mini-card", mini),
  ...pair("mini-card-soon", { ...mini, hass: { state: "soon" } }),
  ...pair("mini-card-closed", { ...mini, hass: { state: "closed" } }),
  ...pair("mini-card-holiday", { ...mini, hass: { state: "holiday" } }),
  // No shop yet.
  ...pair("mini-card-empty", { ...mini, hass: { state: "none" } }),
  // And the front of a single shop.
  ...pair("mini-card-one", { ...mini, hass: one("ok") }),
  ...pair("mini-card-one-soon", { ...mini, hass: one("soon") }),
  ...pair("mini-card-one-closed", { ...mini, hass: one("closed") }),
  ...pair("mini-card-one-holiday", { ...mini, hass: one("holiday") }),
];

export const GIFS = [
  // The cloud drifts, the lamp of the shop that closes soon blinks.
  { name: "street", tag: "shop-hours-card", width: 480, banner: true, config: {} },
  // The sign of the door sways.
  { name: "shop", tag: "shop-hours-card", width: 480, banner: true, config: {}, hass: one("ok") },
];
