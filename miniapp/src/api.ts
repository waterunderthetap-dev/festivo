/** HTTP-клиент: каждый запрос подписан initData из Telegram.
 *
 * В режиме «только GitHub» (VITE_DATA_MODE=static) вместо HTTP работает
 * статический клиент: данные из data/*.json, заказы — через чат бота.
 */
import { ApiError } from "./errors";
import { inTelegram, tg } from "./tg";
import { staticApi } from "./apiStatic";
import type {
  AdminVenue,
  AdminVenueInput, AdminUser, EventItem, Lang, Me, Order, Promo, ScanResult, Stats, Subscription, Ticket, Venue } from "./types";

import { setStaticLang } from "./apiStatic";

const BASE = "";

let currentLang: Lang = "uz";
export function setApiLang(lang: Lang): void {
  currentLang = lang;
  setStaticLang(lang); // статический режим читает тот же язык
}

function headers(extra?: Record<string, string>): Record<string, string> {
  const result: Record<string, string> = { "X-Lang": currentLang, ...(extra ?? {}) };
  const initData = tg?.initData ?? "";
  if (initData) result["X-Init-Data"] = initData;
  // Локальный браузерный предпросмотр: backend разрешает это только при DEV_MODE=true
  const devUser = (import.meta.env.VITE_DEV_USER as string | undefined) ?? "";
  if (!inTelegram && devUser) result["X-Dev-User"] = devUser;
  return result;
}

export { ApiError } from "./errors";

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(BASE + path, {
    ...options,
    headers: headers(
      options.body instanceof FormData ? undefined : { "Content-Type": "application/json" },
    ),
  });
  if (!response.ok) {
    let message = "Ошибка запроса";
    let code = String(response.status);
    try {
      const body = await response.json();
      const detail = body?.detail;
      if (typeof detail === "string") message = detail;
      else if (detail?.message) {
        message = detail.message;
        code = detail.code ?? code;
      } else if (Array.isArray(detail) && detail[0]?.msg) message = detail[0].msg;
    } catch {
      /* тело не JSON — оставляем общий текст */
    }
    throw new ApiError(message, code);
  }
  return (await response.json()) as T;
}

