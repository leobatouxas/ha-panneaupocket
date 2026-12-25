/* Carte PanneauPocket pour Home Assistant. */
const RECENT_DAYS = 31;
const NEW_DAYS = 3;
const DAY = 86400000;

const STYLE = `
:host { display: block; }
* { box-sizing: border-box; }
.root {
  container-type: inline-size;
  max-width: 1280px; margin: 0 auto; padding: 16px;
  color: var(--primary-text-color);
  font-family: var(--ha-font-family-body, Roboto, sans-serif);
  line-height: 1.5;
}
button { font: inherit; color: inherit; background: none; border: 0; padding: 0; text-align: inherit; cursor: pointer; }
button:focus-visible, a:focus-visible, input:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 2px; }
h1, h2, h3, p { margin: 0; }
[hidden] { display: none !important; }

header { display: flex; align-items: center; gap: 14px; margin-bottom: 20px; }
header img { width: 56px; height: 56px; object-fit: contain; border-radius: 12px; background: #fff; padding: 4px; flex: none; }
header h1 { font-size: 24px; font-weight: 600; line-height: 1.2; }
header p { color: var(--secondary-text-color); font-size: 14px; }

.surface {
  background: var(--ha-card-background, var(--card-background-color));
  border: 1px solid var(--ha-card-border-color, var(--divider-color));
  border-radius: 12px; /* une vue en panneau met le rayon du thème à 0 */
  overflow: hidden;
}
.featured { display: grid; width: 100%; }
.featured .picture { height: 240px; }
.featured .body { padding: 20px; display: flex; flex-direction: column; gap: 10px; }
.featured h2 { font-size: 22px; font-weight: 600; line-height: 1.25; overflow-wrap: anywhere; }
.featured .excerpt { -webkit-line-clamp: 5; }

.picture { display: block; width: 100%; background: var(--secondary-background-color); overflow: hidden; }
.picture img { display: block; width: 100%; height: 100%; object-fit: cover; object-position: top; }

.grid { display: grid; grid-template-columns: 1fr; gap: 12px; margin-top: 12px; }
.tile { display: grid; grid-template-columns: 104px 1fr; width: 100%; min-height: 112px; }
.tile.plain { grid-template-columns: 1fr; }
.tile .picture { height: 100%; min-height: 112px; position: relative; }
.tile .picture img { position: absolute; inset: 0; }
.tile .body { padding: 12px 14px; display: flex; flex-direction: column; gap: 4px; min-width: 0; }
.tile h3 { font-size: 16px; font-weight: 600; line-height: 1.3; overflow-wrap: anywhere;
  display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 2; overflow: hidden; }
.tile .excerpt { -webkit-line-clamp: 2; font-size: 14px; }

.excerpt { color: var(--secondary-text-color); display: -webkit-box; -webkit-box-orient: vertical; overflow: hidden; overflow-wrap: anywhere; }
.meta { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 8px; color: var(--secondary-text-color); font-size: 13px; }
.chip { border-radius: 99px; padding: 1px 9px; font-size: 12px; font-weight: 600; }
.chip.new { background: var(--primary-color); color: var(--text-primary-color, #fff); }
.chip.alert { background: var(--error-color, #db4437); color: #fff; }
.chip.off { background: var(--secondary-background-color); color: var(--secondary-text-color); }

.older { margin-top: 32px; }
.bar { display: flex; flex-wrap: wrap; align-items: center; gap: 12px; justify-content: space-between; }
.bar h2 { font-size: 20px; font-weight: 600; }
input {
  font: inherit; color: inherit; width: 100%; max-width: 320px; height: 44px; padding: 0 14px;
  background: var(--ha-card-background, var(--card-background-color));
  border: 1px solid var(--divider-color); border-radius: 22px;
}
input::placeholder { color: var(--secondary-text-color); opacity: 1; }
.month { margin-top: 20px; font-size: 15px; font-weight: 600; color: var(--secondary-text-color); }
.month::first-letter { text-transform: uppercase; }
.message { padding: 24px 0; color: var(--secondary-text-color); }
.warning { margin-bottom: 16px; padding: 12px 16px; border-left: 4px solid var(--warning-color, #ffa600); background: var(--secondary-background-color); border-radius: 8px; }

dialog {
  width: min(760px, 100vw); max-width: none; max-height: 92vh; padding: 0; margin: auto;
  color: var(--primary-text-color); background: var(--card-background-color, #fff);
  border: 0; border-radius: 20px; overflow: hidden;
}
dialog[open] { display: flex; flex-direction: column; }
dialog::backdrop { background: rgba(0,0,0,.6); }
.top { display: flex; align-items: center; justify-content: space-between; padding: 8px; border-bottom: 1px solid var(--divider-color); flex: none; }
.top div { display: flex; }
.icon { width: 44px; height: 44px; display: grid; place-items: center; border-radius: 50%; }
.icon:hover { background: var(--secondary-background-color); }
.icon:disabled { opacity: .3; cursor: default; }
.icon svg { width: 24px; height: 24px; fill: currentColor; }
.scroll { outline: none; overflow: auto; padding: 20px; overscroll-behavior: contain; }
.scroll h2 { font-size: 24px; font-weight: 600; line-height: 1.25; margin: 8px 0 16px; overflow-wrap: anywhere; }
.content { font-size: 16px; overflow-wrap: anywhere; }
.content p { margin: 0 0 12px; }
.content a, .source { color: var(--primary-color); }
.content ul, .content ol { margin: 0 0 12px; padding-left: 22px; }
.media { margin-top: 16px; overflow: auto; border-radius: 12px; background: var(--secondary-background-color); }
.media button { display: block; width: 100%; cursor: zoom-in; }
.media.zoom button { width: 220%; cursor: zoom-out; }
.media img { display: block; width: 100%; height: auto; }
.pdf { display: inline-flex; align-items: center; min-height: 44px; margin-top: 10px; padding: 0 18px; border-radius: 22px;
  background: var(--primary-color); color: var(--text-primary-color, #fff); font-weight: 600; text-decoration: none; }
.source { display: inline-block; margin-top: 20px; font-size: 14px; }

@media (max-width: 600px) {
  /* Plein écran : la croix reste sous l'encoche et le texte au-dessus de la barre d'accueil des iPhone. */
  dialog {
    height: 100dvh; max-height: none; border-radius: 0; box-sizing: border-box;
    padding-top: var(--app-safe-area-inset-top, env(safe-area-inset-top, 0px));
    padding-bottom: var(--app-safe-area-inset-bottom, env(safe-area-inset-bottom, 0px));
  }
}
@container (min-width: 700px) {
  .featured:not(.plain) { grid-template-columns: 5fr 6fr; }
  .featured .picture { height: 340px; }
  .featured .body { padding: 28px; justify-content: center; }
  .featured h2 { font-size: 28px; }
  .grid { grid-template-columns: 1fr 1fr; gap: 16px; margin-top: 16px; }
  .bar input { width: 320px; }
}
@container (min-width: 1080px) { .grid { grid-template-columns: repeat(3, 1fr); } }
`;

