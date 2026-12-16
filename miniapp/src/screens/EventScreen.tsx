import { motion } from "framer-motion";
import { useEffect, useMemo, useState } from "react";

import { api } from "../api";
import { Button } from "../components/Button";
import { ScreenHeader } from "../components/ScreenHeader";
import { Skeleton } from "../components/Skeleton";
import { formatDate, formatMoney, googleCalendarUrl } from "../hooks";
import { useNav } from "../nav";
import { useStore } from "../store";
import type { EventItem } from "../types";
import { haptic, openLink } from "../tg";

interface Props {
  id: number;
}

export function EventScreen({ id }: Props) {
  const { t, lang } = useStore();
  const { push } = useNav();
  const [event, setEvent] = useState<EventItem | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [selection, setSelection] = useState<Record<number, number>>({});

  useEffect(() => {
    let alive = true;
    setEvent(null);
    api
      .event(id)
      .then((data) => alive && setEvent(data))
      .catch((err: Error) => alive && setError(err.message));
    return () => {
      alive = false;
    };
  }, [id, lang]);

  const total = useMemo(() => {
    if (!event) return 0;
    return event.ticket_types.reduce((sum, type) => sum + (selection[type.id] ?? 0) * type.price, 0);
  }, [event, selection]);

  const count = useMemo(
    () => Object.values(selection).reduce((sum, value) => sum + value, 0),
    [selection],
  );

  const change = (typeId: number, delta: number, max: number) => {
    haptic.select();
    setSelection((prev) => {
      const next = Math.max(0, Math.min(max, (prev[typeId] ?? 0) + delta));
      const updated = { ...prev, [typeId]: next };
      if (next === 0) delete updated[typeId];
      return updated;
    });
  };

  if (error) {
    return (
      <div className="px-4 pt-4">
        <ScreenHeader title={t("common.error")} />
        <div className="glass p-5 text-center text-[15px] text-[color:var(--muted)]">{error}</div>
      </div>
    );
  }

  if (!event) {
    return (
      <div className="px-4 pt-2">
        <ScreenHeader title="…" />
        <Skeleton className="h-64 w-full rounded-[28px]" />
        <div className="mt-4 space-y-3">
          <Skeleton className="h-6 w-2/3" />
          <Skeleton className="h-4 w-1/2" />
          <Skeleton className="h-24 w-full" />
        </div>
      </div>
    );
  }

  const gallery = event.gallery.length > 0 ? event.gallery : event.cover_url ? [event.cover_url] : [];

  return (
    <div className="relative z-10 pb-32">
      <div className="absolute inset-x-0 top-0 z-20 px-4">
        <ScreenHeader title="" />
      </div>

      <motion.div
        layoutId={`cover-${event.id}`}
        className="relative h-72 w-full overflow-hidden rounded-b-[36px] bg-black/30"
      >
        {event.video_url ? (
          <video
            src={event.video_url}
            poster={event.cover_url ?? undefined}
            autoPlay
            muted
            loop
            playsInline
            className="h-full w-full object-cover"
          />
        ) : event.cover_url ? (
          <img src={event.cover_url} alt="" className="h-full w-full object-cover" />
        ) : (
          <div className="h-full w-full" style={{ background: "linear-gradient(140deg, var(--accent), #5e5ce6, #ff3b7f)" }} />
        )}
        <div className="absolute inset-0 bg-gradient-to-t from-[color:var(--bg)] via-transparent to-black/20" />
      </motion.div>

      <div className="-mt-10 px-4">
        <div className="glass p-5">
          <p className="text-[12px] font-semibold uppercase tracking-[0.12em]" style={{ color: "var(--accent)" }}>
            {formatDate(event.starts_at, lang)}
          </p>
          <h1 className="mt-2 text-[26px] font-bold leading-tight tracking-tight">{event.title}</h1>

          <div className="mt-4 space-y-2 text-[14px]">
            {event.venue_name && (
              <button
                onClick={() =>
                  event.lat && event.lng
                    ? openLink(`https://maps.google.com/?q=${event.lat},${event.lng}`)
                    : openLink(`https://maps.google.com/?q=${encodeURIComponent(event.venue_name ?? "")}`)
                }
                className="flex w-full items-center gap-2 text-left"
              >
                <svg viewBox="0 0 24 24" className="h-4 w-4 shrink-0" fill="none">
                  <path
                    d="M12 21s7-5.5 7-11a7 7 0 1 0-14 0c0 5.5 7 11 7 11"
                    stroke="var(--accent)"
                    strokeWidth="1.7"
                    strokeLinejoin="round"
                  />
                  <circle cx="12" cy="10" r="2.5" stroke="var(--accent)" strokeWidth="1.7" />
                </svg>
                <span>
                  {event.venue_name}
                  {event.address ? `, ${event.address}` : ""}
                </span>
              </button>
            )}
            <button
              onClick={() => {
                haptic.tap();
                openLink(googleCalendarUrl(event.title, event.starts_at, event.venue_name ?? ""));
              }}
              className="flex items-center gap-2 text-[13px]"
              style={{ color: "var(--accent)" }}
            >
              {t("tickets.calendar")}
            </button>
          </div>
        </div>

        {gallery.length > 1 && (
          <div className="no-scrollbar -mx-4 mt-4 flex gap-2 overflow-x-auto px-4">
            {gallery.map((src) => (
              <img
                key={src}
                src={src}
                alt=""
                className="h-28 w-40 shrink-0 rounded-2xl object-cover"
                loading="lazy"
              />
            ))}
          </div>
        )}

        {event.description && (
          <section className="mt-4">
            <h2 className="mb-2 px-1 text-[13px] font-semibold uppercase tracking-[0.12em] text-[color:var(--muted)]">
              {t("event.about")}
            </h2>
            <div className="glass whitespace-pre-line p-4 text-[15px] leading-relaxed">{event.description}</div>
          </section>
        )}

        {event.program && (
          <section className="mt-4">
            <h2 className="mb-2 px-1 text-[13px] font-semibold uppercase tracking-[0.12em] text-[color:var(--muted)]">
              {t("event.program")}
            </h2>
            <div className="glass whitespace-pre-line p-4 text-[15px] leading-relaxed">{event.program}</div>
          </section>
        )}

        {event.tips && (
          <section className="mt-4">
            <h2 className="mb-2 px-1 text-[13px] font-semibold uppercase tracking-[0.12em] text-[color:var(--muted)]">
              {t("event.good")}
            </h2>
            <div className="glass p-4 text-[14px] leading-relaxed">
              {event.tips.split(" · ").map((line) => (
                <p key={line} className="flex gap-2 py-0.5">
                  <span style={{ color: "var(--accent)" }}>•</span>
                  <span>{line}</span>
                </p>
              ))}
            </div>
          </section>
        )}

        <section className="mt-4">
          <h2 className="mb-2 px-1 text-[13px] font-semibold uppercase tracking-[0.12em] text-[color:var(--muted)]">
            {t("event.tickets")}
          </h2>
          {event.ticket_types.some((type) => type.is_early && type.early_until) && (
            <p className="mb-2 px-1 text-[12px]" style={{ color: "#30d158" }}>
              {t("event.early")} {t("event.earlyUntil")}{" "}
              {formatDate(event.ticket_types.find((type) => type.is_early)?.early_until ?? null, lang)}
            </p>
          )}
          <div className="space-y-3">
            {event.ticket_types.map((type) => {
              const qty = selection[type.id] ?? 0;
              const max = Math.min(type.available, type.max_per_user);
              return (
                <div key={type.id} className="glass flex items-center justify-between gap-3 p-4">
                  <div className="min-w-0">
                    <p className="truncate text-[15px] font-semibold">{type.title}</p>
                    <div className="flex flex-wrap items-center gap-1.5 text-[13px]">
                      <span className="font-medium">{formatMoney(type.price, type.currency)}</span>
                      {type.is_early && type.price_regular ? (
                        <>
                          <span className="text-[12px] line-through text-[color:var(--muted)]">
                            {formatMoney(type.price_regular, type.currency)}
                          </span>
                          <span
                            className="rounded-pill px-1.5 py-0.5 text-[10px] font-semibold uppercase"
                            style={{ background: "rgba(48,209,88,.18)", color: "#30d158" }}
                          >
                            {t("event.early")}
                          </span>
                        </>
                      ) : null}
                      <span className="text-[color:var(--muted)]">
                        · {type.available} {t("event.left")}
                      </span>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => change(type.id, -1, max)}
                      disabled={qty === 0}
                      className="glass flex h-9 w-9 items-center justify-center rounded-full disabled:opacity-40"
                      aria-label="minus"
                    >
                      −
                    </button>
                    <span className="w-6 text-center text-[15px] font-semibold">{qty}</span>
                    <button
                      onClick={() => change(type.id, 1, max)}
                      disabled={qty >= max}
                      className="flex h-9 w-9 items-center justify-center rounded-full text-white disabled:opacity-40"
                      style={{ background: "var(--accent)" }}
                      aria-label="plus"
                    >
                      +
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        </section>
      </div>

      <div className="action-bar fixed inset-x-0 bottom-0 z-40 px-4 pb-[max(14px,env(safe-area-inset-bottom))]">
        <div className="glass glass-strong flex items-center gap-3 rounded-pill p-2 pl-5">
          <div className="min-w-0 flex-1">
            <p className="text-[11px] uppercase tracking-wide text-[color:var(--muted)]">{t("checkout.total")}</p>
            <p className="text-[17px] font-semibold">{formatMoney(total, event.currency)}</p>
          </div>
          <Button
            disabled={count === 0}
            onClick={() =>
              push({
                name: "checkout",
                eventId: event.id,
                items: Object.entries(selection).map(([typeId, qty]) => ({
                  ticket_type_id: Number(typeId),
                  qty,
                })),
              })
            }
          >
            {t("common.buy")}
          </Button>
        </div>
      </div>
    </div>
  );
}