const httpApi = {
  session: () =>
    request<{
      me: Me;
      settings: Record<string, unknown>;
      providers: string[];
      subscription: Subscription;
    }>("/api/auth/session", {
      method: "POST",
    }),

  venues: () => request<{ items: Venue[] }>("/api/venues"),
  checkSubscription: () => request<Subscription>("/api/auth/subscription", { method: "POST" }),
  adminVenues: () => request<{ items: AdminVenue[] }>("/api/admin/venues"),
  saveVenue: (payload: AdminVenueInput, id?: number) =>
    request<{ id: number }>(id ? `/api/admin/venues/${id}` : "/api/admin/venues", {
      method: id ? "PUT" : "POST",
      body: JSON.stringify(payload),
    }),
  deleteVenue: (id: number) => request<{ ok: boolean }>(`/api/admin/venues/${id}`, { method: "DELETE" }),

  events: (params: { q?: string; category?: string; featured?: boolean } = {}) => {
    const search = new URLSearchParams();
    if (params.q) search.set("q", params.q);
    if (params.category && params.category !== "all") search.set("category", params.category);
    if (params.featured) search.set("featured", "true");
    const qs = search.toString();
    return request<{ items: EventItem[] }>(`/api/events${qs ? `?${qs}` : ""}`);
  },

  event: (id: number) => request<EventItem>(`/api/events/${id}`),

  createOrder: (payload: {
    event_id: number;
    items: { ticket_type_id: number; qty: number }[];
    promo_code?: string | null;
    provider: string;
  }) =>
    request<{ order: Order; payment: { provider: string; url: string | null; instructions: string | null } }>(
      "/api/orders",
      { method: "POST", body: JSON.stringify(payload) },
    ),

  order: (id: number) => request<Order>(`/api/orders/${id}`),
  myOrders: () => request<{ items: Order[] }>("/api/orders/mine"),
  myTickets: () => request<{ items: Ticket[] }>("/api/tickets/mine"),

  uploadReceipt: (orderId: number, file: File) => {
    const form = new FormData();
    form.append("file", file);
    return request<{ status: string; order: Order }>(`/api/orders/${orderId}/receipt`, {
      method: "POST",
      body: form,
    });
  },

  scan: (token: string) =>
    request<ScanResult>("/api/scan", { method: "POST", body: JSON.stringify({ token }) }),

  support: (text: string) =>
    request<{ ok: boolean }>("/api/support", { method: "POST", body: JSON.stringify({ text }) }),

  // ---------------------------------------------------------------- админ
  stats: (days = 30) => request<Stats>(`/api/admin/stats?days=${days}`),
  adminEvents: () => request<{ items: EventItem[] }>("/api/admin/events"),
  createEvent: (payload: unknown) =>
    request<{ id: number; slug: string }>("/api/admin/events", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  updateEvent: (id: number, payload: unknown) =>
    request<{ ok: boolean }>(`/api/admin/events/${id}`, { method: "PUT", body: JSON.stringify(payload) }),
  setEventStatus: (id: number, status: string) =>
    request<{ ok: boolean }>(`/api/admin/events/${id}/status`, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    }),
  deleteEvent: (id: number) => request<{ ok: boolean }>(`/api/admin/events/${id}`, { method: "DELETE" }),
  duplicateEvent: (id: number) =>
    request<{ id: number }>(`/api/admin/events/${id}/duplicate`, { method: "POST" }),
  adminOrders: (status = "all", q = "") =>
    request<{ items: Order[] }>(
      `/api/admin/orders?status=${encodeURIComponent(status)}&q=${encodeURIComponent(q)}`,
    ),
  confirmOrder: (id: number) =>
    request<{ ok: boolean; order: Order }>(`/api/admin/orders/${id}/confirm`, {
      method: "POST",
      body: JSON.stringify({}),
    }),
  refundOrder: (id: number) =>
    request<{ ok: boolean; order: Order }>(`/api/admin/orders/${id}/refund`, {
      method: "POST",
      body: JSON.stringify({}),
    }),
  uploadMedia: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return request<{ url: string; kind: string; poster_url: string | null }>("/api/admin/media", {
      method: "POST",
      body: form,
    });
  },
  /** Загрузка с прогрессом: XHR, потому что fetch не умеет progress для upload. */
  uploadMediaWithProgress: (file: File, onProgress: (percent: number) => void) =>
    new Promise<{ url: string; kind: string; poster_url: string | null }>((resolve, reject) => {
      const xhr = new XMLHttpRequest();
      xhr.open("POST", "/api/admin/media");
      const initData = tg?.initData ?? "";
      if (initData) xhr.setRequestHeader("X-Init-Data", initData);
      const devUser = (import.meta.env.VITE_DEV_USER as string | undefined) ?? "";
      if (!inTelegram && devUser) xhr.setRequestHeader("X-Dev-User", devUser);
      xhr.setRequestHeader("X-Lang", currentLang);
      xhr.upload.onprogress = (event) => {
        if (event.lengthComputable) onProgress(Math.round((event.loaded / event.total) * 100));
      };
      xhr.onload = () => {
        try {
          const body = JSON.parse(xhr.responseText);
          if (xhr.status >= 200 && xhr.status < 300) resolve(body);
          else reject(new ApiError(body?.detail ?? "upload failed", String(xhr.status)));
        } catch {
          reject(new ApiError("upload failed", String(xhr.status)));
        }
      };
      xhr.onerror = () => reject(new ApiError("network error", "network"));
      const form = new FormData();
      form.append("file", file);
      xhr.send(form);
    }),

  settings: () => request<Record<string, unknown>>("/api/admin/settings"),
  saveSettings: (payload: unknown) =>
    request<Record<string, unknown>>("/api/admin/settings", { method: "PUT", body: JSON.stringify(payload) }),
  broadcast: (payload: unknown) =>
    request<{ ok: boolean; id: number }>("/api/admin/broadcast", { method: "POST", body: JSON.stringify(payload) }),
  broadcastList: () =>
    request<{ items: { id: number; text: string; segment: string; status: string; sent: number; failed: number; created_at: string }[] }>(
      "/api/admin/broadcast",
    ),
  adminUsers: (q = "") => request<{ items: AdminUser[] }>(`/api/admin/users?q=${encodeURIComponent(q)}`),
  setUserRole: (id: number, role: string) =>
    request<{ ok: boolean }>(`/api/admin/users/${id}/role`, { method: "POST", body: JSON.stringify({ role }) }),
  blockUser: (id: number, blocked: boolean) =>
    request<{ ok: boolean }>(`/api/admin/users/${id}/block?blocked=${blocked}`, { method: "POST", body: JSON.stringify({}) }),
  promos: () => request<{ items: Promo[] }>("/api/admin/promos"),
  createPromo: (payload: unknown) =>
    request<{ ok: boolean; id: number }>("/api/admin/promos", { method: "POST", body: JSON.stringify(payload) }),
  logs: () =>
    request<{ items: { id: number; user_id: number; action: string; payload: Record<string, unknown>; created_at: string }[] }>(
      "/api/admin/logs",
    ),
  exportCsvUrl: () => `${BASE}/api/admin/export.csv`,
};

const useStatic = (import.meta.env.VITE_DATA_MODE as string | undefined) === "static";

/** Один и тот же интерфейс для двух режимов: сервер и GitHub Pages. */
export const api = useStatic ? (staticApi as unknown as typeof httpApi) : httpApi;
