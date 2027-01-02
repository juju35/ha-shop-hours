// ---------------------------------------------------------------------------
// The full card: the hours of the day of each shop on a bar, and the week of one in a popup
// ---------------------------------------------------------------------------
import { IllustratedCard } from "./base-card.js";
import { ICONS } from "./core.js";
import { esc, navigate, svgIcon } from "./helpers.js";
import { MAX_HOUSES, shopSvg, streetSvg } from "./scene.js";
import { HOUSE, SHOP_W } from "./scene-art.js";
import { axisOf, dialled, inOrder, routeTo, shopIds, shopOf } from "./shop-data.js";
import { favouriteOf, setFavourite, store } from "./store.js";

const HOUR = 3600000;
// The street of a card without any shop yet, all closed.
const EXAMPLES = ["bakery", "supermarket", "pharmacy", "post"];

export class ShopHoursCard extends IllustratedCard {
  static getConfigElement() {
    return document.createElement("shop-hours-card-editor");
  }

  getCardSize() {
    return this._isFolded() || (this._data && this._isEmpty()) ? 2 : 3 + (this._data?.shops.length ?? 3);
  }

  // What the render depends on: language, theme, the registries, the state of each shop, the minute.
  _signature() {
    const h = this._hass;
    const ids = shopIds(h, this._config);
    return [h.language, h.locale, h.themes?.darkMode, h.devices, h.entities, Math.floor(this._now() / 60000), ...ids.map((id) => h.states[id])];
  }

  _collect() {
    const now = this._now();
    const all = shopIds(this._hass, this._config).map((id) => shopOf(this._hass, id, now));
    const favourite = favouriteOf(this._config);
    const shops = (this._config.shops?.length ? all : inOrder(all)).sort((a, b) => (b.id === favourite) - (a.id === favourite));
    const open = shops.filter((s) => s.open && !s.gone);
    const closed = shops.filter((s) => !s.open && !s.gone);
    this._data = {
      now,
      favourite,
      shops,
      open,
      // The public holiday of today, when a shop is closed for it
      holiday: closed.find((s) => s.week[0]?.holiday && !s.week[0].spans.length)?.week[0].holiday ?? null,
      // What the header tells: the next to close, else the next to open
      next: inOrder(open.length ? open : closed)[0] ?? null,
    };
  }

  _isEmpty() {
    return !this._data.shops.length;
  }

  // No shop yet: the button that leads where they are added, for those who may open it.
  _emptyBody() {
    if (this._hass.user?.is_admin === false) return "";
    return `<div class="content"><button class="tile act s-info" data-action="add">${svgIcon(ICONS.add)}<span>${esc(this._t("add_shop"))}</span></button></div>`;
  }

  _one() {
    return this._data.shops.length === 1 ? this._data.shops[0] : null;
  }

  _title() {
    return this._one()?.name ?? this._t("title");
  }

  _level() {
    const { shops, open, holiday } = this._data;
    if (shops.every((s) => s.gone)) return "na";
    if (open.length) return open.every((s) => s.soon) ? "warn" : "ok";
    return holiday ? "alert" : "na";
  }

  _pillText() {
    const { shops, open, holiday } = this._data;
    if (this._isEmpty()) return this._t("no_shop");
    if (shops.every((s) => s.gone)) return this._t("offline");
    if (open.length && open.every((s) => s.soon)) return this._t("closing_soon");
    const one = this._one();
    if (open.length) return one ? this._t("open") : this._p("n_open", open.length);
    if (holiday) return this._t("holiday");
    return this._t(one ? (one.soon ? "opening_soon" : "closed") : "all_closed");
  }

  _statsText() {
    const { next } = this._data;
    if (!next) return [];
    return this._one() ? [this._say(next)] : [next.name, this._say(next)];
  }

  _scene(night) {
    const sign = (s) => ({ kind: s.kind, level: s.level, sign: this._t(`k_${s.kind}`).toLocaleUpperCase(this._loc()) });
    const one = this._one();
    if (one) {
      const door = this._t(one.open ? "open" : "closed").toLocaleUpperCase(this._loc());
      const note = this._data.holiday ? this._t("holiday") : null;
      return { one: true, width: SHOP_W, art: shopSvg(night, sign(one), { door, note }) };
    }
    const shops = this._isEmpty() ? EXAMPLES.map((kind) => ({ kind, level: "na" })) : this._data.shops;
    const shown = shops.slice(0, MAX_HOUSES);
    return { one: false, width: shown.length * HOUSE + 4, art: streetSvg(night, shown.map(sign)) };
  }

  // Minutes from midnight as an hour of the clock, in the language and the clock (12 or 24 h) of Home Assistant.
  _clock(minutes, short = false) {
    const f = this._hass.locale?.time_format;
    const clock = f === "12" ? { hour12: true } : f === "24" ? { hourCycle: "h23" } : {};
    try {
      return new Intl.DateTimeFormat(this._loc(), { hour: "numeric", ...(short ? {} : { minute: "2-digit" }), ...clock, timeZone: "UTC" }).format(minutes * 60000);
    } catch (_e) {
      return `${Math.floor(minutes / 60) % 24}:${String(minutes % 60).padStart(2, "0")}`;
    }
  }

