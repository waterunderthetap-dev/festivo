import { motion } from "framer-motion";
import { useCallback, useEffect, useState } from "react";

import { api } from "../api";
import { Skeleton } from "../components/Skeleton";
import { formatDate } from "../hooks";
import { useNav } from "../nav";
import { useStore } from "../store";
import type { Ticket } from "../types";

const STATUS_STYLES: Record<string, { bg: string; color: string }> = {
  active: { bg: "rgba(48, 209, 88, .16)", color: "#30d158" },
  used: { bg: "rgba(142, 142, 147, .18)", color: "var(--muted)" },
  refunded: { bg: "rgba(255, 69, 58, .16)", color: "#ff453a" },
};

export function Tickets() {
  const { t, lang } = useStore();
  const { push } = useNav();
  const [tickets, setTickets] = useState<Ticket[]>([]);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const data = await api.myTickets();
      setTickets(data.items);
    } catch {
      setTickets([]);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
    // билет, купленный в чате бота, появляется сам — без перезапуска приложения
    const id = window.setInterval(() => void load(), 20000);
    const onVisible = () => {
      if (document.visibilityState === "visible") void load();
    };
    document.addEventListener("visibilitychange", onVisible);
    return () => {
      window.clearInterval(id);
      document.removeEventListener("visibilitychange", onVisible);
    };
  }, [load]);

  return (
    <div className="safe-bottom relative z-10 px-4 pt-2">
      <header className="safe-top mb-5">
        <h1 className="title-large">{t("tickets.title")}</h1>
      </header>

      {loading && (
        <div className="space-y-3">
          <Skeleton className="h-28 w-full rounded-[28px]" />
          <Skeleton className="h-28 w-full rounded-[28px]" />
        </div>
      )}

      {!loading && tickets.length === 0 && (
        <div className="glass p-8 text-center">
          <div className="mb-3 text-[36px]">🎟</div>
          <p className="text-[15px] text-[color:var(--muted)]">{t("tickets.empty")}</p>
        </div>
      )}

      <div className="space-y-3">
        {tickets.map((ticket, index) => {
          const style = STATUS_STYLES[ticket.status] ?? STATUS_STYLES.used;
          return (
            <motion.button
              key={ticket.id}
              className="enter glass sheen flex w-full items-center gap-3 p-3 text-left"
              style={{ animationDelay: `${index * 40}ms` }}
              whileTap={{ scale: 0.98 }}
              onClick={() => push({ name: "ticket", ticket })}
            >
              <div className="h-20 w-20 shrink-0 overflow-hidden rounded-2xl bg-black/20">
                {ticket.cover_url ? (
                  <img src={ticket.cover_url} alt="" className="h-full w-full object-cover" loading="lazy" />
                ) : (
                  <div className="h-full w-full" style={{ background: "linear-gradient(135deg, var(--accent), #5e5ce6)" }} />
                )}
              </div>
              <div className="min-w-0 flex-1">
                <p className="line-clamp-1 text-[15px] font-semibold">{ticket.event_title}</p>
                <p className="mt-0.5 text-[13px] text-[color:var(--muted)]">{formatDate(ticket.event_starts_at, lang)}</p>
                <div className="mt-2 flex items-center gap-2">
                  <span
                    className="rounded-pill px-2.5 py-1 text-[11px] font-semibold"
                    style={{ background: style.bg, color: style.color }}
                  >
                    {t(`tickets.${ticket.status}`)}
                  </span>
                  <span className="text-[12px] text-[color:var(--muted)]">{ticket.ticket_type}</span>
                </div>
              </div>
            </motion.button>
          );
        })}
      </div>
    </div>
  );
}
