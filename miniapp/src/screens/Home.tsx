import { motion, useReducedMotion, useScroll, useTransform } from "framer-motion";
import { useCallback, useEffect, useMemo, useState } from "react";

import { api } from "../api";
import { EventCard } from "../components/EventCard";
import { TelegramIcon } from "../components/SocialIcons";
import { EventCardSkeleton } from "../components/Skeleton";
import { formatDate, formatMoney } from "../hooks";
import { useNav } from "../nav";
import { useStore } from "../store";
import { openLink } from "../tg";
import type { EventItem } from "../types";

export function Home() {
  const { t, settings, lang, me } = useStore();
  const { push, setTab } = useNav();
  const [events, setEvents] = useState<EventItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState("all");
  const reduce = useReducedMotion();
  const { scrollY } = useScroll();

  // Крупный заголовок сжимается при скролле, как в iOS
  const titleScale = useTransform(scrollY, [0, 90], [1, reduce ? 1 : 0.82]);
  const titleOpacity = useTransform(scrollY, [0, 90], [1, reduce ? 1 : 0.92]);
  const searchShadow = useTransform(scrollY, [0, 60], [0, reduce ? 0 : 1]);
  const searchBoxShadow = useTransform(searchShadow, (value) => `0 18px 40px -30px rgba(0,0,0,${0.7 * value})`);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.events();
      setEvents(data.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : t("common.network"));
    } finally {
      setLoading(false);
    }
  }, [t]);

  useEffect(() => {
    void load();
  }, [load]);

  const categories = useMemo(() => {
    const set = new Set(events.map((event) => event.category).filter(Boolean));
    return ["all", ...Array.from(set)];
  }, [events]);

  const visible = useMemo(() => {
    const needle = query.trim().toLowerCase();
    return events.filter((event) => {
      const byCategory = category === "all" || event.category === category;
      const byQuery =
        !needle ||
        event.title.toLowerCase().includes(needle) ||
        (event.venue_name ?? "").toLowerCase().includes(needle);
      return byCategory && byQuery;
    });
  }, [events, category, query]);

  const featured = visible.filter((event) => event.is_featured).slice(0, 6);
  const hero = featured.length > 0 ? featured : visible.slice(0, 3);
  // Дружеское приветствие: первое имя из Telegram, без «Dev» в предпросмотре
  const greetingName = (me?.first_name ?? "").trim().split(/\s+/)[0] ?? "";

  return (
    <div className="relative z-10 px-4 pb-28 pt-2">
      <header className="safe-top mb-4">
        <div className="flex items-start justify-between gap-3">
          <div className="min-w-0">
            <p className="text-[11px] font-semibold uppercase tracking-[0.16em]" style={{ color: "var(--accent)" }}>
              {settings?.brand_name ?? "Festivo"}
            </p>
            <p className="mt-1.5 text-[13px] font-medium" style={{ color: "var(--muted)" }}>
              {greetingName ? t("home.greetingNamed").replace("{name}", greetingName) : t("home.greeting")}
              {me?.username ? <span className="ml-1 opacity-70">@{me.username}</span> : null}
            </p>
            <motion.h1 style={{ scale: titleScale, opacity: titleOpacity, originX: 0 }} className="title-large mt-1">
              {t("home.title")}
            </motion.h1>
          </div>
          <button
            onClick={() => setTab("profile")}
            aria-label={t("tabs.profile")}
            className="glass mt-1 grid h-11 w-11 shrink-0 place-items-center overflow-hidden rounded-full text-[15px] font-semibold active:scale-95"
            style={{ color: "var(--accent)" }}
          >
            {me?.avatar ? (
              <img src={me.avatar} alt="" className="h-full w-full object-cover" />
            ) : (
              (me?.first_name ?? "F").slice(0, 1).toUpperCase()
            )}
          </button>
        </div>

        <motion.div
          style={{ boxShadow: searchBoxShadow }}
          className="glass mt-4 flex items-center gap-2 rounded-pill px-4 py-3"
        >
          <svg viewBox="0 0 24 24" className="h-4 w-4 shrink-0" fill="none">
            <circle cx="11" cy="11" r="7" stroke="var(--muted)" strokeWidth="1.8" />
            <path d="m20 20-3.5-3.5" stroke="var(--muted)" strokeWidth="1.8" strokeLinecap="round" />
          </svg>
          <input
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder={t("home.searchPlaceholder")}
            className="w-full bg-transparent text-[15px] outline-none placeholder:text-[color:var(--muted)]"
          />
        </motion.div>
      </header>

      {categories.length > 1 && (
        <div className="no-scrollbar -mx-4 mb-5 flex gap-2 overflow-x-auto px-4">
          {categories.map((item) => (
            <button
              key={item}
              onClick={() => setCategory(item)}
              className="chip press"
              style={category === item ? { background: "var(--accent)", color: "#fff", borderColor: "transparent" } : undefined}
            >
              {item === "all" ? t("common.all") : item}
            </button>
          ))}
        </div>
      )}

      {loading && (
        <div className="space-y-4">
          <EventCardSkeleton />
          <EventCardSkeleton />
        </div>
      )}

      {error && !loading && (
        <div className="glass p-5 text-center">
          <p className="text-[15px] font-medium">{t("common.error")}</p>
          <p className="mt-1 text-[13px] text-[color:var(--muted)]">{error}</p>
          <button onClick={() => void load()} className="chip press mt-3" style={{ background: "var(--accent)", color: "#fff" }}>
            {t("common.retry")}
          </button>
        </div>
      )}

      {!loading && !error && hero.length > 0 && (
        <section className="mb-6">
          <h2 className="mb-3 text-[12px] font-semibold uppercase tracking-[0.14em] text-[color:var(--muted)]">
            {t("home.popular")}
          </h2>
          <div className="no-scrollbar -mx-4 flex snap-x snap-mandatory gap-3 overflow-x-auto px-4 pb-2">
            {hero.map((event, index) => (
              <motion.button
                key={event.id}
                className="enter glass sheen relative h-60 w-[80%] shrink-0 snap-center overflow-hidden text-left"
                style={{ animationDelay: `${index * 50}ms` }}
                whileTap={{ scale: 0.97 }}
                onClick={() => push({ name: "event", id: event.id })}
              >
                {event.video_url ? (
                  <video
                    src={event.video_url}
                    poster={event.cover_url ?? undefined}
                    autoPlay={!reduce}
                    muted
                    loop
                    playsInline
                    preload="metadata"
                    className="absolute inset-0 h-full w-full object-cover"
                  />
                ) : event.cover_url ? (
                  <img src={event.cover_url} alt="" className="absolute inset-0 h-full w-full object-cover" />
                ) : (
                  <div
                    className="absolute inset-0"
                    style={{ background: "linear-gradient(140deg, var(--accent), #5e5ce6 60%, #ff3b7f)" }}
                  />
                )}
                <div className="absolute inset-0 bg-gradient-to-t from-black/85 via-black/25 to-transparent" />
                <div className="absolute inset-x-0 bottom-0 p-4 text-white">
                  <p className="text-[11px] font-semibold uppercase tracking-wider opacity-80">
                    {formatDate(event.starts_at, lang)}
                  </p>
                  <h3 className="mt-1 line-clamp-2 text-[21px] font-semibold leading-tight">{event.title}</h3>
                  <div className="mt-1.5 flex items-center gap-2 text-[12px] opacity-85">
                    {event.min_price !== null && (
                      <span>
                        {t("common.from")} {formatMoney(event.min_price, event.currency)}
                      </span>
                    )}
                    <span>·</span>
                    <span>
                      {event.available_total} {t("common.places")}
                    </span>
                  </div>
                </div>
              </motion.button>
            ))}
          </div>
        </section>
      )}

      {!loading && !error && (
        <section className="space-y-3">
          <h2 className="text-[12px] font-semibold uppercase tracking-[0.14em] text-[color:var(--muted)]">
            {t("home.upcoming")}
          </h2>
          {visible.length === 0 && (
            <div className="glass p-6 text-center text-[15px] text-[color:var(--muted)]">{t("home.nothing")}</div>
          )}
          {visible.map((event, index) => (
            <EventCard key={event.id} event={event} index={index} />
          ))}
        </section>
      )}

      {settings?.telegram_group_url && (
        <section className="enter mt-4">
          <div className="glass sheen flex items-center gap-3 p-4">
            <span className="grid h-11 w-11 shrink-0 place-items-center rounded-2xl" style={{ background: "var(--accent-soft)" }}>
              <TelegramIcon size={22} />
            </span>
            <div className="min-w-0 flex-1">
              <p className="text-[15px] font-semibold">{t("community.title")}</p>
              <p className="mt-0.5 line-clamp-2 text-[12px] text-[color:var(--muted)]">{t("community.text")}</p>
            </div>
            <button
              onClick={() => openLink(settings.telegram_group_url as string)}
              className="press shrink-0 rounded-pill px-4 py-2.5 text-[13px] font-semibold text-white"
              style={{ background: "var(--accent)" }}
            >
              {t("community.join")}
            </button>
          </div>
        </section>
      )}
    </div>
  );
}
