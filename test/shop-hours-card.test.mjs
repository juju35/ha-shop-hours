import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { mockHass, NOW } from "../scripts/screenshots/mock.mjs";
import { load } from "./load.mjs";

const mc = load(["axisOf", "dialled", "inOrder", "minutesOf", "shopIds", "shopOf", "KINDS", "FRONTS", "STRINGS", "ICONS", "sceneStyle", "skySvg", "streetSvg", "shopSvg", "routeTo", "favouriteOf", "setFavourite", "ShopHoursCard", "ShopHoursMiniCard", "ShopHoursCardEditor", "ShopHoursMiniCardEditor"]);
const plain = (x) => JSON.parse(JSON.stringify(x));

const card = (Cls, config = {}, hass = mockHass(), now = NOW) => {
  const el = new Cls();
  el._now = () => now;
  el._config = { type: "custom:x", ...config };
  el._hass = hass;
  el._update = () => el._collect();
  el._collect();
  return el;
};
const text = (html) => html.replace(/<style>[\s\S]*?<\/style>/g, "").replace(/<svg[\s\S]*?<\/svg>/g, "").replace(/<[^>]+>/g, " ").replaceAll("&#39;", "'").replace(/\s+/g, " ");
const said = (el) => text(el._render());
const click = (el, action, arg = "") => el._click({ composedPath: () => [{ dataset: { action, arg } }], detail: 1 });
const has = (all, parts) => {
  for (const s of parts) assert.ok(all.includes(s), `${s} in ${all}`);
};
// Chromium and Node do not write the space before AM and PM the same way
const spaced = (s) => s.replace(/[\u202f\u00a0]/g, " ");

test("the shops: found by themselves, or those of the options in their order", () => {
  const hass = mockHass();
  assert.deepEqual(plain(mc.shopIds(hass, {})).sort(), ["bakery", "market", "pharmacy", "post", "recycling"].map((k) => `binary_sensor.${k}`));
  const shops = ["binary_sensor.post", "binary_sensor.gone", "binary_sensor.bakery"];
  assert.deepEqual(plain(mc.shopIds(hass, { shops })), ["binary_sensor.post", "binary_sensor.bakery"]);
  assert.deepEqual(plain(card(mc.ShopHoursCard, { shops }, hass)._data.shops.map((s) => s.name)), ["Post office", "Market Bakery"]);
  hass.entities["binary_sensor.post"].hidden = true;
  assert.equal(mc.shopIds(hass, {}).length, 4);
});

test("the open ones first, the first to close on top", () => {
  assert.deepEqual(plain(card(mc.ShopHoursCard)._data.shops.map((s) => `${s.kind}:${s.level}`)), ["pharmacy:warn", "bakery:ok", "supermarket:ok", "post:na", "recycling:na"]);
});

test("the hours of the bars: from 6 to 22, further when needed", () => {
  const axis = (state) => plain(mc.axisOf(card(mc.ShopHoursCard, {}, mockHass({ state }))._data.shops));
  assert.deepEqual(axis("ok"), { from: 360, to: 1320 });
  assert.deepEqual(axis("night"), { from: 360, to: 1560 });
  assert.deepEqual(axis("always"), { from: 0, to: 1440 });
  assert.deepEqual(plain(mc.axisOf([{ week: [] }])), { from: 360, to: 1320 });
  assert.equal(mc.minutesOf("26:05"), 1565);
});

