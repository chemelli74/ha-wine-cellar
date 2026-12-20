/* Beverage Cellar Lovelace card.
 * The card is intentionally dependency-free and can be served as a Home Assistant
 * dashboard resource from /local/beverage-cellar-card.js.
 */
class BeverageCellarCard extends HTMLElement {
  private _items: any[] = [];
  private _capacities: number[] = [];
  private _totalCapacity = 0;
  private _query = "";
  private _loading = false;
  private _error = "";
  private _hass: any;
  private _config: any;
  private _loaded = false;
  constructor() {
    super();
    this.attachShadow({ mode: "open" });
    this._items = [];
    this._capacities = [];
    this._totalCapacity = 0;
    this._query = "";
    this._loading = false;
    this._error = "";
    this._hass = undefined;
    this._config = undefined;
  }

  setConfig(config: any): void {
    if (!config || !config.config_entry_id) {
      throw new Error("Please define config_entry_id for Beverage Cellar.");
    }
    this._config = {
      title: config.title || "Beverage cabinet",
      config_entry_id: config.config_entry_id,
      show_notes: config.show_notes !== false,
    };
    this._render();
  }

  set hass(hass: any) {
    this._hass = hass;
    if (this._config && !this._loaded) {
      this._loaded = true;
      this._search();
    }
  }

  getCardSize() {
    return 6;
  }

  async _search(): Promise<void> {
    if (!this._hass || !this._config) return;
    this._loading = true;
    this._error = "";
    this._render();
    try {
      const result = await this._hass.callWS({
        type: "call_service",
        domain: "beverage_cellar",
        service: "search_items",
        service_data: {
          config_entry_id: this._config.config_entry_id,
          query: "",
        },
        return_response: true,
      });
      const payload = result?.response || result;
      this._items = payload?.items || [];
      this._capacities = payload?.shelf_capacities || [];
      this._totalCapacity = payload?.total_capacity || this._capacities.reduce((sum, value) => sum + value, 0);
    } catch (err) {
      this._error = err?.message || "Unable to load the inventory.";
    } finally {
      this._loading = false;
      this._render();
    }
  }

