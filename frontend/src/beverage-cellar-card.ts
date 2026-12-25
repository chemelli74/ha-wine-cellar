/* Beverage Cellar Lovelace card.
 *
 * Edit frontend/src/beverage-cellar-card.ts and run `npm run build` in frontend/:
 * custom_components/beverage_cellar/frontend/beverage-cellar-card.js is generated.
 * Dependency-free: no Lit, no bundler.
 */

const DOMAIN = "beverage_cellar";
const CARD_TAG = "beverage-cellar-card";
const RESUBSCRIBE_DELAY_MS = 1000;
const MAX_RESUBSCRIBE_DELAY_MS = 30000;

interface BeverageItem {
  id: string;
  name: string;
  shelf: number;
  slot: number;
  notes: string;
}

interface CabinetSnapshot {
  config_entry_id: string;
  name: string;
  shelf_capacities: number[];
  total_capacity: number;
  items: BeverageItem[];
  occupied: number;
  available: number;
}

type SubscriptionEvent = CabinetSnapshot | { closed: true };

interface HassConnection {
  subscribeMessage<T>(
    callback: (message: T) => void,
    message: Record<string, unknown>,
  ): Promise<() => Promise<void>>;
}

interface HomeAssistant {
  connection: HassConnection;
  language?: string;
  locale?: { language: string };
  callService(
    domain: string,
    service: string,
    data: Record<string, unknown>,
  ): Promise<unknown>;
}

interface CardConfig {
  type: string;
  title?: string;
  config_entry_id?: string;
  show_notes?: boolean;
}

interface Position {
  shelf: number;
  slot: number;
}

type Mode = "view" | "edit" | "add" | "move" | "confirm-remove";

const TRANSLATIONS = {
  en: {
    default_title: "Beverage cabinet",
    loading: "Loading the cabinet…",
    occupied: "occupied",
    free: "{count} free",
    search: "Search a beverage…",
    clear: "Clear search",
    shelf: "Shelf {shelf}",
    location: "Shelf {shelf} · Position {slot}",
    location_short: "S{shelf}·P{slot}",
    empty_position: "Empty position",
    no_matches: "No beverage matches “{query}”.",
    matches: "{count} found",
    inventory: "Inventory",
    empty_cabinet: "The cabinet is empty. Select a free position to add a beverage.",
    hint: "Select a position to see its contents. Drag a beverage to move it.",
    name: "Name",
    notes: "Notes",
    no_notes: "No notes",
    add: "Add",
    save: "Save",
    cancel: "Cancel",
    edit: "Edit",
    move: "Move",
    remove: "Remove",
    confirm_remove: "Remove {name} from the cabinet?",
    confirm: "Yes, remove",
    move_hint: "Select the new position for {name}. An occupied position swaps the two items.",
    name_required: "Enter a name.",
    legend_item: "Beverage",
    legend_empty: "Free",
    legend_match: "Match",
    unavailable: "The cabinet is not available.",
  },
  it: {
    default_title: "Mobile bevande",
    loading: "Caricamento del mobile…",
    occupied: "occupate",
    free: "{count} libere",
    search: "Cerca una bevanda…",
    clear: "Cancella la ricerca",
    shelf: "Ripiano {shelf}",
    location: "Ripiano {shelf} · Posizione {slot}",
    location_short: "R{shelf}·P{slot}",
    empty_position: "Posizione libera",
    no_matches: "Nessuna bevanda corrisponde a “{query}”.",
    matches: "{count} trovate",
    inventory: "Inventario",
    empty_cabinet: "Il mobile è vuoto. Seleziona una posizione libera per aggiungere una bevanda.",
    hint: "Seleziona una posizione per vederne il contenuto. Trascina una bevanda per spostarla.",
    name: "Nome",
    notes: "Note",
    no_notes: "Nessuna nota",
    add: "Aggiungi",
    save: "Salva",
    cancel: "Annulla",
    edit: "Modifica",
    move: "Sposta",
    remove: "Rimuovi",
    confirm_remove: "Rimuovere {name} dal mobile?",
    confirm: "Sì, rimuovi",
    move_hint: "Seleziona la nuova posizione per {name}. Una posizione occupata scambia i due oggetti.",
    name_required: "Inserisci un nome.",
    legend_item: "Bevanda",
    legend_empty: "Libera",
    legend_match: "Risultato",
    unavailable: "Il mobile non è disponibile.",
  },
} as const;

type TranslationKey = keyof (typeof TRANSLATIONS)["en"];

