// ---------------------------------------------------------------------------
// The mini card: the header alone; its detail button unfolds the full card
// ---------------------------------------------------------------------------
import { ShopHoursCard } from "./full-card.js";

export class ShopHoursMiniCard extends ShopHoursCard {
  static get mini() {
    return true;
  }

  static getConfigElement() {
    return document.createElement("shop-hours-mini-card-editor");
  }

  _miniLine() {
    return "";
  }
}
