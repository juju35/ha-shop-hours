// A mock Shop Hours integration for the screenshots and the tests: invented shops, on a fixed clock (NOW), a Saturday at
// 18:35.
export const NOW = Date.parse("2027-01-09T18:35:00+01:00");

const WEEK = ["2027-01-09", "2027-01-10", "2027-01-11", "2027-01-12", "2027-01-13", "2027-01-14", "2027-01-15"];
// The hours of each day from this Saturday on: [usual, Saturday, Sunday], an exception by its rank.
const weekOf = (usual, saturday = usual, sunday = [], more = {}) =>
  WEEK.map((date, i) => ({ date, hours: i === 0 ? saturday : i === 1 ? sunday : usual, holiday: null, exceptional: false, unsure: false, ...more[i] }));
const SPLIT = [["09:00", "12:30"], ["14:00", "19:00"]];
const BREAD = [["07:00", "13:00"], ["15:00", "19:30"]];

const shop = (key, name, kind, on, change, week, distance = null, phone = null, position = null) => ({ key, name, kind, on, change: change && `2027-01-${change}:00+01:00`, week, distance, phone, position });
const SHOPS = [
  shop("pharmacy", "Central Pharmacy", "pharmacy", true, "09T19:00", weekOf(SPLIT, SPLIT, [], { 3: { hours: [], exceptional: true } }), 350, "+1 202-555-0143", [47.515345, 1.543219]),
  shop("bakery", "Market Bakery", "bakery", true, "09T19:30", weekOf(BREAD, BREAD, [["07:00", "13:00"]], { 2: { hours: [] } }), 200, "+1 202-555-0178", [47.514145, 1.543219]),
  shop("market", "Supermarket", "supermarket", true, "09T20:30", weekOf([["08:30", "20:30"]]), 1200, null, [47.523145, 1.543219]),
  shop("recycling", "Recycling centre", "recycling", false, "11T09:00", weekOf([["09:00", "12:00"], ["14:00", "18:00"]])),
  shop("post", "Post office", "post", false, "11T09:00", weekOf([["09:00", "12:00"], ["14:00", "17:30"]], [["09:00", "12:00"]])),
];
const off = (s, change = "11T09:00") => ({ ...s, on: false, change: `2027-01-${change}:00+01:00` });
const holiday = (s, hours = []) => ({ ...off(s), week: s.week.map((d, i) => (i ? d : { ...d, hours, holiday: "Easter Monday" })) });

// `state`: "ok" (three open out of five), "soon" (all those open close soon), "closed", "holiday", "unsure" (a public
// holiday the hours do not speak of), "off" (the integration does not answer), "night" (open past midnight), "always",
// "every" (one of each kind), "none".
export const mockShops = (state = "ok") => {
  const [pharmacy, bakery, market, recycling, post] = SHOPS;
  const night = { ...pharmacy, key: "bar", name: "Harbour Bar", kind: "cafe", change: "2027-01-10T02:00:00+01:00", week: weekOf([["17:00", "26:00"]]) };
  const all = weekOf([["00:00", "24:00"]], [["00:00", "24:00"]], [["00:00", "24:00"]]);
  return (
    {
      soon: [{ ...pharmacy, change: "2027-01-09T18:45:00+01:00" }, { ...bakery, change: "2027-01-09T19:00:00+01:00" }, off(market), recycling, post],
      closed: [off(pharmacy), off(bakery, "10T07:00"), off(market, "11T08:30"), recycling, post],
      holiday: SHOPS.map((s) => holiday(s)),
      unsure: SHOPS.map((s, i) => (i < 3 ? { ...s, week: s.week.map((d, n) => (n ? d : { ...d, holiday: "Easter Monday", unsure: true })) } : s)),
      night: [night, bakery],
      always: [{ ...pharmacy, key: "always", name: "Night Pharmacy", change: null, week: all }],
      every: ["bakery", "supermarket", "greengrocer", "butcher", "pharmacy", "health", "restaurant", "cafe", "hairdresser", "clothes", "books", "florist", "hardware", "post", "bank", "recycling", "office", "other"].map((kind) => ({ ...market, key: kind, name: kind, kind })),
      none: [],
    }[state] ?? SHOPS
  );
};

export const mockHass = ({ dark = false, state = "ok", only = null, language = "en", clock = "12" } = {}) => {
  const shops = mockShops(state).filter((s) => !only || s.key === only);
  const id = (s) => `binary_sensor.${s.key}`;
  const attributes = (s) => ({ friendly_name: s.name, kind: s.kind, distance: s.distance, position: s.position, phone: s.phone, notice: 30, next_change: s.change, week: s.week });
  return {
    language,
    locale: { language, number_format: "language", time_format: clock },
    themes: { darkMode: dark },
    user: { is_admin: true, name: "Admin" },
    config: { components: ["shop_hours"], time_zone: "Europe/Paris" },
    states: Object.fromEntries(shops.map((s) => [id(s), state === "off" ? { entity_id: id(s), state: "unavailable", attributes: { friendly_name: s.name } } : { entity_id: id(s), state: s.on ? "on" : "off", attributes: attributes(s) }])),
    entities: Object.fromEntries(shops.flatMap((s) => [[id(s), { entity_id: id(s), platform: "shop_hours", device_id: s.key }], [`sensor.${s.key}_next_change`, { entity_id: `sensor.${s.key}_next_change`, platform: "shop_hours", device_id: s.key }]])),
    devices: Object.fromEntries(shops.map((s) => [s.key, { id: s.key, name: s.name }])),
  };
};