const STYLES = `
  :host { display: block; }
  * { box-sizing: border-box; }
  ha-card {
    display: block;
    container-type: inline-size;
    padding: 16px;
    overflow: hidden;
  }
  header {
    display: flex; align-items: center; justify-content: space-between;
    gap: 12px; margin-bottom: 14px;
  }
  h2 { margin: 0; font-size: 1.15em; font-weight: 600; line-height: 1.3; }
  .stats { text-align: right; font-size: 0.8em; color: var(--secondary-text-color); white-space: nowrap; }
  .stats strong { font-size: 1.6em; color: var(--primary-text-color); font-weight: 600; }
  .meter { width: 120px; height: 6px; border-radius: 3px; margin-top: 4px; margin-left: auto;
    background: var(--divider-color); overflow: hidden; }
  .meter span { display: block; height: 100%; background: var(--primary-color); }
  .layout { display: grid; grid-template-columns: 1fr; gap: 16px; }
  @container (min-width: 720px) {
    .layout { grid-template-columns: minmax(0, 1fr) 280px; }
  }

  /* Cabinet */
  .cabinet {
    position: relative; border-radius: 14px; padding: 10px;
    background: linear-gradient(135deg, #8a6a4f, #5d4532 40%, #6e523c 70%, #4d3828);
    box-shadow: inset 0 0 0 1px #ffffff22, inset 0 2px 0 #ffffff33, 0 10px 24px #0004;
  }
  .interior {
    position: relative; border-radius: 8px; padding: 14px 10px 6px;
    background:
      radial-gradient(ellipse at 50% -10%, #fff6dd55, transparent 55%),
      linear-gradient(180deg, #2a221c, #1d1814);
    box-shadow: inset 0 0 18px #000a, inset 0 0 0 1px #0008;
  }
  .interior::before {
    content: ""; position: absolute; left: 12%; right: 12%; top: 3px; height: 3px;
    border-radius: 2px; background: #fff3d0; box-shadow: 0 0 12px 3px #ffe9b088;
  }
  .glass {
    position: absolute; inset: 0; border-radius: 8px; pointer-events: none;
    background: linear-gradient(115deg, #ffffff10 0%, #ffffff00 30%, #ffffff0a 55%, #ffffff00 70%);
  }
  .shelf { position: relative; margin-bottom: 14px; }
  .shelf:last-child { margin-bottom: 4px; }
  .shelf-head {
    display: flex; justify-content: space-between; align-items: center;
    color: #e9d8bd; font-size: 0.7em; letter-spacing: 0.08em; text-transform: uppercase;
    padding: 0 2px 4px;
  }
  .shelf-head b { font-weight: 600; letter-spacing: 0; color: #f5e8d2; }
  .shelf.has-match .shelf-head { color: var(--primary-color); }
  .slots {
    display: grid; gap: 4px; align-items: end;
    grid-template-columns: repeat(var(--slots), minmax(44px, 1fr));
    overflow-x: auto; padding: 6px 2px 2px; scrollbar-width: thin;
  }
  .plank {
    height: 9px; margin: 0 -4px; border-radius: 2px;
    background: linear-gradient(180deg, #c9a57c, #8b6844 55%, #5a4029);
    box-shadow: 0 4px 6px #0009;
  }

  /* Positions */
  .slot {
    position: relative; min-width: 0; height: 106px; padding: 0 0 3px;
    display: flex; flex-direction: column; align-items: center; justify-content: flex-end;
    border: 0; border-radius: 6px; background: transparent; color: #f2e6d4;
    font: inherit; cursor: pointer; user-select: none; transition: background 0.15s, opacity 0.2s, transform 0.15s;
    -webkit-tap-highlight-color: transparent;
  }
  .slot:hover { background: #ffffff12; }
  .slot:focus-visible { outline: 2px solid var(--primary-color); outline-offset: 1px; }
  .slot .num { font-size: 0.62em; color: #e9d8bd99; line-height: 1; }
  .slot.selected { background: #ffffff1f; box-shadow: inset 0 0 0 2px var(--primary-color); }
  .slot.drop-target { background: color-mix(in srgb, var(--primary-color) 35%, transparent); }
  .slot.dragging { opacity: 0.35; }
  .cabinet.searching .slot.filled:not(.match) { opacity: 0.28; }
  .cabinet.moving .slot { cursor: copy; }

  .bottle { display: flex; flex-direction: column; align-items: center; width: 100%; }
  .bottle .cap { width: 9px; height: 6px; border-radius: 2px 2px 0 0; background: var(--cap); }
  .bottle .neck { width: 7px; height: 9px; background: var(--glass); opacity: 0.95; }
  .bottle .body {
    width: min(78%, 34px); height: 50px; border-radius: 9px 9px 5px 5px;
    background: linear-gradient(90deg, var(--glass-dark), var(--glass) 45%, var(--glass-dark));
    box-shadow: inset 3px 0 4px #ffffff30, 0 2px 3px #0007;
    display: flex; align-items: center; justify-content: center; position: relative;
  }
  .bottle .label {
    width: 100%; padding: 3px 1px; background: #f7f1e6; color: #3a2e24;
    font-size: 0.62em; font-weight: 700; text-align: center; line-height: 1;
    overflow: hidden; white-space: nowrap; text-overflow: clip;
  }
  .slot .caption {
    width: 100%; margin: 4px 0 3px; font-size: 0.6em; line-height: 1.2; text-align: center;
    overflow: hidden; text-overflow: ellipsis; white-space: nowrap; color: #f2e6d4;
  }
  .slot.empty .hole {
    width: min(78%, 34px); height: 58px; margin-bottom: 20px; border-radius: 8px;
    border: 1.5px dashed #e9d8bd55; display: flex; align-items: center; justify-content: center;
    color: #e9d8bd88; font-size: 1.2em;
  }
  .slot.empty:hover .hole { border-color: #e9d8bdcc; color: #e9d8bd; }

  .slot.match .body {
    box-shadow: 0 0 0 2px #fff, 0 0 0 5px var(--primary-color), 0 0 18px 6px var(--primary-color);
    animation: pulse 1.6s ease-in-out infinite;
  }
  .slot.match .pin {
    position: absolute; top: -4px; left: 50%; transform: translateX(-50%); z-index: 1;
    padding: 2px 5px; border-radius: 8px; white-space: nowrap;
    background: var(--primary-color); color: var(--text-primary-color, #fff);
    font-size: 0.58em; font-weight: 700; box-shadow: 0 2px 4px #0006;
  }
  @keyframes pulse {
    50% { box-shadow: 0 0 0 2px #fff, 0 0 0 5px var(--primary-color), 0 0 6px 2px var(--primary-color); }
  }
  @media (prefers-reduced-motion: reduce) { .slot.match .body { animation: none; } }

  .legend { display: flex; flex-wrap: wrap; gap: 12px; margin-top: 10px; font-size: 0.75em;
    color: var(--secondary-text-color); }
  .legend i { display: inline-block; width: 10px; height: 10px; border-radius: 3px;
    margin-right: 5px; vertical-align: -1px; }
  .legend .l-item { background: #4f7f6c; }
  .legend .l-empty { border: 1.5px dashed var(--secondary-text-color); }
  .legend .l-match { background: var(--primary-color); box-shadow: 0 0 6px var(--primary-color); }

  /* Side panel */
  .side { display: flex; flex-direction: column; gap: 12px; min-width: 0; }
  .search { position: relative; }
  .banner-slot:empty { display: none; }
  input, textarea {
    width: 100%; border: 1px solid var(--divider-color); border-radius: 8px;
    padding: 10px 12px; font: inherit; font-size: 0.95em;
    background: var(--input-fill-color, var(--secondary-background-color));
    color: var(--primary-text-color);
  }
  input:focus, textarea:focus { outline: 2px solid var(--primary-color); outline-offset: -1px; }
  textarea { resize: vertical; min-height: 64px; }
  .search input { padding-right: 36px; }
  .search input::-webkit-search-cancel-button { display: none; }
  .search .clear {
    position: absolute; right: 4px; top: 50%; transform: translateY(-50%);
    border: 0; background: none; color: var(--secondary-text-color); font-size: 1.2em;
    width: 30px; height: 30px; cursor: pointer; border-radius: 50%;
  }
  .section-title { display: flex; justify-content: space-between; font-size: 0.75em;
    text-transform: uppercase; letter-spacing: 0.06em; color: var(--secondary-text-color);
    margin-bottom: 6px; }
  .results { display: flex; flex-direction: column; gap: 4px; max-height: 240px; overflow-y: auto; }
  .result {
    display: flex; align-items: center; justify-content: space-between; gap: 8px;
    border: 1px solid var(--divider-color); border-radius: 8px; padding: 8px 10px;
    background: none; color: inherit; font: inherit; text-align: left; cursor: pointer;
  }
  .result:hover, .result.selected { border-color: var(--primary-color); }
  .result .r-name { font-weight: 500; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .chip { flex: none; font-size: 0.75em; font-weight: 600; padding: 2px 8px; border-radius: 10px;
    background: color-mix(in srgb, var(--primary-color) 18%, transparent); color: var(--primary-color); }
  .details {
    border: 1px solid var(--divider-color); border-radius: 10px; padding: 12px;
    display: flex; flex-direction: column; gap: 10px;
  }
  .details h3 { margin: 0; font-size: 1.05em; font-weight: 600; overflow-wrap: anywhere; }
  .details .where { font-size: 0.85em; color: var(--primary-color); font-weight: 600; }
  .details .notes { font-size: 0.9em; white-space: pre-wrap; overflow-wrap: anywhere; }
  .details .muted, .muted { color: var(--secondary-text-color); font-size: 0.9em; }
  label { font-size: 0.8em; color: var(--secondary-text-color); display: flex; flex-direction: column; gap: 4px; }
  .actions { display: flex; flex-wrap: wrap; gap: 8px; }
  .actions button {
    flex: 1 1 auto; min-height: 36px; padding: 0 14px; border-radius: 18px; cursor: pointer;
    font: inherit; font-weight: 500; border: 1px solid var(--primary-color);
    background: none; color: var(--primary-color);
  }
  .actions button.primary { background: var(--primary-color); color: var(--text-primary-color, #fff); }
  .actions button.danger { border-color: var(--error-color); color: var(--error-color); }
  .actions button.danger.primary { background: var(--error-color); color: #fff; }
  .actions button:disabled { opacity: 0.5; cursor: default; }
  .error { color: var(--error-color); font-size: 0.9em; }
  .banner {
    border-radius: 8px; padding: 10px 12px; font-size: 0.9em;
    background: color-mix(in srgb, var(--primary-color) 14%, transparent);
  }
  .message { padding: 24px; text-align: center; color: var(--secondary-text-color); }
`;