  // "Closes in 25 min", "Closes at 7:00 PM", "Opens Mon 9:00 AM".
  _say(shop) {
    if (shop.gone) return this._t("offline");
    const { now } = this._data;
    const verb = shop.open ? "closes" : "opens";
    if (shop.change === null) return this._t(shop.open ? "always" : "never");
    const left = shop.change - now;
    if (left < HOUR) {
      const minutes = Math.max(1, Math.round(left / 60000));
      try {
        return this._t(verb, { t: new Intl.RelativeTimeFormat(this._loc(), { style: "short" }).format(minutes, "minute").replace(/\.$/, "") });
      } catch (_e) {
        /* told by its hour */
      }
    }
    const day = { year: "numeric", month: "numeric", day: "numeric" };
    if (this._date(shop.change, day) === this._date(now, day) || (shop.open && left < 12 * HOUR)) return this._t(`${verb}_at`, { t: this._hour(shop.change) });
    const which = left < 6 * 24 * HOUR ? { weekday: "short" } : { day: "numeric", month: "short", ...(left > 300 * 24 * HOUR ? { year: "numeric" } : {}) };
    return this._t(verb, { t: `${this._date(shop.change, which)} ${this._hour(shop.change)}` });
  }

  // The minutes gone by today, on the clock of the house.
  _minute() {
    const [h, m] = new Intl.DateTimeFormat("en-GB", { hour: "2-digit", minute: "2-digit", hourCycle: "h23", ...(this._zone() ? { timeZone: this._zone() } : {}) }).format(this._data.now).split(":").map(Number);
    return h * 60 + m;
  }

  _zone() {
    const h = this._hass;
    return h.locale?.time_zone === "local" ? undefined : h.config?.time_zone;
  }

  _axis(axis, minute) {
    const place = (m) => ((m - axis.from) / (axis.to - axis.from)) * 100;
    const inside = minute >= axis.from && minute <= axis.to;
    const marks = [];
    for (let m = axis.from; m <= axis.to; m += 240) marks.push(m);
    const clear = marks.filter((m) => !inside || Math.abs(place(m) - place(minute)) > 15);
    const mark = (m, cls, text) => `<span class="${cls}" style="left:${place(m).toFixed(2)}%">${esc(text)}</span>`;
    const edge = (m) => (place(m) < 6 ? "first" : place(m) > 94 ? "last" : "");
    // Left out when the card is too narrow for them: those near the time it is, then those in the middle
    const narrow = (m) => `${inside && Math.abs(place(m) - place(minute)) < 30 ? " near" : ""}${edge(m) ? "" : " mid"}`;
    return `<div class="axis" aria-hidden="true">${clear.map((m) => mark(m, `${edge(m)}${narrow(m)}`.trim(), this._clock(m, true))).join("")}${inside ? mark(minute, `now ${edge(minute)}`.trim(), this._clock(minute)) : ""}</div>`;
  }

  _bar(shop, axis, minute) {
    const place = (m) => ((Math.min(Math.max(m, axis.from), axis.to) - axis.from) / (axis.to - axis.from)) * 100;
    const spans = (shop.week[0]?.spans ?? []).map(([a, b]) => `<b class="${shop.open && a <= minute && minute < b ? "on" : ""}" style="left:${place(a).toFixed(2)}%;width:${(place(b) - place(a)).toFixed(2)}%"></b>`).join("");
    const now = minute >= axis.from && minute <= axis.to ? `<i style="left:${place(minute).toFixed(2)}%"></i>` : "";
    return `<span class="line">${spans}${now}</span>`;
  }

  _row(shop, axis, minute) {
    const hours = this._spans(shop.week[0]);
    return `<button class="tile shop s-${shop.level}" data-key="s-${esc(shop.id)}" data-action="more" data-arg="${esc(shop.id)}" title="${esc(`${shop.name} · ${hours}`)}"><span class="top"><span class="who">${svgIcon(ICONS[`k_${shop.kind}`])}<span class="nm">${esc(shop.name)}</span>${shop.id === this._data.favourite ? svgIcon(ICONS.star, "fav") : ""}${shop.metres === null ? "" : `<span class="far">${esc(this._far(shop.metres))}</span>`}</span><span class="say">${esc(this._say(shop))}</span></span>${this._bar(shop, axis, minute)}</button>`;
  }

  // "350 m", "1.2 km".
  _far(metres) {
    const [n, unit, digits] = metres < 1000 ? [metres, "meter", 0] : [metres / 1000, "kilometer", 1];
    return this._num(n, { style: "unit", unit, unitDisplay: "short", maximumFractionDigits: digits });
  }

