/** Клиент режима «только GitHub»: данные из data/*.json, заказы — в чате бота.
 *
 * Здесь нет сервера: события, локации и настройки лежат статикой рядом с
 * приложением на GitHub Pages. Всё, что требует записи (заказ, оплата, билет),
 * уходит в бота через deep-link, поэтому токен никогда не попадает в браузер.
 */
import { ApiError } from "./errors";
import { openBot, tg } from "./tg";
import type { EventItem, Lang, Me, Order, Subscription, Ticket, Venue } from "./types";

const BASE = import.meta.env.BASE_URL ?? "/";
const ORDERS_KEY = "festivo.orders.v1";

let currentLang: Lang = "uz";
export function setStaticLang(lang: Lang): void {
  currentLang = lang;
}

type Dict = Record<string, string>;

interface RawTicketType {
  id: number;
  title: Dict;
  price: number;
  price_regular?: number;
  is_early?: boolean;
  early_until?: string | null;
  currency: string;
  available: number;
  quantity: number;
  max_per_user: number;
  is_active: boolean;
}

interface RawEvent {
  id: number;
  slug: string;
  category: string;
  title: Dict;
  description: Dict;
  program: Dict;
  tips?: Dict;
  address_i18n?: Dict;
  venue_name: string | null;
  address: string | null;
  lat: number | null;
  lng: number | null;
  starts_at: string;
  ends_at: string | null;
  status: "draft" | "published" | "hidden";
  cover_url: string | null;
  gallery: string[];
  video_url: string | null;
  currency: string;
  is_featured: boolean;
  ticket_types: RawTicketType[];
}

interface RawVenue {
  id: number;
  name: string;
  city: string | null;
  address: string | null;
  lat: number | null;
  lng: number | null;
  cover_url: string | null;
  description: Dict;
  address_i18n?: Dict;
  is_pinned: boolean;
}