function escapeHtml(value: unknown): string {
  return String(value ?? "").replace(
    /[&<>"']/g,
    (char) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        char
      ] as string,
  );
}

function hashHue(text: string): number {
  let hash = 0;
  for (const char of text) {
    hash = (hash * 31 + (char.codePointAt(0) ?? 0)) % 3600;
  }
  return hash % 360;
}

function monogram(name: string): string {
  const words = name.split(/\s+/).filter(Boolean);
  const letters =
    words.length > 1 ? words[0][0] + words[1][0] : name.slice(0, 2);
  return letters.toLocaleUpperCase();
}

class BeverageCellarCard extends HTMLElement {
  private _hass?: HomeAssistant;
  private _config?: CardConfig;
  private _data?: CabinetSnapshot;
  private _error = "";
  private _actionError = "";
  private _query = "";
  private _selected?: Position;
  private _mode: Mode = "view";
  private _movingId?: string;
  private _draggedId?: string;
  private _busy = false;
  private _unsubscribe?: Promise<() => Promise<void>>;
  private _resubscribeDelay = RESUBSCRIBE_DELAY_MS;
  private _resubscribeTimer?: number;
  private _detailsKey = "";
  private _shellReady = false;

  constructor() {
    super();
    this.attachShadow({ mode: "open" });
  }