const ICONS = {
  close: "M19 6.4 17.6 5 12 10.6 6.4 5 5 6.4 10.6 12 5 17.6 6.4 19 12 13.4 17.6 19 19 17.6 13.4 12z",
  prev: "M15.4 7.4 14 6l-6 6 6 6 1.4-1.4L10.8 12z",
  next: "M10 6 8.6 7.4 13.2 12l-4.6 4.6L10 18l6-6z",
};

/** Crée un élément. Les textes passent par textContent, jamais par innerHTML. */
function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (key === "class") node.className = value;
    else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else if (key in node && typeof value !== "string") node[key] = value;
    else node.setAttribute(key, value);
  }
  node.append(...children.filter((c) => c !== null && c !== undefined && c !== false));
  return node;
}

function iconButton(name, label, onclick, disabled = false) {
  const button = el("button", { class: "icon", type: "button", "aria-label": label, title: label, onclick, disabled });
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
  path.setAttribute("d", ICONS[name]);
  svg.append(path);
  button.append(svg);
  return button;
}

const parseDay = (iso) => (iso ? new Date(`${iso}T12:00:00`) : null);
const age = (sign) => (sign.date ? (Date.now() - parseDay(sign.date)) / DAY : Infinity);
const fold = (text) => text.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();

function longDate(iso) {
  const date = parseDay(iso);
  if (!date) return "";
  const options = { day: "numeric", month: "long" };
  if (date.getFullYear() !== new Date().getFullYear()) options.year = "numeric";
  return date.toLocaleDateString("fr-FR", options);
}