/** Картинки лежат в репозитории рядом с приложением: img/x.webp -> /festivo/img/x.webp. */
function asset(path: string | null | undefined): string | null {
  if (!path) return null;
  if (/^(https?:)?\/\//.test(path) || path.startsWith("data:")) return path;
  return `${BASE}${path.replace(/^\//, "")}`;
}

function pick(dict: Dict | undefined, lang: Lang): string {
  if (!dict) return "";
  return dict[lang] || dict.ru || dict.uz || dict.en || "";
}


/** Удалённые в админке id: прячем сразу, не дожидаясь коммита бота и пересборки Pages. */
interface RemoteTicket {
  code: string;
  buyer: number;
  event_id: number;
  event_title?: string;
  starts_at?: string | null;
  venue_name?: string | null;
  address?: string | null;
  cover_url?: string | null;
  type_title?: string;
  qr_url?: string;
  status?: string;
}

const HIDDEN_KEY = "zm_hidden";
function readHidden(): { events: number[]; venues: number[] } {
  try {
    const raw = JSON.parse(localStorage.getItem(HIDDEN_KEY) ?? "{}") as { events?: number[]; venues?: number[] };
    return { events: raw.events ?? [], venues: raw.venues ?? [] };
  } catch {
    return { events: [], venues: [] };
  }
}
export function hideLocally(kind: "events" | "venues", id: number) {
  const hidden = readHidden();
  if (!hidden[kind].includes(id)) hidden[kind].push(id);
  localStorage.setItem(HIDDEN_KEY, JSON.stringify(hidden));
}

async function loadJson<T>(name: string): Promise<T> {
  const response = await fetch(`${BASE}data/${name}.json`, { cache: "no-store" });
  if (!response.ok) throw new ApiError(`Не найден data/${name}.json`, "data");
  return (await response.json()) as T;
}

function toEvent(raw: RawEvent, lang: Lang): EventItem {
  const types = (raw.ticket_types ?? []).filter((t) => t.is_active);
  const prices = types.filter((t) => t.available > 0).map((t) => t.price);
  const allPrices = prices.length ? prices : types.map((t) => t.price);
  return {
    id: raw.id,
    slug: raw.slug,
    title: pick(raw.title, lang),
    description: pick(raw.description, lang),
    program: pick(raw.program, lang),
    category: raw.category,
    venue_name: raw.venue_name,
    address: pick(raw.address_i18n, lang) || raw.address,
    lat: raw.lat,
    lng: raw.lng,
    starts_at: raw.starts_at,
    ends_at: raw.ends_at,
    status: raw.status,
    cover_url: asset(raw.cover_url),
    gallery: (raw.gallery ?? []).map((item) => asset(item) as string),
    tips: pick(raw.tips, lang),
    video_url: raw.video_url,
    currency: raw.currency,
    is_featured: raw.is_featured,
    min_price: allPrices.length ? Math.min(...allPrices) : null,
    available_total: types.reduce((sum, t) => sum + t.available, 0),
    title_i18n: raw.title,
    description_i18n: raw.description,
    program_i18n: raw.program,
    ticket_types: types.map((t) => ({
      id: t.id,
      title: pick(t.title, lang),
      price: t.price,
      price_regular: t.price_regular,
      is_early: t.is_early,
      early_until: t.early_until ?? null,
      currency: t.currency,
      available: t.available,
      quantity: t.quantity,
      max_per_user: t.max_per_user,
      is_active: t.is_active,
      sale_start: null,
      sale_end: null,
    })),
  };
}

/** Telegram ID владельца/админа из data/settings.json (список публичный, права проверяет бот). */
export function adminIds(settings: Record<string, unknown> | null): number[] {
  const raw = (settings?.admin_ids ?? []) as unknown;
  const list = Array.isArray(raw) ? raw : [];
  return list.map((value) => Number(value)).filter((value) => Number.isFinite(value) && value > 0);
}

export function scannerIds(settings: Record<string, unknown> | null): number[] {
  const raw = (settings?.scanner_ids ?? []) as unknown;
  const list = Array.isArray(raw) ? raw : [];
  return list.map((value) => Number(value)).filter((value) => Number.isFinite(value) && value > 0);
}

function meFromTelegram(settings: Record<string, unknown> | null = null): Me {
  const user = tg?.initDataUnsafe?.user;
  // локальный предпросмотр в браузере: имя из переменных сборки
  const previewName = (import.meta.env.VITE_DEV_NAME as string | undefined) ?? null;
  const previewHandle = (import.meta.env.VITE_DEV_HANDLE as string | undefined) ?? null;
  const id = user?.id ?? Number((import.meta.env.VITE_DEV_ID as string | undefined) ?? 0);
  const isAdmin = id > 0 && adminIds(settings).includes(id);
  const isScanner = isAdmin || (id > 0 && scannerIds(settings).includes(id));
  return {
    id,
    username: user?.username ?? previewHandle,
    first_name: user?.first_name ?? previewName,
    last_name: null,
    language: currentLang,
    role: isAdmin ? "owner" : "user",
    is_admin: isAdmin,
    is_staff: isScanner,
    is_scanner: isScanner,
    avatar: (user as { photo_url?: string } | undefined)?.photo_url ?? null,
  };
}


/** Билет, купленный в чате бота, попадает в приложение ссылкой ?startapp=t<заказ>_<событие>_<кол>_<код>.
 * QR-картинку присылает бот: у статики нет сервера, который её нарисует. */
function startParam(): string {
  const fromSdk = tg?.initDataUnsafe?.start_param ?? "";
  if (fromSdk) return fromSdk;
  try {
    const url = new URL(window.location.href);
    return url.searchParams.get("tgWebAppStartParam") ?? url.searchParams.get("startapp") ?? "";
  } catch {
    return "";
  }
}

let adoptOnce: Promise<void> | null = null;

/** Два вызова session() подряд не должны задваивать билет. */
function adoptStartParam(): Promise<void> {
  if (!adoptOnce) adoptOnce = adoptStartParamOnce();
  return adoptOnce;
}

async function adoptStartParamOnce(): Promise<void> {
  const param = startParam();
  if (!param.startsWith("t")) return;
  const [rawOrder, rawEvent, rawQty, code] = param.slice(1).split("_");
  if (!rawOrder || !rawEvent || !code) return;
  const orders = readOrders();
  if (orders.some((order) => order.tickets.some((ticket) => ticket.token === code))) return;
  let event: EventItem | null = null;
  try {
    event = await staticApi.event(Number(rawEvent));
  } catch {
    event = null;
  }
  const qty = Number(rawQty) || 1;
  const ticket: Ticket = {
    id: Number(rawOrder) % 100000,
    token: code,
    status: "active",
    event_id: Number(rawEvent),
    event_title: event?.title ?? "",
    event_starts_at: event?.starts_at ?? null,
    venue_name: event?.venue_name ?? null,
    address: event?.address ?? null,
    cover_url: event?.cover_url ?? null,
    ticket_type: "",
    qr_url: "",
    used_at: null,
  };
  const order: Order = {
    id: Number(rawOrder) % 1000000,
    status: "paid",
    subtotal: 0,
    discount: 0,
    total: 0,
    currency: event?.currency ?? "UZS",
    provider: "manual",
    promo_code: null,
    receipt_url: null,
    expires_at: null,
    created_at: new Date().toISOString(),
    paid_at: new Date().toISOString(),
    event_id: Number(rawEvent),
    items: event ? [{ ticket_type_id: 0, title: "", qty, unit_price: 0, total: 0 }] : [],
    tickets: [ticket],
  };
  writeOrders([order, ...orders]);
}

function readOrders(): Order[] {
  try {
    const raw = localStorage.getItem(ORDERS_KEY);
    return raw ? (JSON.parse(raw) as Order[]) : [];
  } catch {
    return [];
  }
}

function writeOrders(orders: Order[]): void {
  try {
    localStorage.setItem(ORDERS_KEY, JSON.stringify(orders.slice(0, 40)));
  } catch {
    /* приватный режим — заказ всё равно уйдёт в бота */
  }
}

/** Компактный код заказа для deep-link: o<event>-<type>x<qty>... (лимит Telegram 64 символа). */
export function orderPayload(eventId: number, items: { ticket_type_id: number; qty: number }[]): string {
  const parts = items
    .filter((item) => item.qty > 0)
    .slice(0, 4)
    .map((item) => `${item.ticket_type_id}x${item.qty}`)
    .join("_");
  return `o${eventId}-${parts}`.slice(0, 64);
}

export const staticApi = {
  async session() {
    const [settings, events] = await Promise.all([
      loadJson<Record<string, unknown>>("settings"),
      loadJson<RawEvent[]>("events"),
    ]);
    await adoptStartParam();
    const subscription: Subscription = { required: false, all_joined: true, unverified: false, channels: [] };
    const merged: Record<string, unknown> = { ...settings, mode: "bot", enabled_providers: ["manual"] };
    return {
      me: meFromTelegram(settings),
      settings: merged,
      providers: ["manual"],
      subscription,
      events_total: events.length,
    };
  },

  async venues() {
    const [raw, events] = await Promise.all([loadJson<RawVenue[]>("venues"), loadJson<RawEvent[]>("events")]);
    const hiddenVenues = readHidden().venues;
    const items: Venue[] = raw
      .filter((venue) => !hiddenVenues.includes(venue.id))
      .map((venue) => ({
      id: venue.id,
      name: venue.name,
      city: venue.city,
      address: pick(venue.address_i18n, currentLang) || venue.address,
      lat: venue.lat,
      lng: venue.lng,
      cover_url: asset(venue.cover_url),
      description: pick(venue.description, currentLang),
      is_pinned: venue.is_pinned,
      events_count: events.filter((event) => event.venue_name === venue.name).length,
      map_url:
        venue.lat !== null && venue.lng !== null ? `https://maps.google.com/?q=${venue.lat},${venue.lng}` : null,
    }));
    return { items: items.sort((a, b) => Number(b.is_pinned) - Number(a.is_pinned)) };
  },

  async events(params: { q?: string; category?: string; featured?: boolean } = {}) {
    const raw = await loadJson<RawEvent[]>("events");
    const hiddenEvents = readHidden().events;
    const query = (params.q ?? "").trim().toLowerCase();
    const items = raw
      .filter((event) => event.status === "published" && !hiddenEvents.includes(event.id))
      .filter((event) => !params.category || params.category === "all" || event.category === params.category)
      .filter((event) => !params.featured || event.is_featured)
      .filter((event) => {
        if (!query) return true;
        const haystack = `${pick(event.title, currentLang)} ${event.venue_name ?? ""} ${event.address ?? ""}`.toLowerCase();
        return haystack.includes(query);
      })
      .map((event) => toEvent(event, currentLang))
      .sort((a, b) => new Date(a.starts_at).getTime() - new Date(b.starts_at).getTime());
    return { items };
  },

  async event(id: number) {
    const raw = await loadJson<RawEvent[]>("events");
    const found = raw.find((event) => event.id === id);
    if (!found) throw new ApiError("Событие не найдено", "404");
    return toEvent(found, currentLang);
  },

  async createOrder(payload: {
    event_id: number;
    items: { ticket_type_id: number; qty: number }[];
    promo_code?: string | null;
    provider: string;
  }) {
    const event = await staticApi.event(payload.event_id);
    const items = payload.items.map((item) => {
      const type = event.ticket_types.find((t) => t.id === item.ticket_type_id);
      const price = type?.price ?? 0;
      return {
        ticket_type_id: item.ticket_type_id,
        title: type?.title ?? "",
        qty: item.qty,
        unit_price: price,
        total: price * item.qty,
      };
    });
    const subtotal = items.reduce((sum, item) => sum + item.total, 0);
    const order: Order = {
      id: Date.now() % 1000000,
      status: "review",
      subtotal,
      discount: 0,
      total: subtotal,
      currency: event.currency,
      provider: "manual",
      promo_code: payload.promo_code ?? null,
      receipt_url: null,
      expires_at: null,
      created_at: new Date().toISOString(),
      paid_at: null,
      event_id: event.id,
      items,
      tickets: [],
    };
    writeOrders([order, ...readOrders()]);

    // заказ уходит боту: он покажет карту, примет подтверждение и пришлёт QR-билет
    const settings = await staticApi.session();
    const bot = settings.settings.bot_username as string | undefined;
    if (bot) openBot(bot, orderPayload(payload.event_id, payload.items));

    return {
      order,
      payment: {
        provider: "manual",
        url: null,
        instructions: (settings.settings.payments_note as string | null) ?? null,
      },
    };
  },

  async order(id: number) {
    const found = readOrders().find((order) => order.id === id);
    if (!found) throw new ApiError("Заказ не найден", "404");
    return found;
  },

  async myOrders() {
    return { items: readOrders() };
  },

  async myTickets() {
    const local: Ticket[] = readOrders().flatMap((order) => order.tickets);
    const buyer = meFromTelegram().id;
    let remote: Ticket[] = [];
    if (buyer) {
      try {
        const issued = await loadJson<RemoteTicket[]>("tickets");
        remote = (Array.isArray(issued) ? issued : [])
          .filter((row) => Number(row.buyer) === buyer)
          .map((row, index) => ({
            id: 100000 + index,  // свой диапазон: иначе ключи совпадают с локальными билетами и React склеивает карточки
            token: row.code,
            status: (row.status as Ticket["status"]) ?? "active",
            event_id: Number(row.event_id ?? 0),
            event_title: row.event_title ?? "",
            event_starts_at: row.starts_at ?? null,
            venue_name: row.venue_name ?? null,
            address: row.address ?? null,
            cover_url: asset(row.cover_url ?? null),
            ticket_type: row.type_title ?? "",
            qr_url: row.qr_url ?? "",
            used_at: null,
          }));
      } catch {
        /* файла ещё нет — показываем только локальные билеты */
      }
    }
    const seen = new Set(local.map((ticket) => ticket.token));
    return { items: [...local, ...remote.filter((ticket) => !seen.has(ticket.token))] };
  },

  async checkSubscription(): Promise<Subscription> {
    // подписку проверяет бот перед показом кнопки Mini App
    return { required: false, all_joined: true, unverified: false, channels: [] };
  },

  // ---- админка: читаем файлы как есть, включая скрытые и черновики
  async adminEvents() {
    return loadJson<RawEvent[]>("events");
  },

  async adminVenues() {
    return loadJson<RawVenue[]>("venues");
  },

  async adminSettings() {
    return loadJson<Record<string, unknown>>("settings");
  },

  async support(): Promise<{ ok: boolean }> {
    throw new ApiError("Напишите нам в чат бота", "gh_mode");
  },

  async uploadReceipt(): Promise<never> {
    throw new ApiError("Чек отправьте в чат бота", "gh_mode");
  },

  async scan(): Promise<never> {
    throw new ApiError("Проверка билетов — командой /check в боте", "gh_mode");
  },
};
