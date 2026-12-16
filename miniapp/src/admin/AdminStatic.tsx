/** Админка без сервера: правка событий, локаций и настроек по Telegram ID.
 *
 * Читает data/*.json напрямую, а сохранение отправляет боту через web_app_data.
 * Бот (GitHub Actions) проверяет ID, пишет файлы в репозиторий и подтверждает
 * в чате. Поэтому пароля нет, а токенов в браузере тоже нет.
 */
import { useEffect, useState } from "react";

import { hideLocally } from "../apiStatic";

import { staticApi } from "../apiStatic";
import { Button } from "../components/Button";
import { ScreenHeader } from "../components/ScreenHeader";
import { Skeleton } from "../components/Skeleton";
import { haptic, sendData } from "../tg";
import { useStore } from "../store";

type Dict = Record<string, string>;
const LIMIT = 3800; // Telegram не принимает web_app_data длиннее 4096 байт

interface RawTicketType {
  id: number;
  title: Dict;
  price: number;
  available: number;
  quantity: number;
}

interface RawEvent {
  id: number;
  slug: string;
  category: string;
  title: Dict;
  description: Dict;
  venue_name: string | null;
  address: string | null;
  starts_at: string;
  status: string;
  cover_url: string | null;
  video_url: string | null;
  is_featured: boolean;
  ticket_types: RawTicketType[];
}

interface RawVenue {
  id: number;
  name: string;
  city: string | null;
  address: string | null;
  cover_url: string | null;
  is_pinned: boolean;
  description: Dict;
}

type Tab = "events" | "venues" | "settings";

interface EventForm {
  id: number;
  title: Dict;
  description: Dict;
  category: string;
  starts_at: string;
  venue_name: string;
  address: string;
  cover_url: string;
  video_url: string;
  price: number;
  types: { id: number; price: number }[];
  is_featured: boolean;
}

const CATEGORIES = ["festival", "concert", "conference", "party"];

function toForm(event: RawEvent): EventForm {
  return {
    id: event.id,
    title: { ...event.title },
    description: { ...event.description },
    category: event.category,
    starts_at: event.starts_at.slice(0, 16),
    venue_name: event.venue_name ?? "",
    address: event.address ?? "",
    cover_url: event.cover_url ?? "",
    video_url: event.video_url ?? "",
    price: event.ticket_types?.[0]?.price ?? 0,
    types: (event.ticket_types ?? []).map((type) => ({ id: type.id, price: type.price })),
    is_featured: event.is_featured,
  };
}

function emptyForm(): EventForm {
  return {
    id: 0,
    title: {},
    description: {},
    category: "festival",
    starts_at: "",
    venue_name: "",
    address: "",
    cover_url: "",
    video_url: "",
    price: 0,
    types: [],
    is_featured: false,
  };
}

/** Отправка правки боту. Возвращает текст ошибки или null. */
function push(op: string, body: Record<string, unknown>): string | null {
  const payload = JSON.stringify({ v: 1, op, ...body });
  if (payload.length > LIMIT) return "too_big";
  if (!sendData(payload)) return "no_telegram";
  return null;
}