test("the full card: what is open, until when, the unusual day to come", () => {
  const all = spaced(said(card(mc.ShopHoursCard)));
  has(all, ["Shops", "3 open", "Central Pharmacy 350 m", "Closes in 25 min", "1.2 km", "Closes in 55 min", "Closes at 8:30 PM", "Opens Mon 9:00 AM", "6:35 PM", "Central Pharmacy · Tuesday, Jan 12 · Closed"]);
  assert.equal((card(mc.ShopHoursCard)._render().match(/class="tile shop/g) || []).length, 5);
  has(spaced(said(card(mc.ShopHoursCard, {}, mockHass({ language: "fr", clock: "24" })))), ["Commerces", "3 ouverts", "Ferme dans 25 min", "Ferme à 20:30", "Ouvre lun. 9:00"]);
});

test("the bar lit is the one under way", () => {
  const html = card(mc.ShopHoursCard)._render();
  assert.equal((html.match(/<b class="on"/g) || []).length, 3);
  // 14:00 to 19:00, from 6 to 22
  assert.match(html, /<b class="on" style="left:50\.00%;width:31\.25%">/);
  assert.match(html, /<i style="left:78\.65%">/);
});

test("the header says what matters", () => {
  const pill = (state, more) => {
    const el = card(mc.ShopHoursMiniCard, {}, mockHass({ state, ...more }));
    return [el._pillText(), el._level(), spaced(el._statsText().join(" · "))];
  };
  assert.deepEqual(pill("ok"), ["3 open", "ok", "Central Pharmacy · Closes in 25 min"]);
  assert.deepEqual(pill("soon"), ["Closing soon", "warn", "Central Pharmacy · Closes in 10 min"]);
  assert.deepEqual(pill("closed"), ["All closed", "na", "Market Bakery · Opens Sun 7:00 AM"]);
  assert.deepEqual(pill("holiday"), ["Public holiday", "alert", "Central Pharmacy · Opens Mon 9:00 AM"]);
  assert.deepEqual(pill("off"), ["Offline", "na", ""]);
  const only = "bakery";
  assert.deepEqual(pill("ok", { only }), ["Open", "ok", "Closes in 55 min"]);
  assert.deepEqual(pill("closed", { only }), ["Closed", "na", "Opens Sun 7:00 AM"]);
  assert.deepEqual(pill("always"), ["Open", "ok", "Open 24 hours"]);
});

test("a shop opens soon, closes after midnight, or is not seen opening", () => {
  const early = card(mc.ShopHoursCard, {}, mockHass({ state: "closed", only: "bakery" }), Date.parse("2027-01-10T06:45:00+01:00"));
  assert.equal(early._pillText(), "Opening soon");
  has(said(early), ["Opens in 15 min"]);
  has(spaced(said(card(mc.ShopHoursCard, {}, mockHass({ state: "night" })))), ["Closes at 2:00 AM"]);
  const hass = mockHass({ state: "closed", only: "bakery" });
  hass.states["binary_sensor.bakery"].attributes.next_change = null;
  has(said(card(mc.ShopHoursCard, {}, hass)), ["No opening in sight"]);
});

test("a shop opened: its week, the days told apart", () => {
  const el = card(mc.ShopHoursCard);
  click(el, "more", "binary_sensor.pharmacy");
  const popup = spaced(text(el._detailHtml()));
  has(popup, ["Central Pharmacy", "350 m · Pharmacy", "Today", "9:00 AM–12:30 PM", "2:00 PM–7:00 PM", "Sunday Closed", "Tuesday, Jan 12", "Exceptional hours"]);
  assert.equal((el._detailHtml().match(/class="wd/g) || []).length, 7);
  click(el, "close");
  assert.equal(el._detail, null);
});

test("the phone number of a shop is called at a tap", () => {
  const written = { "+33 2 99 00 00 01": "+33299000001", "+33 (0)2 99 00 00 01": "+33299000001", "02.99.00.00.01": "0299000001", "+1 202-555-0143 ext. 5": "+12025550143", "": "", "ask inside": "", 'x"><b>': "" };
  for (const [phone, number] of Object.entries(written)) assert.equal(mc.dialled(phone), number, phone);
  const el = card(mc.ShopHoursCard);
  const link = /<a class="tile act s-info" href="tel:\+12025550143">/;
  assert.doesNotMatch(el._render(), /tel:/);
  click(el, "more", "binary_sensor.pharmacy");
  assert.match(el._detailHtml(), link);
  has(text(el._detailHtml()), ["+1 202-555-0143"]);
  click(el, "close");
  click(el, "more", "binary_sensor.market");
  assert.doesNotMatch(el._detailHtml(), /tel:/);
  assert.match(card(mc.ShopHoursCard, {}, mockHass({ only: "pharmacy" }))._render(), link);
});

test("the way to a shop, when its place is known", () => {
  const way = /href="https:\/\/www\.google\.com\/maps\/dir\/\?api=1&amp;destination=47\.515345,1\.543219" target="_blank" rel="noopener noreferrer"/;
  const el = card(mc.ShopHoursCard);
  click(el, "more", "binary_sensor.pharmacy");
  assert.match(el._detailHtml(), way);
  click(el, "close");
  click(el, "more", "binary_sensor.post");
  assert.doesNotMatch(el._detailHtml(), /maps/);
  for (const position of [undefined, null, [1], ["1", "2"], 'x"']) {
    const hass = mockHass({ only: "pharmacy" });
    hass.states["binary_sensor.pharmacy"].attributes.position = position;
    assert.equal(mc.routeTo(mc.shopOf(hass, "binary_sensor.pharmacy", NOW)), "");
  }
  const alone = card(mc.ShopHoursCard, {}, mockHass({ only: "pharmacy" }))._render();
  assert.match(alone, way);
  assert.doesNotMatch(alone, /data-action="favourite"/);
});

test("the favourite comes first, on every card of the same shops", () => {
  const first = (el) => {
    el._collect();
    return el._data.shops[0].kind;
  };
  const [full, mini] = [card(mc.ShopHoursCard), card(mc.ShopHoursMiniCard)];
  const other = card(mc.ShopHoursCard, { shops: ["binary_sensor.bakery", "binary_sensor.post"] });
  click(full, "more", "binary_sensor.post");
  assert.match(full._detailHtml(), /aria-pressed="false"/);
  click(full, "favourite", "binary_sensor.post");
  assert.match(full._detailHtml(), /aria-pressed="true"/);
  assert.deepEqual([full, mini, other].map(first), ["post", "post", "bakery"]);
  assert.equal((full._body().match(/class="icon fav"/g) || []).length, 1);
  // The header goes on telling the next to close
  assert.equal(full._data.next.kind, "pharmacy");
  click(full, "favourite", "binary_sensor.post");
  assert.equal(first(full), "pharmacy");
  // It wins over the order of the options too
  mc.setFavourite(other._config, "binary_sensor.post");
  assert.equal(first(other), "post");
  mc.setFavourite(other._config, null);
});

test("a public holiday the hours do not speak of is told", () => {
  has(said(card(mc.ShopHoursCard, {}, mockHass({ state: "unsure" }))), ["Easter Monday: the hours may differ", "3 open"]);
  has(said(card(mc.ShopHoursCard, {}, mockHass({ state: "unsure", only: "bakery" }))), ["Easter Monday: the hours may differ"]);
});

test("a single shop: its name, its week under the day", () => {
  const el = card(mc.ShopHoursCard, {}, mockHass({ only: "bakery" }));
  has(said(el), ["Market Bakery", "Wednesday"]);
  assert.match(el._render(), /class="banner one"/);
});

test("the mini card: the header alone, then the full card", () => {
  const el = card(mc.ShopHoursMiniCard);
  assert.doesNotMatch(el._render(), /class="content"/);
  click(el, "zoom");
  assert.match(el._render(), /class="content"/);
});

test("no shop, or none that answers", () => {
  for (const Cls of [mc.ShopHoursCard, mc.ShopHoursMiniCard]) {
    const none = card(Cls, {}, mockHass({ state: "none" }));
    has(said(none), ["Shops", "No shop", "Add a shop"]);
    assert.match(none._render(), /class="banner/);
    assert.doesNotMatch(none._render(), /data-action="zoom"/);
    // The settings are out of reach of the others
    none._hass.user.is_admin = false;
    assert.doesNotMatch(none._render(), /data-action="add"/);
  }
  has(said(card(mc.ShopHoursCard, {}, mockHass({ state: "off" }))), ["Offline"]);
});

test("every kind has its icon, its front and its name; the scene by day and by night", () => {
  for (const kind of mc.KINDS) {
    assert.ok(mc.ICONS[`k_${kind}`] && mc.FRONTS[kind] && mc.STRINGS.en[`k_${kind}`], kind);
    for (const night of [false, true])
      for (const level of ["ok", "warn", "na"]) {
        const shop = { kind, level, sign: "SHOP" };
        const all = (mc.streetSvg(night, [shop]) + mc.shopSvg(night, shop, { door: "OPEN", note: "Holiday" }) + mc.skySvg(night) + mc.sceneStyle(night));
        assert.doesNotMatch(all, /NaN|undefined/, `${kind} ${level}`);
      }
  }
  assert.equal((mc.streetSvg(false, Array(6).fill({ kind: "bank", level: "ok", sign: "BANK" })).match(/<text/g) || []).length, 4);
});

test("no id of a drawing is out of its image", () => {
  for (const state of ["ok", "holiday"])
    for (const only of [null, "bakery"]) {
      const ids = [...card(mc.ShopHoursCard, {}, mockHass({ state, only }))._render().matchAll(/ id="([^"]+)"/g)].map((m) => m[1]);
      assert.deepEqual(ids, []);
    }
});

test("what comes from outside is escaped", () => {
  const evil = "<img src=x>";
  const hass = mockHass({ state: "unsure", only: "bakery" });
  hass.devices.bakery.name = evil;
  const a = hass.states["binary_sensor.bakery"].attributes;
  a.kind = evil;
  a.week[0].holiday = evil;
  const el = card(mc.ShopHoursCard, { title: evil }, hass);
  click(el, "more", "binary_sensor.bakery");
  assert.doesNotMatch(el._render(), /<img src=x>/);
});

test("animations: false stops everything", () => {
  const css = card(mc.ShopHoursCard)._render().match(/<style>([\s\S]*?)<\/style>/)[1];
  assert.match(css, /:host\(\[still\]\) \*[^{]*\{ animation: none !important; transition: none !important; \}/);
  const el = new mc.ShopHoursCard();
  const set = {};
  el.toggleAttribute = (name, on) => {
    set[name] = on;
  };
  el.setConfig({ animations: false });
  assert.equal(set.still, true);
});

test("every language has every text, with the same placeholders, and each of its plural forms", () => {
  const en = mc.STRINGS.en;
  const vars = (s) => [...s.matchAll(/\{\w+\}/g)].map((m) => m[0]).sort().join();
  const single = (table) => Object.keys(table).filter((k) => !k.startsWith("n_open_")).sort();
  assert.equal(Object.keys(mc.STRINGS).length, 22);
  for (const [l, table] of Object.entries(mc.STRINGS)) {
    assert.deepEqual(single(table), single(en), l);
    for (const k of single(table)) assert.equal(vars(table[k]), vars(en[k]), `${l}.${k}`);
    for (const form of new Intl.PluralRules(l).resolvedOptions().pluralCategories) {
      if (form === "one" && table.n_open_one === undefined) continue; // The same as the others
      if (!Object.hasOwn(table, `n_open_${form}`)) assert.fail(`${l}.n_open_${form}`);
      assert.match(table[`n_open_${form}`], /\{n\}/);
    }
  }
});

test("the version is the one of the integration", () => {
  const { version } = JSON.parse(readFileSync(new URL("../custom_components/shop_hours/manifest.json", import.meta.url)));
  assert.match(readFileSync(new URL("../src/shop-hours-card/core.js", import.meta.url), "utf8"), new RegExp(`SHOP_HOURS_CARD_VERSION = '${version}'`));
});

test("the editor names every field, and keeps the YAML minimal", () => {
  for (const Editor of [mc.ShopHoursCardEditor, mc.ShopHoursMiniCardEditor]) {
    const ed = new Editor();
    ed.appendChild = () => {};
    ed._hass = mockHass();
    ed._config = { type: "custom:shop-hours-card" };
    ed._render();
    const fields = ed._form.schema.flatMap((x) => x.schema ?? [x]);
    for (const name of ["shops", "animations"]) assert.ok(fields.some((s) => s.name === name), name);
    assert.equal(fields.some((s) => s.name === "zoom"), Editor === mc.ShopHoursMiniCardEditor);
    for (const s of fields) assert.notEqual(ed._form.computeLabel(s), s.name);
  }
});

test("charter: no filled button, a light tint on hover", () => {
  const css = card(mc.ShopHoursCard)._render().match(/<style>([\s\S]*?)<\/style>/)[1];
  for (const rule of css.matchAll(/\.(?:btn|close)(?:\.\w+)?(:hover)? \{([^}]*)\}/g)) {
    const bg = /background: ([^;]+)/.exec(rule[2])?.[1];
    if (bg && bg !== "transparent") assert.ok(rule[1], rule[0]);
  }
});