  static getStubConfig(): Partial<CardConfig> {
    return {};
  }

  setConfig(config: CardConfig): void {
    if (!config) {
      throw new Error("Invalid configuration");
    }
    const changedEntry =
      this._config?.config_entry_id !== config.config_entry_id;
    this._config = { show_notes: true, ...config };
    if (changedEntry && this._unsubscribe) {
      this._stopSubscription();
      this._subscribe();
    }
    this._render(true);
  }

  set hass(hass: HomeAssistant) {
    const languageChanged = this._language(hass) !== this._language(this._hass);
    this._hass = hass;
    if (!this._unsubscribe && this.isConnected) {
      this._subscribe();
    }
    if (languageChanged) {
      this._shellReady = false;
      this._render(true);
    }
  }

  connectedCallback(): void {
    if (this._hass && !this._unsubscribe) {
      this._subscribe();
    }
  }

  disconnectedCallback(): void {
    this._stopSubscription();
  }

  getCardSize(): number {
    return 3 + 2 * (this._data?.shelf_capacities.length ?? 3);
  }

  getGridOptions(): Record<string, number> {
    return { columns: 12, min_columns: 6, min_rows: 4 };
  }

  private _language(hass?: HomeAssistant): string {
    return (hass?.locale?.language ?? hass?.language ?? "en").split("-")[0];
  }

  private _t(key: TranslationKey, vars: object = {}): string {
    const language = this._language(this._hass) as keyof typeof TRANSLATIONS;
    const template: string = (TRANSLATIONS[language] ?? TRANSLATIONS.en)[key];
    return template.replace(/\{(\w+)\}/g, (_, name: string) =>
      escapeHtml((vars as Record<string, unknown>)[name] ?? ""),
    );
  }

  /* Data */

  private _subscribe(): void {
    if (!this._hass || !this._config) {
      return;
    }
    const message: Record<string, unknown> = { type: `${DOMAIN}/subscribe` };
    if (this._config.config_entry_id) {
      message.config_entry_id = this._config.config_entry_id;
    }
    const subscription = this._hass.connection.subscribeMessage<SubscriptionEvent>(
      (event) => this._handleEvent(event),
      message,
    );
    this._unsubscribe = subscription;
    subscription.then(
      () => {
        this._resubscribeDelay = RESUBSCRIBE_DELAY_MS;
      },
      (err: { code?: string; message?: string }) => {
        if (this._unsubscribe !== subscription) {
          return;
        }
        this._unsubscribe = undefined;
        this._data = undefined;
        this._error = err?.message || this._t("unavailable");
        this._render(true);
        if (err?.code !== "config_entry_required") {
          this._scheduleResubscribe();
        }
      },
    );
  }

  private _stopSubscription(): void {
    window.clearTimeout(this._resubscribeTimer);
    const subscription = this._unsubscribe;
    this._unsubscribe = undefined;
    subscription?.then((unsubscribe) => unsubscribe()).catch(() => undefined);
  }

  private _scheduleResubscribe(): void {
    window.clearTimeout(this._resubscribeTimer);
    this._resubscribeTimer = window.setTimeout(() => {
      if (this.isConnected && !this._unsubscribe) {
        this._subscribe();
      }
    }, this._resubscribeDelay);
    this._resubscribeDelay = Math.min(
      this._resubscribeDelay * 2,
      MAX_RESUBSCRIBE_DELAY_MS,
    );
  }

  private _handleEvent(event: SubscriptionEvent): void {
    if ("closed" in event) {
      // The cabinet is reloading, for example after its geometry changed.
      this._stopSubscription();
      this._scheduleResubscribe();
      return;
    }
    this._data = event;
    this._error = "";
    if (this._selected && !this._positionExists(this._selected)) {
      this._resetSelection();
    }
    if (this._movingId && !this._itemById(this._movingId)) {
      this._resetSelection();
    }
    this._render();
  }