  _spans(day) {
    if (!day?.spans.length) return this._t("closed");
    return day.spans.map((span) => this._span(span)).join(", ");
  }

  _span([a, b]) {
    return b - a >= 1440 ? this._t("always") : `${this._clock(a)}–${this._clock(b)}`;
  }

  // A day given as YYYY-MM-DD.
  _dayName(date, options) {
    try {
      return new Intl.DateTimeFormat(this._loc(), { ...options, timeZone: "UTC" }).format(new Date(`${date}T12:00:00Z`));
    } catch (_e) {
      return date;
    }
  }

  // Under the bars: the public holiday the hours do not speak of, the unusual days to come.
  _notes() {
    const { shops } = this._data;
    const notes = [];
    if (shops.some((s) => s.week[0]?.unsure)) notes.push([ICONS.info, this._t("unsure", { day: shops.find((s) => s.week[0]?.unsure).week[0].holiday })]);
    for (const s of shops)
      for (const [i, d] of s.week.entries())
        if (d.exceptional) notes.push([ICONS.day, `${s.name} · ${i ? this._dayName(d.date, { weekday: "long", day: "numeric", month: "short" }) : this._t("today")} · ${this._spans(d)}`]);
    return notes.slice(0, 4).map(([icon, text]) => `<div class="foot">${svgIcon(icon)}<span>${esc(text)}</span></div>`).join("");
  }

  _week(shop) {
    return `<div class="week" role="list" aria-label="${esc(this._t("week"))}">${shop.week
      .map((d, i) => {
        const name = this._dayName(d.date, { weekday: "long", ...(d.exceptional || d.holiday ? { day: "numeric", month: "short" } : {}) });
        const why = d.exceptional ? ["alert", this._t("exception")] : d.unsure ? ["warn", this._t("unsure", { day: d.holiday })] : d.holiday ? ["warn", d.holiday] : null;
        const hours = d.spans.length ? d.spans.map((span) => `<span>${esc(this._span(span))}</span>`).join("") : `<span>${esc(this._t("closed"))}</span>`;
        return `<div class="wd${i ? "" : " today"}${d.spans.length ? "" : " none"}" role="listitem"><span>${esc(i ? name : this._t("today"))}</span><span class="h">${hours}</span>${why ? `<span class="why s-${why[0]}">${esc(why[1])}</span>` : ""}</div>`;
      })
      .join("")}</div>`;
  }

  // Its phone number, called at a tap.
  _call(shop) {
    const number = dialled(shop.phone);
    return number ? `<a class="tile act s-info" href="tel:${number}">${svgIcon(ICONS.phone)}<span>${esc(shop.phone)}</span></a>` : "";
  }

  // The way there, and the star that puts it first: pointless for a shop alone.
  _acts(shop, alone = false) {
    const route = routeTo(shop);
    const on = shop.id === this._data.favourite;
    const way = route ? `<a class="tile act s-info" href="${esc(route)}" target="_blank" rel="noopener noreferrer">${svgIcon(ICONS.route)}<span>${esc(this._t("route"))}</span></a>` : "";
    const star = alone ? "" : `<button class="tile act s-${on ? "warn" : "info"}" data-action="favourite" data-arg="${esc(shop.id)}" aria-pressed="${on}">${svgIcon(on ? ICONS.star : ICONS.star_off)}<span>${esc(this._t("favourite"))}</span></button>`;
    return way || star ? `<div class="acts">${way}${star}</div>` : "";
  }

  _body() {
    const { shops } = this._data;
    const axis = axisOf(shops);
    const minute = this._minute();
    const one = this._one();
    return `${this._axis(axis, minute)}${shops.map((s) => this._row(s, axis, minute)).join("")}${one ? this._call(one) + this._acts(one, true) + this._week(one) : this._notes()}`;
  }

  // One shop: how it is now, and its week.
  _detailHtml() {
    const shop = this._data.shops.find((s) => s.id === this._detail.id);
    if (!shop) return "";
    const head = `<span class="ci s-${shop.level}">${svgIcon(ICONS[`k_${shop.kind}`])}</span><div><h3 id="dlg-title">${esc(shop.name)}</h3><div class="sm">${esc([shop.metres === null ? "" : this._far(shop.metres), this._t(`k_${shop.kind}`)].filter(Boolean).join(" · "))}</div></div>`;
    return this._dialog(shop.level, head, `<div class="state">${esc(this._say(shop))}</div>${this._call(shop)}${this._acts(shop)}${this._week(shop)}`);
  }

  _action(action, arg, ev) {
    if (action === "add") navigate("/config/integrations/integration/shop_hours");
    else if (action === "favourite") {
      setFavourite(this._config, arg === this._data.favourite ? null : arg);
      // The mini card beside it too
      for (const card of new Set([this, ...store.cards])) card._data && card._redraw();
    } else if (action === "more") this._openDetail({ id: arg }, ev?.detail === 0);
  }
}