export function AdminStatic() {
  const { t, lang, me } = useStore();
  const [tab, setTab] = useState<Tab>("events");
  const [events, setEvents] = useState<RawEvent[] | null>(null);
  const [venues, setVenues] = useState<RawVenue[] | null>(null);
  const [form, setForm] = useState<EventForm | null>(null);
  // Подтверждение удаления: второй тап вместо window.confirm, который в Telegram не показывается
  const [confirmDel, setConfirmDel] = useState<string | null>(null);
  const [venueForm, setVenueForm] = useState<RawVenue | null>(null);
  const [note, setNote] = useState<string | null>(null);
  const [settings, setSettings] = useState<Record<string, unknown> | null>(null);

  useEffect(() => {
    void (async () => {
      const [rawEvents, rawVenues, rawSettings] = await Promise.all([
        staticApi.adminEvents(),
        staticApi.adminVenues(),
        staticApi.adminSettings(),
      ]);
      setEvents(rawEvents);
      setVenues(rawVenues);
      setSettings(rawSettings);
    })();
  }, []);

  if (!me?.is_admin) {
    return (
      <div className="safe-bottom px-4 pt-2">
        <ScreenHeader title={t("ad.title")} />
        <p className="glass mt-4 p-4 text-[15px]">{t("ad.noAccess")}</p>
      </div>
    );
  }

  const langLabel = (value: Dict) => value?.ru || value?.uz || value?.[lang] || "—";

  const submit = (op: string, body: Record<string, unknown>) => {
    const error = push(op, body);
    if (error === "too_big") setNote(t("ad.tooBig"));
    else if (error === "no_telegram") setNote(t("ad.noTelegram"));
    else {
      haptic.success();
      setNote(t("ad.sent"));
    }
  };

  const saveEvent = () => {
    if (!form) return;
    const event: Record<string, unknown> = {
      id: form.id || undefined,
      category: form.category,
      title: Object.fromEntries(Object.entries(form.title).filter(([, v]) => v?.trim())),
      description: Object.fromEntries(Object.entries(form.description).filter(([, v]) => v?.trim())),
      starts_at: form.starts_at ? new Date(form.starts_at).toISOString() : "",
      venue_name: form.venue_name || undefined,
      address: form.address || undefined,
      cover_url: form.cover_url || undefined,
      video_url: form.video_url || undefined,
      is_featured: form.is_featured,
      ticket_types:
        form.types.length > 0
          ? form.types.map((type, index) => (index === 0 ? { id: type.id, price: Number(form.price) || 0 } : { id: type.id, price: type.price }))
          : [{ id: 1, title: { ru: "Standard", uz: "Standard" }, price: Number(form.price) || 0 }],
    };
    submit("event.save", { event });
    setForm(null);
  };

  const saveVenue = () => {
    if (!venueForm) return;
    submit("venue.save", {
      venue: {
        id: venueForm.id || undefined,
        name: venueForm.name,
        city: venueForm.city ?? undefined,
        address: venueForm.address ?? undefined,
        cover_url: venueForm.cover_url ?? undefined,
        is_pinned: venueForm.is_pinned,
      },
    });
    setVenueForm(null);
  };

  const field = (label: string, value: string, onChange: (v: string) => void, placeholder = "") => (
    <label className="mb-3 block">
      <span className="mb-1 block text-[13px] text-[color:var(--muted)]">{label}</span>
      <input value={value} onChange={(event) => onChange(event.target.value)} placeholder={placeholder} className="field" />
    </label>
  );

  // ---------------------------------------------------------------- форма события
  if (form) {
    return (
      <div className="safe-bottom px-4 pt-2">
        <ScreenHeader title={form.id ? t("common.edit") : t("ad.newEvent")} />
        {field(t("ad.nameRu"), form.title.ru ?? "", (v) => setForm({ ...form, title: { ...form.title, ru: v } }))}
        {field(t("ad.nameUz"), form.title.uz ?? "", (v) => setForm({ ...form, title: { ...form.title, uz: v } }))}
        <label className="mb-3 block">
          <span className="mb-1 block text-[13px] text-[color:var(--muted)]">{t("ad.descRu")}</span>
          <textarea
            value={form.description.ru ?? ""}
            onChange={(event) => setForm({ ...form, description: { ...form.description, ru: event.target.value } })}
            rows={3}
            className="field resize-none"
          />
        </label>
        <label className="mb-3 block">
          <span className="mb-1 block text-[13px] text-[color:var(--muted)]">{t("ad.descUz")}</span>
          <textarea
            value={form.description.uz ?? ""}
            onChange={(event) => setForm({ ...form, description: { ...form.description, uz: event.target.value } })}
            rows={3}
            className="field resize-none"
          />
        </label>
        <label className="mb-3 block">
          <span className="mb-1 block text-[13px] text-[color:var(--muted)]">{t("ad.category")}</span>
          <select value={form.category} onChange={(event) => setForm({ ...form, category: event.target.value })} className="field">
            {CATEGORIES.map((item) => (
              <option key={item} value={item}>
                {item}
              </option>
            ))}
          </select>
        </label>
        <label className="mb-3 block">
          <span className="mb-1 block text-[13px] text-[color:var(--muted)]">{t("ad.when")}</span>
          <input
            type="datetime-local"
            value={form.starts_at}
            onChange={(event) => setForm({ ...form, starts_at: event.target.value })}
            className="field"
          />
        </label>
        {field(t("ad.venue"), form.venue_name, (v) => setForm({ ...form, venue_name: v }))}
        {field(t("ad.address"), form.address, (v) => setForm({ ...form, address: v }))}
        {field(t("ad.price"), String(form.price), (v) => setForm({ ...form, price: Number(v.replace(/\D/g, "")) || 0 }), "150000")}
        {field(t("ad.cover"), form.cover_url, (v) => setForm({ ...form, cover_url: v }), "https://…jpg")}
        {field(t("ad.video"), form.video_url, (v) => setForm({ ...form, video_url: v }), "https://…mp4")}
        <label className="mb-4 flex items-center justify-between gap-3 rounded-2xl bg-white/5 p-3">
          <span className="text-[15px]">{t("ad.featured")}</span>
          <input
            type="checkbox"
            checked={form.is_featured}
            onChange={(event) => setForm({ ...form, is_featured: event.target.checked })}
            className="h-6 w-6 accent-[var(--accent)]"
          />
        </label>
        <Button full onClick={saveEvent}>
          {t("common.save")}
        </Button>
        <p className="mt-2 text-[12px] leading-relaxed text-[color:var(--muted)]">{t("ad.syncHint")}</p>
        <div className="mt-3">
          <Button full variant="glass" onClick={() => setForm(null)}>
            {t("common.cancel")}
          </Button>
        </div>
        {note && <p className="mt-3 text-center text-[13px] text-[color:var(--muted)]">{note}</p>}
      </div>
    );
  }

  // ---------------------------------------------------------------- форма локации
  if (venueForm) {
    return (
      <div className="safe-bottom px-4 pt-2">
        <ScreenHeader title={venueForm.id ? t("common.edit") : t("ad.newVenue")} />
        {field(t("ad.nameRu"), venueForm.name, (v) => setVenueForm({ ...venueForm, name: v }))}
        {field(t("ad.address"), venueForm.address ?? "", (v) => setVenueForm({ ...venueForm, address: v }))}
        {field(t("ad.cover"), venueForm.cover_url ?? "", (v) => setVenueForm({ ...venueForm, cover_url: v }), "https://…jpg")}
        <label className="mb-4 flex items-center justify-between gap-3 rounded-2xl bg-white/5 p-3">
          <span className="text-[15px]">{t("ad.pinned")}</span>
          <input
            type="checkbox"
            checked={venueForm.is_pinned}
            onChange={(event) => setVenueForm({ ...venueForm, is_pinned: event.target.checked })}
            className="h-6 w-6 accent-[var(--accent)]"
          />
        </label>
        <Button full onClick={saveVenue}>
          {t("common.save")}
        </Button>
        <p className="mt-2 text-[12px] leading-relaxed text-[color:var(--muted)]">{t("ad.syncHint")}</p>
        <div className="mt-3">
          <Button full variant="glass" onClick={() => setVenueForm(null)}>
            {t("common.cancel")}
          </Button>
        </div>
      </div>
    );
  }

  return (
    <div className="safe-bottom px-4 pt-2">
      <ScreenHeader title={t("ad.title")} />

      <div className="mb-4 flex gap-2 overflow-x-auto pb-1">
        {(["events", "venues", "settings"] as Tab[]).map((item) => (
          <button
            key={item}
            onClick={() => {
              haptic.select();
              setTab(item);
            }}
            className="press shrink-0 rounded-full px-4 py-2 text-[14px] font-medium"
            style={
              tab === item
                ? { background: "var(--accent)", color: "#fff" }
                : { background: "rgba(255,255,255,0.08)", color: "var(--text)" }
            }
          >
            {t(`ad.${item}`)}
          </button>
        ))}
      </div>

      {tab === "events" && (
        <>
          <div className="mb-3">
            <Button full onClick={() => setForm(emptyForm())}>
              + {t("ad.newEvent")}
            </Button>
          </div>
          {!events && <Skeleton className="h-24 w-full" />}
          <div className="space-y-2">
            {events?.map((event) => (
              <div key={event.id} className="glass p-4">
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <p className="truncate text-[16px] font-semibold">{langLabel(event.title)}</p>
                    <p className="mt-1 text-[13px] text-[color:var(--muted)]">
                      {event.starts_at.slice(0, 10)} · {event.status} · {event.ticket_types?.[0]?.price ?? 0} UZS
                    </p>
                  </div>
                  {event.is_featured && <span className="text-[18px]">★</span>}
                </div>
                <div className="mt-3 flex flex-wrap gap-2">
                  <button
                    onClick={() => setForm(toForm(event))}
                    className="press rounded-full bg-white/10 px-3 py-1.5 text-[13px]"
                  >
                    {t("common.edit")}
                  </button>
                  <button
                    onClick={() => submit("event.status", { id: event.id, status: event.status === "published" ? "hidden" : "published" })}
                    className="press rounded-full bg-white/10 px-3 py-1.5 text-[13px]"
                  >
                    {event.status === "published" ? t("ad.hide") : t("ad.publish")}
                  </button>
                  <button
                    onClick={() => {
                      const key = `event:${event.id}`;
                      if (confirmDel !== key) {
                        setConfirmDel(key);
                        return;
                      }
                      setConfirmDel(null);
                      hideLocally("events", event.id);
                      setEvents((prev) => (prev ? prev.filter((item) => item.id !== event.id) : prev));
                      submit("event.delete", { id: event.id });
                    }}
                    className="press rounded-full bg-red-500/15 px-3 py-1.5 text-[13px] text-red-400"
                  >
                    {confirmDel === `event:${event.id}` ? t("admin.confirmDelete") : t("common.delete")}
                  </button>
                  {confirmDel === `event:${event.id}` && (
                    <button
                      onClick={() => setConfirmDel(null)}
                      className="press rounded-full bg-white/10 px-3 py-1.5 text-[13px] text-[color:var(--muted)]"
                    >
                      {t("common.cancel")}
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        </>
      )}

      {tab === "venues" && (
        <>
          <div className="mb-3">
            <Button full onClick={() => setVenueForm({ id: 0, name: "", city: null, address: null, cover_url: null, is_pinned: false, description: {} })}>
              + {t("ad.newVenue")}
            </Button>
          </div>
          {!venues && <Skeleton className="h-20 w-full" />}
          <div className="space-y-2">
            {venues?.map((venue) => (
              <div key={venue.id} className="glass flex items-center justify-between gap-3 p-4">
                <div className="min-w-0">
                  <p className="truncate text-[16px] font-semibold">
                    {venue.is_pinned ? "📌 " : ""}
                    {venue.name}
                  </p>
                  <p className="truncate text-[13px] text-[color:var(--muted)]">{venue.address ?? "—"}</p>
                </div>
                <div className="flex shrink-0 items-center gap-2">
                  <button
                    onClick={() => setVenueForm({ ...venue, description: venue.description ?? {} })}
                    className="press rounded-full bg-white/10 px-3 py-1.5 text-[13px]"
                  >
                    {t("common.edit")}
                  </button>
                  <button
                    onClick={() => {
                      const key = `venue:${venue.id}`;
                      if (confirmDel !== key) {
                        setConfirmDel(key);
                        return;
                      }
                      setConfirmDel(null);
                      hideLocally("venues", venue.id);
                      setVenues((prev) => (prev ? prev.filter((item) => item.id !== venue.id) : prev));
                      submit("venue.delete", { id: venue.id });
                    }}
                    className="press rounded-full bg-red-500/15 px-3 py-1.5 text-[13px] text-red-400"
                  >
                    {confirmDel === `venue:${venue.id}` ? t("admin.confirmDelete") : t("common.delete")}
                  </button>
                  {confirmDel === `venue:${venue.id}` && (
                    <button
                      onClick={() => setConfirmDel(null)}
                      className="press rounded-full bg-white/10 px-3 py-1.5 text-[13px] text-[color:var(--muted)]"
                    >
                      {t("common.cancel")}
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        </>
      )}

      {tab === "settings" && (
        <div className="glass p-4">
          <p className="text-[15px] font-semibold">{t("ad.orders")}</p>
          <p className="mt-1 text-[13px] leading-relaxed text-[color:var(--muted)]">{t("ad.ordersHint")}</p>
          <div className="mt-4 space-y-3">
            {field(t("ad.instagram"), String(settings?.instagram_url ?? ""), (v) => setSettings({ ...settings, instagram_url: v }))}
            {field(t("ad.telegram"), String(settings?.telegram_group_url ?? ""), (v) => setSettings({ ...settings, telegram_group_url: v }))}
            {field(t("ad.card"), String(settings?.card_number ?? ""), (v) => setSettings({ ...settings, card_number: v }))}
            {field(t("ad.cardHolder"), String(settings?.card_holder ?? ""), (v) => setSettings({ ...settings, card_holder: v }))}
          </div>
          <Button
            full
            onClick={() =>
              submit("settings.save", {
                settings: {
                  instagram_url: settings?.instagram_url ?? "",
                  telegram_group_url: settings?.telegram_group_url ?? "",
                  card_number: settings?.card_number ?? "",
                  card_holder: settings?.card_holder ?? "",
                },
              })
            }
          >
            {t("common.save")}
          </Button>
          <p className="mt-2 text-[12px] leading-relaxed text-[color:var(--muted)]">{t("ad.syncHint")}</p>
        </div>
      )}

      {note && <p className="mt-4 text-center text-[13px] text-[color:var(--muted)]">{note}</p>}
    </div>
  );
}