  private _itemAt(position: Position): BeverageItem | undefined {
    return this._data?.items.find(
      (item) => item.shelf === position.shelf && item.slot === position.slot,
    );
  }

  private _itemById(id: string): BeverageItem | undefined {
    return this._data?.items.find((item) => item.id === id);
  }

  private _positionExists(position: Position): boolean {
    const capacity = this._data?.shelf_capacities[position.shelf - 1] ?? 0;
    return position.slot >= 1 && position.slot <= capacity;
  }

  private _matches(): BeverageItem[] {
    const items = this._data?.items ?? [];
    const query = this._query.trim().toLocaleLowerCase();
    if (!query) {
      return items;
    }
    return items.filter(
      (item) =>
        item.name.toLocaleLowerCase().includes(query) ||
        item.notes.toLocaleLowerCase().includes(query),
    );
  }

  private async _callService(
    service: string,
    data: Record<string, unknown>,
  ): Promise<boolean> {
    if (!this._hass || !this._data) {
      return false;
    }
    this._busy = true;
    this._actionError = "";
    this._render(true);
    try {
      await this._hass.callService(DOMAIN, service, {
        config_entry_id: this._data.config_entry_id,
        ...data,
      });
      return true;
    } catch (err) {
      this._actionError = (err as { message?: string })?.message ?? String(err);
      return false;
    } finally {
      this._busy = false;
      this._render(true);
    }
  }

  private async _moveTo(itemId: string, target: Position): Promise<void> {
    const item = this._itemById(itemId);
    if (!item || (item.shelf === target.shelf && item.slot === target.slot)) {
      this._mode = "view";
      this._movingId = undefined;
      this._render(true);
      return;
    }
    this._mode = "view";
    this._movingId = undefined;
    this._selected = target;
    await this._callService("move_item", {
      item_id: itemId,
      shelf: target.shelf,
      slot: target.slot,
      swap: true,
    });
  }

  /* Interaction */

  private _resetSelection(): void {
    this._selected = undefined;
    this._mode = "view";
    this._movingId = undefined;
    this._actionError = "";
  }

  private _select(position: Position): void {
    if (this._mode === "move" && this._movingId) {
      void this._moveTo(this._movingId, position);
      return;
    }
    const same =
      this._selected?.shelf === position.shelf &&
      this._selected?.slot === position.slot;
    this._selected = same && this._mode === "view" ? undefined : position;
    this._actionError = "";
    this._mode = this._selected && !this._itemAt(this._selected) ? "add" : "view";
    this._render(true);
    if (this._selected && this._mode === "add") {
      this._focusDetails("input[name=name]");
    }
    this._scrollDetailsIntoView();
  }

  private _focusDetails(selector: string): void {
    requestAnimationFrame(() => {
      const field = this.shadowRoot?.querySelector<HTMLElement>(
        `.details ${selector}`,
      );
      field?.focus({ preventScroll: true });
    });
  }

  private _scrollDetailsIntoView(): void {
    const details = this.shadowRoot?.querySelector(".details");
    if (!details || window.matchMedia("(min-width: 900px)").matches) {
      return;
    }
    requestAnimationFrame(() =>
      details.scrollIntoView({ behavior: "smooth", block: "nearest" }),
    );
  }

  private _scrollToItem(item: BeverageItem): void {
    const slot = this.shadowRoot?.querySelector(
      `.slot[data-shelf="${item.shelf}"][data-slot="${item.slot}"]`,
    );
    slot?.scrollIntoView({ behavior: "smooth", block: "nearest", inline: "center" });
  }

  private async _onDetailsAction(action: string): Promise<void> {
    const item = this._selected ? this._itemAt(this._selected) : undefined;
    const form = this.shadowRoot?.querySelector<HTMLFormElement>(".details form");
    const name = (form?.elements.namedItem("name") as HTMLInputElement | null)
      ?.value.trim();
    const notes =
      (form?.elements.namedItem("notes") as HTMLTextAreaElement | null)?.value ??
      "";

    switch (action) {
      case "add":
      case "save": {
        if (!name) {
          this._actionError = this._t("name_required");
          this._render(true);
          return;
        }
        const ok =
          action === "add" && this._selected
            ? await this._callService("add_item", {
                name,
                notes,
                shelf: this._selected.shelf,
                slot: this._selected.slot,
              })
            : item &&
              (await this._callService("update_item", {
                item_id: item.id,
                name,
                notes,
              }));
        if (ok) {
          this._mode = "view";
          this._render(true);
        }
        return;
      }
      case "edit":
        this._mode = "edit";
        this._render(true);
        this._focusDetails("input[name=name]");
        return;
      case "move":
        if (item) {
          this._mode = "move";
          this._movingId = item.id;
          this._render(true);
        }
        return;
      case "remove":
        this._mode = "confirm-remove";
        this._render(true);
        return;
      case "confirm-remove":
        if (item && (await this._callService("remove_item", { item_id: item.id }))) {
          this._mode = "add";
          this._render(true);
        }
        return;
      case "cancel":
        this._actionError = "";
        if (this._mode === "move" || this._mode === "edit" || this._mode === "confirm-remove") {
          this._mode = "view";
          this._movingId = undefined;
        } else {
          this._selected = undefined;
          this._mode = "view";
        }
        this._render(true);
        return;
    }
  }