  _escape(value: any): string {
    return String(value ?? "").replace(/[&<>"']/g, (char) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    })[char]);
  }

  _render(): void {
    if (!this.shadowRoot || !this._config) return;
    const items = [...this._items].sort((a, b) =>
      a.shelf - b.shelf || a.slot - b.slot
    );
    const shelfNumbers = [...new Set(items.map((item) => item.shelf))];
    const maxShelf = Math.max(1, ...shelfNumbers);
    const capacities = this._capacities || [];
    const shelfCount = Math.max(capacities.length, maxShelf, 1);
    const capacityFor = (shelf) => capacities[shelf - 1] || Math.max(
      1, ...items.filter((item) => item.shelf === shelf).map((item) => item.slot)
    );
    const occupied = items.length;
    const matches = items.filter((item) => !this._query ||
      item.name.toLocaleLowerCase().includes(this._query.toLocaleLowerCase()) ||
      (item.notes || "").toLocaleLowerCase().includes(this._query.toLocaleLowerCase()));
    const total = this._totalCapacity || capacities.reduce((sum, value) => sum + value, 0) || items.length;
    const shelves = Array.from({ length: shelfCount }, (_, index) => {
      const shelf = index + 1;
      const capacity = capacityFor(shelf);
      const positions = Array.from({ length: capacity }, (_, slotIndex) => {
        const slot = slotIndex + 1;
        const item = items.find((entry) => entry.shelf === shelf && entry.slot === slot);
        const matched = item && matches.some((entry) => entry.id === item.id);
        return `
          <button class="slot ${item ? "filled" : "empty"} ${matched && this._query ? "matched" : ""}" data-shelf="${shelf}" data-slot="${slot}"
            title="${item ? this._escape(item.name) : "Empty position"}" aria-label="${item ? this._escape(item.name) : "Empty position"}, shelf ${shelf}, slot ${slot}">
            <span class="slot-cap"></span>
            <span class="slot-body">${item ? this._escape(item.name) : "+"}</span>
            <small>${String(slot).padStart(2, "0")}</small>
          </button>`;
      }).join("");
      return `
        <section class="shelf">
          <div class="shelf-label"><span>SHELF ${String(shelf).padStart(2, "0")}</span><b>${items.filter((item) => item.shelf === shelf).length} / ${capacity}</b></div>
          <div class="slots" style="--slot-count:${capacity}">${positions}</div>
          <div class="shelf-rail"></div>
        </section>`;
    }).reverse().join("");

    this.shadowRoot.innerHTML = `
      <style>
        :host{display:block;color:var(--primary-text-color);font-family:var(--paper-font-body1_-_font-family,Roboto, sans-serif)}
        *{box-sizing:border-box}
        .card{background:var(--ha-card-background,var(--card-background-color));border-radius:var(--ha-card-border-radius,12px);box-shadow:var(--ha-card-box-shadow,none);padding:20px;overflow:hidden}
        header{display:flex;align-items:flex-start;justify-content:space-between;gap:12px;margin-bottom:16px}
        h2{font-size:18px;font-weight:650;margin:0 0 5px;letter-spacing:-.02em}
        .sub{font-size:12px;color:var(--secondary-text-color)}
        .count{font-size:12px;color:var(--secondary-text-color);text-align:right;white-space:nowrap}
        .count strong{display:block;font-size:23px;line-height:1.2;color:var(--primary-text-color);font-weight:650}
        .layout{display:grid;grid-template-columns:minmax(0,1.3fr) minmax(210px,.7fr);gap:18px;align-items:stretch}
        .cabinet{position:relative;padding:14px 14px 16px;border:7px solid #6d5948;border-bottom-width:12px;border-radius:13px;background:linear-gradient(110deg,#3b3028,#79634e 12%,#4b3b30 18%,#302820 100%);box-shadow:inset 0 0 0 2px #b69a77,0 8px 18px #0002}
        .cabinet:before{content:"";position:absolute;inset:5px;border:1px solid #c5a77d66;border-radius:5px;pointer-events:none}
        .shelf{position:relative;padding:8px 4px 13px;margin:0 0 6px;background:linear-gradient(180deg,#201b17dd,#30251d99);border-radius:4px 4px 1px 1px}
        .shelf:last-child{margin-bottom:0}
        .shelf-label{display:flex;justify-content:space-between;color:#d9c6a9;font-size:9px;letter-spacing:.13em;padding:0 4px 7px}
        .shelf-label b{font-size:9px;letter-spacing:0;color:#e8d8c0}
        .slots{display:grid;grid-template-columns:repeat(var(--slot-count),minmax(0,1fr));gap:4px;align-items:end}
        .slot{min-width:0;min-height:63px;border:0;border-radius:5px 5px 3px 3px;padding:4px 2px 3px;display:flex;flex-direction:column;align-items:center;justify-content:flex-end;gap:2px;cursor:pointer;position:relative;color:#e9dfd1;background:transparent}
        .slot:hover{background:#ffffff18}
        .slot.matched .slot-body{outline:2px solid var(--primary-color);outline-offset:2px;box-shadow:0 0 0 4px color-mix(in srgb,var(--primary-color) 20%,transparent)}
        .slot-cap{width:7px;height:7px;border-radius:2px 2px 0 0;background:#b9a17c;opacity:.8}
        .slot-body{width:min(100%,26px);height:34px;border-radius:5px 5px 4px 4px;background:linear-gradient(90deg,#263f39,#547b69 45%,#29473d);border:1px solid #8da99a88;display:flex;align-items:center;justify-content:center;padding:2px;font-size:8px;line-height:1.05;text-align:center;overflow:hidden;overflow-wrap:anywhere;box-shadow:inset 3px 0 3px #ffffff18}
        .slot.empty .slot-body{height:28px;background:#ffffff0b;border:1px dashed #d8c4a277;color:#d8c4a2;font-size:15px}
        .slot small{font-size:8px;color:#d9c6a9a8}
        .shelf-rail{height:5px;margin:5px -5px -7px;background:linear-gradient(180deg,#c1a17a,#72563d 60%,#38291f);box-shadow:0 3px 3px #0008}
        .side{display:flex;flex-direction:column;gap:12px;min-width:0}
        .search{display:flex;gap:7px}
        input{width:100%;min-width:0;border:1px solid var(--divider-color);border-radius:9px;padding:10px 11px;background:var(--input-fill-color,var(--secondary-background-color));color:var(--primary-text-color);font:inherit;font-size:13px}
        .search button,.action{border:0;border-radius:9px;padding:0 13px;background:var(--primary-color);color:var(--text-primary-color,#fff);font-weight:600;cursor:pointer}
        .results{display:flex;flex-direction:column;gap:6px;max-height:290px;overflow:auto}
        .result{border:1px solid var(--divider-color);border-radius:9px;padding:9px 10px;background:var(--card-background-color);text-align:left;color:inherit;cursor:pointer}
        .result:hover{border-color:var(--primary-color)}
        .result strong{display:block;font-size:13px;font-weight:600}
        .result small{display:block;color:var(--secondary-text-color);font-size:11px;margin-top:3px}
        .empty-state,.message{font-size:12px;color:var(--secondary-text-color);padding:12px;border:1px dashed var(--divider-color);border-radius:9px}
        .error{color:var(--error-color)}
        .footer{display:flex;justify-content:space-between;gap:10px;align-items:center;border-top:1px solid var(--divider-color);padding-top:12px;margin-top:14px;color:var(--secondary-text-color);font-size:11px}
        @media(max-width:600px){.layout{grid-template-columns:1fr}.cabinet{padding:10px 8px 12px}.slot{min-height:57px}.slot-body{height:30px}.side{gap:9px}}
      </style>
      <div class="card">
        <header><div><h2>${this._escape(this._config.title)}</h2><div class="sub">Cabinet overview · interactive storage map</div></div><div class="count"><strong>${occupied}<span style="font-size:13px;color:var(--secondary-text-color)"> / ${total}</span></strong>occupied positions</div></header>
        <div class="layout">
          <div class="cabinet" aria-label="Cabinet shelves">${shelves}</div>
          <div class="side">
            <form class="search"><input type="search" placeholder="Find an item…" value="${this._escape(this._query)}" aria-label="Search inventory"><button type="submit">Find</button></form>
            ${this._loading ? '<div class="message">Loading inventory…</div>' : ""}
            ${this._error ? `<div class="message error">${this._escape(this._error)}</div>` : ""}
            <div class="results">${matches.length ? matches.map((item) => `
              <button class="result" data-item-id="${this._escape(item.id)}">
                <strong>${this._escape(item.name)}</strong>
                <small>Shelf ${item.shelf} · Position ${item.slot}${this._config.show_notes && item.notes ? " · " + this._escape(item.notes) : ""}</small>
              </button>`).join("") : '<div class="empty-state">No matching items. Clear the search to see the full inventory.</div>'}</div>
          </div>
        </div>
        <div class="footer"><span>Tap an occupied position to inspect it.</span><span>${Math.max(0, total - occupied)} positions free</span></div>
      </div>`;

    this.shadowRoot.querySelector(".search")?.addEventListener("submit", (event) => {
      event.preventDefault();
      this._query = this.shadowRoot.querySelector("input").value.trim();
      this._search();
    });
    this.shadowRoot.querySelectorAll(".slot.filled").forEach((button) => {
      button.addEventListener("click", () => {
        const shelf = Number(button.dataset.shelf);
        const slot = Number(button.dataset.slot);
        const item = this._items.find((entry) => entry.shelf === shelf && entry.slot === slot);
        if (item) this._showItem(item);
      });
    });
    this.shadowRoot.querySelectorAll(".slot.empty").forEach((button) => {
      button.addEventListener("click", () => this._showEmpty(Number(button.dataset.shelf), Number(button.dataset.slot)));
    });
    this.shadowRoot.querySelectorAll(".result").forEach((button) => {
      button.addEventListener("click", () => {
        const item = this._items.find((entry) => entry.id === button.dataset.itemId);
        if (item) this._showItem(item);
      });
    });
  }

  _showItem(item: any): void {
    const location = `Shelf ${item.shelf}, position ${item.slot}`;
    const notes = item.notes ? `\n\nNotes: ${item.notes}` : "";
    window.alert(`${item.name}\n${location}${notes}`);
  }

  _showEmpty(shelf: number, slot: number): void {
    window.alert(`Empty position\nShelf ${shelf}, position ${slot}\n\nUse the beverage_cellar.add_item service to add an item here.`);
  }

  static getConfigElement() { return undefined; }
  static getStubConfig() { return { title: "Beverage cabinet", config_entry_id: "" }; }
}

if (!customElements.get("beverage-cellar-card")) {
  customElements.define("beverage-cellar-card", BeverageCellarCard);
}
(window as any).customCards = (window as any).customCards || [];
(window as any).customCards.push({
  type: "beverage-cellar-card",
  name: "Beverage Cellar",
  description: "Interactive SVG-style cabinet map and searchable inventory for non-alcoholic beverages.",
  preview: true,
});