// Clé de l'état d'historique qui porte le panneau ouvert.
const STATE = "panneaupocket";

class PanneauPocketCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._cities = null;
    this._query = "";
    this._onLocation = () => this._route();
    this._onMenu = (event) => this._closeInsteadOfMenu(event);
  }

  setConfig(config) {
    this._config = config || {};
    if (this._city !== this._config.city_id) {
      this._city = this._config.city_id;
      this._unsubscribe();
      this._subscribe();
    }
  }

  set hass(hass) {
    this._hass = hass;
    this._subscribe();
  }

  connectedCallback() {
    window.addEventListener("location-changed", this._onLocation);
    window.addEventListener("popstate", this._onLocation);
    window.addEventListener("hass-toggle-menu", this._onMenu, true);
    this._subscribe();
    this._route();
  }

  disconnectedCallback() {
    window.removeEventListener("location-changed", this._onLocation);
    window.removeEventListener("popstate", this._onLocation);
    window.removeEventListener("hass-toggle-menu", this._onMenu, true);
    this._unsubscribe();
    this.shadowRoot.querySelector("dialog")?.close();
  }

  getCardSize() { return 12; }
  getGridOptions() { return { columns: "full", rows: "auto" }; }
  static getStubConfig() { return {}; }

  _subscribe() {
    if (this._subscription || !this._hass || !this.isConnected) return;
    const message = { type: "panneaupocket/subscribe" };
    if (this._city) message.city_id = String(this._city);
    const subscription = this._hass.connection.subscribeMessage((data) => {
      this._cities = data.cities;
      this._error = null;
      this._render();
      this._route();
    }, message);
    this._subscription = subscription;
    subscription.catch(() => {
      if (this._subscription === subscription) this._subscription = null;
      this._error = "Les panneaux n'ont pas pu être chargés. Vérifiez que l'intégration PanneauPocket est active.";
      this._render();
    });
  }

  _unsubscribe() {
    const subscription = this._subscription;
    this._subscription = null;
    if (subscription) subscription.then((stop) => stop()).catch(() => {});
  }

  _render() {
    // Le champ de recherche garde le focus : seule la liste change ensuite.
    const root = el("div", { class: "root" });
    if (this._error) root.append(el("p", { class: "message" }, this._error));
    else if (!this._cities.length) root.append(el("p", { class: "message" }, "Aucune commune n'est encore ajoutée. Ajoutez-en une dans Paramètres, Appareils et services."));
    else for (const city of this._cities) root.append(this._renderCity(city));

    const dialog = this.shadowRoot.querySelector("dialog");
    this.shadowRoot.querySelector(".root")?.remove();
    if (!dialog) {
      this.shadowRoot.append(el("style", {}, STYLE));
      const created = el("dialog", { "aria-label": "Panneau" });
      created.addEventListener("click", (event) => { if (event.target === created) created.close(); });
      created.addEventListener("close", () => this._onClosed());
      this.shadowRoot.append(created);
    }
    this.shadowRoot.prepend(root);
  }

  _renderCity({ city, signs, ok }) {
    const [featured, ...rest] = signs.filter((s) => s.active);
    const recent = rest.filter((s) => age(s) <= RECENT_DAYS);
    const top = new Set([featured, ...recent]);
    const older = signs.filter((s) => !top.has(s));

    const list = el("div");
    const heading = el("h2", {}, "Plus anciens");
    const current = el("div");
    const fill = () => {
      const words = fold(this._query).split(/\s+/).filter(Boolean);
      const found = words.length
        ? signs.filter((s) => { const hay = fold(`${s.title} ${s.text}`); return words.every((w) => hay.includes(w)); })
        : older;
      current.hidden = words.length > 0;
      heading.textContent = words.length ? `${found.length} résultat${found.length > 1 ? "s" : ""}` : "Plus anciens";
      list.replaceChildren(...this._months(found, words.length > 0));
    };
    const search = el("input", {
      type: "search", placeholder: "Rechercher un panneau", "aria-label": "Rechercher un panneau", value: this._query,
      oninput: (event) => { this._query = event.target.value; fill(); },
    });

    if (featured) current.append(this._featured(featured));
    else current.append(el("p", { class: "message" }, "Aucun panneau affiché en ce moment."));
    if (recent.length) current.append(el("div", { class: "grid" }, ...recent.map((s) => this._tile(s))));
    fill();

    const count = signs.filter((s) => s.active).length;
    return el("section", {},
      el("header", {},
        city.logo && el("img", { src: city.logo_local || city.logo, alt: "", onerror: (e) => e.target.remove() }),
        el("div", {}, el("h1", {}, city.name),
          el("p", {}, `${count} panneau${count > 1 ? "x" : ""} affiché${count > 1 ? "s" : ""}`))),
      !ok && el("p", { class: "warning" }, "PanneauPocket ne répond pas. Voici les derniers panneaux enregistrés."),
      current,
      el("div", { class: "older" }, el("div", { class: "bar" }, heading, search), list));
  }

  _months(signs, searching) {
    if (!signs.length) {
      return [el("p", { class: "message" }, searching ? "Aucun panneau ne correspond à cette recherche." : "Les panneaux plus anciens ou retirés par la mairie apparaîtront ici.")];
    }
    const months = new Map();
    for (const sign of signs) {
      const key = sign.date ? parseDay(sign.date).toLocaleDateString("fr-FR", { month: "long", year: "numeric" }) : "Sans date";
      if (!months.has(key)) months.set(key, []);
      months.get(key).push(sign);
    }
    return [...months].flatMap(([name, items]) => [
      el("h3", { class: "month" }, name),
      el("div", { class: "grid" }, ...items.map((s) => this._tile(s))),
    ]);
  }

  _meta(sign) {
    return el("div", { class: "meta" },
      sign.kind.startsWith("alert") && el("span", { class: "chip alert" }, "Alerte"),
      sign.active && age(sign) <= NEW_DAYS && el("span", { class: "chip new" }, "Nouveau"),
      !sign.active && el("span", { class: "chip off" }, "Retiré du panneau"),
      sign.date && el("span", {}, `${sign.modified ? "Modifié" : "Publié"} le ${longDate(sign.date)}`));
  }

  _image(media, alt = "") {
    const img = el("img", { src: media.local || media.image, alt, loading: "lazy" });
    img.addEventListener("error", () => {
      if (media.local && img.getAttribute("src") === media.local) img.src = media.image;
    });
    return img;
  }

  _picture(sign) {
    return sign.media.length ? el("span", { class: "picture" }, this._image(sign.media[0])) : null;
  }

  _featured(sign) {
    return el("button", { class: `surface featured${sign.media.length ? "" : " plain"}`, type: "button", onclick: () => this._push(sign.id) },
      this._picture(sign),
      el("div", { class: "body" }, this._meta(sign), el("h2", {}, sign.title), sign.text && el("p", { class: "excerpt" }, sign.text)));
  }

  _tile(sign) {
    return el("button", { class: `surface tile${sign.media.length ? "" : " plain"}`, type: "button", onclick: () => this._push(sign.id) },
      this._picture(sign),
      el("div", { class: "body" }, this._meta(sign), el("h3", {}, sign.title), sign.text && el("p", { class: "excerpt" }, sign.text)));
  }

  _show(sign) {
    const signs = this._cities.find((c) => c.signs.some((s) => s.id === sign.id)).signs;
    const index = signs.findIndex((s) => s.id === sign.id);
    const dialog = this.shadowRoot.querySelector("dialog");
    const go = (step) => {
      window.history.replaceState({ ...window.history.state, [STATE]: signs[index + step].id }, "");
      this._route();
    };

    // Seul HTML injecté : il est réduit à une liste blanche par l'intégration.
    const content = el("div", { class: "content" });
    content.innerHTML = sign.html;

    const scroll = el("div", { class: "scroll", tabindex: "-1" }, this._meta(sign), el("h2", {}, sign.title), content);
    for (const media of sign.media) {
      const frame = el("div", { class: "media" },
        el("button", { type: "button", "aria-label": "Agrandir ou réduire l'affiche", onclick: () => frame.classList.toggle("zoom") },
          this._image(media, sign.title)));
      scroll.append(frame);
      if (media.type === "pdf") {
        const href = sign.active ? media.link : media.local_link || media.link;
        scroll.append(el("a", { class: "pdf", href, target: "_blank", rel: "noreferrer noopener" }, "Ouvrir le PDF"));
      }
    }
    if (sign.active) scroll.append(el("div", {}, el("a", { class: "source", href: sign.url, target: "_blank", rel: "noreferrer noopener" }, "Voir sur PanneauPocket")));

    dialog.replaceChildren(
      el("div", { class: "top" },
        el("div", {},
          iconButton("prev", "Panneau plus récent", () => go(-1), index === 0),
          iconButton("next", "Panneau plus ancien", () => go(1), index === signs.length - 1)),
        iconButton("close", "Fermer", () => dialog.close())),
      scroll);
    if (!dialog.open) dialog.showModal();
    scroll.focus();
  }

  /** Un panneau ouvert a sa propre entrée d'historique : le retour du téléphone revient à la liste. */
  _push(id) {
    window.history.pushState({ [STATE]: id }, "");
    this._route();
  }

  /** Aligne la fenêtre sur l'historique, et ouvre le panneau demandé par une notification (?panneau=…). */
  _route() {
    if (!this._cities || !this.isConnected) return;
    const find = (id) => this._cities.flatMap((c) => c.signs).find((s) => s.id === id);
    const url = new URL(window.location.href);
    const asked = url.searchParams.get("panneau");
    if (asked && find(asked)) {
      // L'adresse demandée devient la liste, et le panneau s'ouvre par-dessus.
      url.searchParams.delete("panneau");
      window.history.replaceState(window.history.state, "", url);
      window.history.pushState({ [STATE]: asked }, "");
    }
    const id = window.history.state?.[STATE];
    const sign = id && find(id);
    if (!sign) this.shadowRoot.querySelector("dialog")?.close();
    else if (this._opened !== id) { this._opened = id; this._show(sign); }
  }

  /**
   * L'appli iPhone n'a pas de retour : glisser depuis le bord y demande le menu latéral.
   * Le menu est inaccessible derrière un panneau ouvert, ce geste ferme donc le panneau.
   */
  _closeInsteadOfMenu(event) {
    const dialog = this.shadowRoot.querySelector("dialog");
    if (!dialog?.open) return;
    event.stopImmediatePropagation();
    dialog.close();
  }

  /** Fermé par la croix, Échap ou le fond : l'entrée d'historique du panneau est retirée aussi. */
  _onClosed() {
    this._opened = null;
    if (this.isConnected && window.history.state?.[STATE]) window.history.back();
  }
}

if (!customElements.get("panneaupocket-card")) {
  customElements.define("panneaupocket-card", PanneauPocketCard);
  window.customCards = window.customCards || [];
  window.customCards.push({ type: "panneaupocket-card", name: "PanneauPocket", description: "Derniers et anciens panneaux de la commune" });
}
