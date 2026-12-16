import { AnimatePresence, motion } from "framer-motion";
import { pluralEvents } from "../i18n";
import { useCallback, useEffect, useMemo, useState } from "react";

import { api } from "../api";
import { EventCard } from "../components/EventCard";
import { Sheet } from "../components/Sheet";
import { Skeleton } from "../components/Skeleton";
import { openLink } from "../tg";
import { useStore } from "../store";
import type { EventItem, Venue } from "../types";

/** Локации: закреплённые площадки сверху, у каждой — свои события. */
export function Locations() {
  const { t, lang, settings } = useStore();
  const accent = settings?.accent_color ?? "#0A84FF";
  const [venues, setVenues] = useState<Venue[]>([]);
  const [events, setEvents] = useState<EventItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [active, setActive] = useState<Venue | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const [venueData, eventData] = await Promise.all([api.venues(), api.events()]);
      setVenues(venueData.items);
      setEvents(eventData.items);
    } finally {
      setLoading(false);
    }
  }, [lang]);

  useEffect(() => {
    void load();
  }, [load]);

  const venueEvents = useMemo(() => {
    if (!active) return [];
    const name = active.name.trim().toLowerCase();
    return events.filter((event) => (event.venue_name ?? "").trim().toLowerCase() === name);
  }, [active, events]);

  return (
    <div className="safe-bottom">
      <header className="px-5 pt-4">
        <p className="text-[12px] uppercase tracking-[0.18em] text-[var(--muted)]">{t("loc.subtitle")}</p>
        <h1 className="mt-1 text-[32px] font-semibold leading-tight tracking-tight">{t("loc.title")}</h1>
      </header>

      <div className="mt-5 space-y-3 px-5">
        {loading && [0, 1, 2].map((i) => <Skeleton key={i} className="h-[132px] rounded-[26px]" />)}

        {!loading && venues.length === 0 && (
          <p className="py-10 text-center text-[14px] text-[var(--muted)]">{t("loc.empty")}</p>
        )}

        {venues.map((venue, index) => (
          <motion.button
            key={venue.id}
            onClick={() => setActive(venue)}
            className="enter glass sheen relative block w-full overflow-hidden p-0 text-left active:scale-[0.99]"
            style={{ animationDelay: `${index * 40}ms` }}
          >
            <div className="relative h-[112px] w-full overflow-hidden">
              {venue.cover_url ? (
                <img src={venue.cover_url} alt="" className="h-full w-full object-cover" loading="lazy" />
              ) : (
                <div
                  className="h-full w-full"
                  style={{
                    background: `linear-gradient(135deg, ${accent}44, ${accent}0d 55%, transparent)`,
                  }}
                />
              )}
              <div className="absolute inset-0 bg-gradient-to-t from-black/70 via-black/10 to-transparent" />
              {venue.is_pinned && (
                <span className="absolute left-3 top-3 rounded-full bg-black/45 px-2.5 py-1 text-[11px] font-medium text-white">
                  ★ {t("loc.pinned")}
                </span>
              )}
              <div className="absolute bottom-3 left-4 right-4 flex items-end justify-between gap-3">
                <div className="min-w-0">
                  <p className="truncate text-[17px] font-semibold text-white">{venue.name}</p>
                  <p className="truncate text-[12px] text-white/75">{venue.address || venue.city || ""}</p>
                </div>
                <span className="shrink-0 rounded-full bg-black/45 px-2.5 py-1 text-[11px] font-medium text-white">
                  {pluralEvents(lang, venue.events_count)}
                </span>
              </div>
            </div>
            {venue.description && (
              <p className="line-clamp-2 px-4 py-3 text-[13px] leading-relaxed text-[var(--muted)]">{venue.description}</p>
            )}
          </motion.button>
        ))}
      </div>

      <AnimatePresence>
        {active && (
          <Sheet open onClose={() => setActive(null)} title={active.name}>
            <div className="space-y-3 pb-4">
              {(active.address || active.city) && (
                <p className="text-[13px] text-[var(--muted)]">{[active.city, active.address].filter(Boolean).join(", ")}</p>
              )}
              {active.description && <p className="text-[14px] leading-relaxed">{active.description}</p>}
              {active.map_url && (
                <button
                  onClick={() => openLink(active.map_url as string)}
                  className="w-full rounded-2xl border border-[var(--glass-border)] py-3 text-[14px] font-medium"
                  style={{ color: accent }}
                >
                  {t("loc.openMap")}
                </button>
              )}
              <p className="pt-2 text-[12px] uppercase tracking-[0.16em] text-[var(--muted)]">{t("loc.seeEvents")}</p>
              {venueEvents.length === 0 ? (
                <p className="text-[14px] text-[var(--muted)]">{t("common.empty")}</p>
              ) : (
                venueEvents.map((event) => <EventCard key={event.id} event={event} />)
              )}
            </div>
          </Sheet>
        )}
      </AnimatePresence>
    </div>
  );
}