  /* Rendering */

  private _render(forceDetails = false): void {
    const root = this.shadowRoot;
    if (!root || !this._config) {
      return;
    }
    if (!this._shellReady) {
      root.innerHTML = `
        <style>${STYLES}</style>
        <ha-card>
          <header>
            <h2></h2>
            <div class="stats"></div>
          </header>
          <div class="body"></div>
        </ha-card>`;
      this._shellReady = true;
      this._detailsKey = "";
      this._attachShellListeners();
    }
    const title =
      this._config.title ?? this._data?.name ?? this._t("default_title");
    root.querySelector("h2")!.textContent = title;

    const body = root.querySelector<HTMLElement>(".body")!;
    if (!this._data) {
      root.querySelector(".stats")!.innerHTML = "";
      body.innerHTML = `<div class="message ${this._error ? "error" : ""}">${escapeHtml(
        this._error || this._t("loading"),
      )}</div>`;
      return;
    }

    if (!body.querySelector(".layout")) {
      body.innerHTML = `
        <div class="layout">
          <div>
            <div class="cabinet"></div>
            <div class="legend">
              <span><i class="l-item"></i>${this._t("legend_item")}</span>
              <span><i class="l-empty"></i>${this._t("legend_empty")}</span>
              <span><i class="l-match"></i>${this._t("legend_match")}</span>
            </div>
          </div>
          <div class="side">
            <div class="search">
              <input type="search" placeholder="${this._t("search")}"
                aria-label="${this._t("search")}" enterkeyhint="search">
              <button class="clear" hidden aria-label="${this._t("clear")}" title="${this._t("clear")}">×</button>
            </div>
            <div class="banner-slot"></div>
            <div class="details-slot"></div>
            <div class="results-slot"></div>
          </div>
        </div>`;
      const input = body.querySelector<HTMLInputElement>(".search input")!;
      input.value = this._query;
      forceDetails = true;
    }

    this._renderStats();
    this._renderCabinet();
    this._renderBanner();
    this._renderResults();
    this._renderDetails(forceDetails);
  }

  private _renderStats(): void {
    const data = this._data!;
    const percent = data.total_capacity
      ? Math.round((data.occupied / data.total_capacity) * 100)
      : 0;
    this.shadowRoot!.querySelector(".stats")!.innerHTML = `
      <strong>${data.occupied}</strong> / ${data.total_capacity} ${this._t("occupied")}
      <div class="meter" role="progressbar" aria-valuenow="${percent}" aria-valuemin="0" aria-valuemax="100"><span style="width:${percent}%"></span></div>
      <div>${this._t("free", { count: data.available })}</div>`;
  }

  private _renderCabinet(): void {
    const data = this._data!;
    const searching = this._query.trim() !== "";
    const matchIds = new Set(searching ? this._matches().map((item) => item.id) : []);
    const cabinet = this.shadowRoot!.querySelector<HTMLElement>(".cabinet")!;
    cabinet.classList.toggle("searching", searching);
    cabinet.classList.toggle("moving", this._mode === "move");

    const shelves = data.shelf_capacities
      .map((capacity, index) => {
        const shelf = index + 1;
        const onShelf = data.items.filter((item) => item.shelf === shelf);
        const shelfHasMatch = onShelf.some((item) => matchIds.has(item.id));
        const slots = Array.from({ length: capacity }, (_, slotIndex) =>
          this._slotHtml({ shelf, slot: slotIndex + 1 }, matchIds),
        ).join("");
        return `
          <section class="shelf ${shelfHasMatch ? "has-match" : ""}" aria-label="${this._t("shelf", { shelf })}">
            <div class="shelf-head"><span>${this._t("shelf", { shelf })}</span><b>${onShelf.length} / ${capacity}</b></div>
            <div class="slots" style="--slots:${capacity}">${slots}</div>
            <div class="plank"></div>
          </section>`;
      })
      .join("");
    cabinet.innerHTML = `<div class="interior">${shelves}<div class="glass"></div></div>`;
  }

  private _slotHtml(position: Position, matchIds: Set<string>): string {
    const item = this._itemAt(position);
    const selected =
      this._selected?.shelf === position.shelf &&
      this._selected?.slot === position.slot;
    const location = this._t("location", position);
    const classes = [
      "slot",
      item ? "filled" : "empty",
      item && matchIds.has(item.id) ? "match" : "",
      selected ? "selected" : "",
      item && item.id === this._movingId ? "dragging" : "",
    ].join(" ");
    const data = `data-shelf="${position.shelf}" data-slot="${position.slot}"`;
    const number = `<span class="num">${position.slot}</span>`;
    if (!item) {
      return `<div role="button" tabindex="0" class="${classes}" ${data} aria-label="${location}, ${this._t("empty_position")}" title="${location}"><span class="hole">+</span>${number}</div>`;
    }
    const hue = hashHue(item.name);
    const style = `--glass:hsl(${hue} 42% 42%);--glass-dark:hsl(${hue} 45% 24%);--cap:hsl(${(hue + 40) % 360} 30% 72%)`;
    const pin = matchIds.has(item.id)
      ? `<span class="pin">${this._t("location_short", position)}</span>`
      : "";
    return `<div role="button" tabindex="0" class="${classes}" ${data} draggable="true" style="${style}"
        aria-label="${escapeHtml(item.name)}, ${location}" title="${escapeHtml(item.name)} · ${location}">
        ${pin}
        <span class="bottle"><span class="cap"></span><span class="neck"></span>
          <span class="body"><span class="label">${escapeHtml(monogram(item.name))}</span></span></span>
        <span class="caption">${escapeHtml(item.name)}</span>${number}</div>`;
  }

