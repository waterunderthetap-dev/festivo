import { useCallback, useEffect, useState } from "react";

import { api } from "../api";
import { Button } from "../components/Button";
import { ScreenHeader } from "../components/ScreenHeader";
import { formatDate, formatMoney } from "../hooks";
import { useNav } from "../nav";
import { useStore } from "../store";
import { haptic } from "../tg";
import type { EventItem } from "../types";

export function AdminEvents() {
  const { t, lang } = useStore();
  const { push } = useNav();
  const [events, setEvents] = useState<EventItem[]>([]);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const data = await api.adminEvents();
      setEvents(data.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : t("common.error"));
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const toggle = async (event: EventItem) => {
    haptic.tap();
    await api.setEventStatus(event.id, event.status === "published" ? "hidden" : "published");
    await load();
  };

  const duplicate = async (event: EventItem) => {
    haptic.tap();
    await api.duplicateEvent(event.id);
    await load();
  };

  const [confirmId, setConfirmId] = useState<number | null>(null);

  const remove = async (event: EventItem) => {
    haptic.medium();
    if (confirmId !== event.id) {
      setConfirmId(event.id);
      return;
    }
    setConfirmId(null);
    try {
      await api.deleteEvent(event.id);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : t("common.error"));
    }
  };

  return (
    <div className="relative z-10 px-4 pb-28 pt-2">
      <ScreenHeader
        title={t("admin.events")}
        right={
          <button
            onClick={() => push({ name: "adminEvent" })}
            className="rounded-pill px-4 py-2 text-[14px] font-semibold text-white"
            style={{ background: "var(--accent)" }}
          >
            +
          </button>
        }
      />

      {error && <p className="mb-3 text-[13px] text-red-400">{error}</p>}

      <div className="space-y-3">
        {events.map((event) => (
          <div key={event.id} className="glass p-4">
            <div className="flex items-start justify-between gap-3">
              <button onClick={() => push({ name: "adminEvent", id: event.id })} className="min-w-0 flex-1 text-left">
                <p className="line-clamp-1 text-[15px] font-semibold">{event.title || "—"}</p>
                <p className="mt-0.5 text-[13px] text-[color:var(--muted)]">{formatDate(event.starts_at, lang)}</p>
                <p className="text-[12px] text-[color:var(--muted)]">
                  {event.status} · {event.available_total} {t("common.places")} ·{" "}
                  {event.min_price !== null ? formatMoney(event.min_price, event.currency) : "—"}
                </p>
              </button>
              <div className="flex flex-col gap-1.5">
                <Button variant="glass" onClick={() => void toggle(event)}>
                  {event.status === "published" ? t("admin.hide") : t("admin.publish")}
                </Button>
                <Button variant="glass" onClick={() => void duplicate(event)} aria-label={t("admin.duplicate")}>
                  ⧉
                </Button>
              </div>
            </div>
            <div className="mt-2 flex items-center gap-3">
              <button onClick={() => void remove(event)} className="text-[12px] font-semibold text-red-400">
                {confirmId === event.id ? t("admin.confirmDelete") : t("common.delete")}
              </button>
              {confirmId === event.id && (
                <button onClick={() => setConfirmId(null)} className="text-[12px] text-[color:var(--muted)]">
                  {t("common.cancel")}
                </button>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
