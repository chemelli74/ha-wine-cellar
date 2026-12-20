/* TypeScript source for Beverage Cellar Lovelace card.
 * Keep this file and the dependency-free browser build in sync.
 */
interface BeverageItem {
  id: string;
  name: string;
  shelf: number;
  slot: number;
  notes?: string;
}

interface BeverageCabinetConfig {
  title?: string;
  config_entry_id: string;
  show_notes?: boolean;
}

interface HomeAssistantLike {
  callWS<T = any>(message: Record<string, unknown>): Promise<T>;
}

class BeverageCellarCard extends HTMLElement {
  private _items: BeverageItem[] = [];
  private _query = "";
  private _loading = false;
  private _error = "";
  private _hass?: HomeAssistantLike;
  private _config?: Required<BeverageCabinetConfig>;
  private _loaded = false;

  constructor() {
    super();
    this.attachShadow({ mode: "open" });
  }

  setConfig(config: BeverageCabinetConfig): void {
    if (!config?.config_entry_id) {
      throw new Error("Please define config_entry_id for Beverage Cellar.");
    }
    this._config = {
      title: config.title || "Beverage cabinet",
      config_entry_id: config.config_entry_id,
      show_notes: config.show_notes !== false,
    };
    this._render();
  }

  set hass(hass: HomeAssistantLike) {
    this._hass = hass;
    if (this._config && !this._loaded) {
      this._loaded = true;
      void this._search();
    }
  }

  getCardSize(): number { return 6; }

  private async _search(): Promise<void> {
    if (!this._hass || !this._config) return;
    this._loading = true;
    this._error = "";
    this._render();
    try {
      const result = await this._hass.callWS<any>({
        type: "call_service",
        domain: "beverage_cellar",
        service: "search_items",
        service_data: { config_entry_id: this._config.config_entry_id, query: this._query },
        return_response: true,
      });
      this._items = result?.response?.items || result?.items || [];
    } catch (err: any) {
      this._error = err?.message || "Unable to load the inventory.";
    } finally {
      this._loading = false;
      this._render();
    }
  }

  private _escape(value: unknown): string {
    return String(value ?? "").replace(/[&<>"']/g, (char) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    })[char]);
  }

  private _render(): void {
    // The complete renderer is shared with the checked-in browser build.
    // See www/beverage-cellar-card.js for the dependency-free runtime bundle.
  }
}