  private _renderBanner(): void {
    const slot = this.shadowRoot!.querySelector(".banner-slot")!;
    const item = this._movingId ? this._itemById(this._movingId) : undefined;
    slot.innerHTML =
      this._mode === "move" && item
        ? `<div class="banner">${this._t("move_hint", { name: item.name })}</div>`
        : "";
  }

  private _renderResults(): void {
    const slot = this.shadowRoot!.querySelector(".results-slot")!;
    const searching = this._query.trim() !== "";
    const matches = [...this._matches()].sort((a, b) =>
      searching
        ? a.shelf - b.shelf || a.slot - b.slot
        : a.name.localeCompare(b.name),
    );
    this.shadowRoot!.querySelector<HTMLElement>(".search .clear")!.hidden = !searching;
    const heading = searching
      ? this._t("matches", { count: matches.length })
      : `${this._t("inventory")} · ${matches.length}`;
    let list: string;
    if (!matches.length) {
      list = `<div class="muted">${
        searching ? this._t("no_matches", { query: this._query.trim() }) : this._t("empty_cabinet")
      }</div>`;
    } else {
      list = matches
        .map((item) => {
          const selected =
            this._selected?.shelf === item.shelf && this._selected?.slot === item.slot;
          return `<button class="result ${selected ? "selected" : ""}" data-item-id="${escapeHtml(item.id)}">
              <span class="r-name">${escapeHtml(item.name)}</span>
              <span class="chip">${this._t("location_short", item)}</span>
            </button>`;
        })
        .join("");
    }
    slot.innerHTML = `<div class="section-title"><span>${heading}</span></div><div class="results">${list}</div>`;
  }

  private _renderDetails(force: boolean): void {
    const slot = this.shadowRoot!.querySelector(".details-slot")!;
    const item = this._selected ? this._itemAt(this._selected) : undefined;
    // Incoming updates must not wipe what the user is typing.
    const key = JSON.stringify([
      this._mode,
      this._selected,
      this._mode === "edit" || this._mode === "add" ? item?.id : item,
      this._busy,
      this._actionError,
      this._config?.show_notes,
    ]);
    if (!force && key === this._detailsKey) {
      return;
    }
    this._detailsKey = key;
    const disabled = this._busy ? "disabled" : "";
    const error = this._actionError
      ? `<div class="error" role="alert">${escapeHtml(this._actionError)}</div>`
      : "";

    if (!this._selected) {
      slot.innerHTML = `<div class="details"><div class="muted">${this._t("hint")}</div>${error}</div>`;
      return;
    }
    const where = `<div class="where">${this._t("location", this._selected)}</div>`;

    if (!item || this._mode === "edit") {
      const isAdd = !item;
      slot.innerHTML = `
        <div class="details">
          ${isAdd ? `<h3>${this._t("empty_position")}</h3>` : ""}
          ${where}
          <form>
            <label>${this._t("name")}<input name="name" maxlength="100" required autocomplete="off" value="${escapeHtml(item?.name ?? "")}"></label>
            <label style="margin-top:8px">${this._t("notes")}<textarea name="notes" maxlength="1000">${escapeHtml(item?.notes ?? "")}</textarea></label>
          </form>
          ${error}
          <div class="actions">
            <button data-action="cancel" ${disabled}>${this._t("cancel")}</button>
            <button class="primary" data-action="${isAdd ? "add" : "save"}" ${disabled}>${this._t(isAdd ? "add" : "save")}</button>
          </div>
        </div>`;
      return;
    }

    const notes =
      this._config?.show_notes === false
        ? ""
        : item.notes
          ? `<div class="notes">${escapeHtml(item.notes)}</div>`
          : `<div class="muted">${this._t("no_notes")}</div>`;
    let actions: string;
    if (this._mode === "confirm-remove") {
      actions = `<div class="banner">${this._t("confirm_remove", { name: item.name })}</div>
        <div class="actions">
          <button data-action="cancel" ${disabled}>${this._t("cancel")}</button>
          <button class="danger primary" data-action="confirm-remove" ${disabled}>${this._t("confirm")}</button>
        </div>`;
    } else if (this._mode === "move") {
      actions = `<div class="actions"><button data-action="cancel" ${disabled}>${this._t("cancel")}</button></div>`;
    } else {
      actions = `<div class="actions">
          <button data-action="edit" ${disabled}>${this._t("edit")}</button>
          <button data-action="move" ${disabled}>${this._t("move")}</button>
          <button class="danger" data-action="remove" ${disabled}>${this._t("remove")}</button>
        </div>`;
    }
    slot.innerHTML = `<div class="details"><h3>${escapeHtml(item.name)}</h3>${where}${notes}${error}${actions}</div>`;
  }

