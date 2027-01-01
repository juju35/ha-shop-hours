// ---------------------------------------------------------------------------
// Registration
// ---------------------------------------------------------------------------
import { pickerDefine } from "./card-picker.js";
import { SHOP_HOURS_CARD_VERSION } from "./core.js";
import { ShopHoursCard } from "./full-card.js";
import { ShopHoursMiniCard } from "./mini-card.js";
import { ShopHoursCardEditor, ShopHoursMiniCardEditor } from "./visual-editors.js";

export const define = (name, cls) => {
  if (!customElements.get(name)) pickerDefine(name, cls);
};
define("shop-hours-card", ShopHoursCard);
define("shop-hours-mini-card", ShopHoursMiniCard);
define("shop-hours-card-editor", ShopHoursCardEditor);
define("shop-hours-mini-card-editor", ShopHoursMiniCardEditor);

window.customCards = window.customCards || [];
for (const card of [
  {
    type: "shop-hours-card",
    name: "Shop Hours Card",
    description: "Which of your shops are open and until when, with their hours through the day, and the week of each at a tap.",
  },
  {
    type: "shop-hours-mini-card",
    name: "Shop Hours Mini Card",
    description: "Your shops in an illustrated street, or the front of a single one, with a detail button to the full card.",
  },
]) {
  if (!window.customCards.some((c) => c.type === card.type))
    window.customCards.push({ ...card, preview: true, documentationURL: "https://github.com/juju35/ha-shop-hours" });
}

console.info(
  `%c SHOP-HOURS-CARD %c v${SHOP_HOURS_CARD_VERSION} `,
  "color: white; background: #c2410c; font-weight: 700;",
  "color: #c2410c; background: white; font-weight: 700;",
);
