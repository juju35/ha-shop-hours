// ---------------------------------------------------------------------------
// The cards on the page, redrawn once their language is in (scripts/i18n-split.mjs)
// ---------------------------------------------------------------------------
export const store = { cards: new Set() };

// The favourite shop of a card, kept in this browser; the cards that show the same shops share it.
const favourites = new Map();
const favouriteKey = (config) => `shop-hours:favourite:${[config?.shops ?? []].flat().join()}`;

export const favouriteOf = (config) => {
  const key = favouriteKey(config);
  if (!favourites.has(key)) {
    let kept = null;
    try {
      kept = localStorage.getItem(key);
    } catch (_e) {
      /* no storage here: for this page alone */
    }
    favourites.set(key, kept);
  }
  return favourites.get(key);
};

export const setFavourite = (config, id) => {
  const key = favouriteKey(config);
  favourites.set(key, id);
  try {
    if (id) localStorage.setItem(key, id);
    else localStorage.removeItem(key);
  } catch (_e) {
    /* no storage here: for this page alone */
  }
};