  /* Events are delegated from the shell, so re-rendering never drops them. */
  private _attachShellListeners(): void {
    const root = this.shadowRoot!;
    const card = root.querySelector("ha-card")!;

    card.addEventListener("input", (event) => {
      const target = event.target as HTMLElement;
      if (target.matches(".search input")) {
        this._query = (target as HTMLInputElement).value;
        this._render();
        const first = this._query.trim() ? this._matches()[0] : undefined;
        if (first) {
          this._scrollToItem(first);
        }
      }
    });

    card.addEventListener("keydown", (event) => {
      const keyboard = event as KeyboardEvent;
      const target = keyboard.target as HTMLElement;
      if ((keyboard.key === "Enter" || keyboard.key === " ") && target.matches(".slot")) {
        keyboard.preventDefault();
        this._select({
          shelf: Number(target.dataset.shelf),
          slot: Number(target.dataset.slot),
        });
      } else if (keyboard.key === "Escape" && this._mode !== "view") {
        void this._onDetailsAction("cancel");
      } else if (keyboard.key === "Enter" && target.matches(".search input")) {
        const first = this._matches()[0];
        if (first && this._query.trim()) {
          this._selectItem(first);
        }
      } else if (
        keyboard.key === "Enter" &&
        target.matches(".details input") &&
        !keyboard.isComposing
      ) {
        keyboard.preventDefault();
        void this._onDetailsAction(this._mode === "edit" ? "save" : "add");
      }
    });

    card.addEventListener("click", (event) => {
      const target = event.target as HTMLElement;
      const slot = target.closest<HTMLElement>(".slot");
      if (slot) {
        this._select({
          shelf: Number(slot.dataset.shelf),
          slot: Number(slot.dataset.slot),
        });
        return;
      }
      const result = target.closest<HTMLElement>(".result");
      if (result) {
        const item = this._itemById(result.dataset.itemId ?? "");
        if (item) {
          this._selectItem(item);
        }
        return;
      }
      if (target.closest(".search .clear")) {
        const input = root.querySelector<HTMLInputElement>(".search input")!;
        input.value = "";
        this._query = "";
        this._render();
        input.focus();
        return;
      }
      const action = target.closest<HTMLElement>("[data-action]");
      if (action && !(action as HTMLButtonElement).disabled) {
        event.preventDefault();
        void this._onDetailsAction(action.dataset.action ?? "");
      }
    });

    card.addEventListener("dragstart", (event) => {
      const drag = event as DragEvent;
      const slot = (drag.target as HTMLElement).closest<HTMLElement>(".slot.filled");
      const item = slot && this._itemAt({
        shelf: Number(slot.dataset.shelf),
        slot: Number(slot.dataset.slot),
      });
      if (!slot || !item || !drag.dataTransfer) {
        return;
      }
      this._draggedId = item.id;
      drag.dataTransfer.effectAllowed = "move";
      drag.dataTransfer.setData("text/plain", item.name);
      slot.classList.add("dragging");
    });

    card.addEventListener("dragover", (event) => {
      const slot = (event.target as HTMLElement).closest<HTMLElement>(".slot");
      if (!slot || !this._draggedId) {
        return;
      }
      event.preventDefault();
      root.querySelectorAll(".drop-target").forEach((el) => {
        if (el !== slot) el.classList.remove("drop-target");
      });
      slot.classList.add("drop-target");
    });

    card.addEventListener("dragleave", (event) => {
      (event.target as HTMLElement).closest(".slot")?.classList.remove("drop-target");
    });

    card.addEventListener("drop", (event) => {
      const slot = (event.target as HTMLElement).closest<HTMLElement>(".slot");
      const itemId = this._draggedId;
      this._draggedId = undefined;
      if (!slot || !itemId) {
        return;
      }
      event.preventDefault();
      void this._moveTo(itemId, {
        shelf: Number(slot.dataset.shelf),
        slot: Number(slot.dataset.slot),
      });
    });

    card.addEventListener("dragend", () => {
      this._draggedId = undefined;
      root
        .querySelectorAll(".drop-target, .slot.dragging")
        .forEach((el) => el.classList.remove("drop-target", "dragging"));
    });
  }

  private _selectItem(item: BeverageItem): void {
    this._selected = { shelf: item.shelf, slot: item.slot };
    this._mode = "view";
    this._actionError = "";
    this._render(true);
    this._scrollToItem(item);
    this._scrollDetailsIntoView();
  }
}

declare global {
  interface Window {
    customCards?: Array<Record<string, unknown>>;
  }
}

if (!customElements.get(CARD_TAG)) {
  customElements.define(CARD_TAG, BeverageCellarCard);
  window.customCards = window.customCards ?? [];
  window.customCards.push({
    type: CARD_TAG,
    name: "Beverage Cellar",
    description:
      "Visual map of a non-alcoholic beverage cabinet: find, add, move and remove items.",
    preview: false,
    documentationURL: "https://github.com/chemelli74/ha-wine-cellar",
  });
}

export {};
