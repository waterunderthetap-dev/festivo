import { motion } from "framer-motion";

import { formatDate, formatMoney } from "../hooks";
import { useNav } from "../nav";
import { pluralSeats } from "../i18n";
import { useStore } from "../store";
import type { EventItem } from "../types";

interface Props {
  event: EventItem;
  index?: number;
  compact?: boolean;
}

export function EventCard({ event, index = 0, compact }: Props) {
  const { lang, t } = useStore();
  const { push } = useNav();

  const soldOut = event.available_total <= 0;

  return (
    <motion.button
      layout
      className="enter glass sheen w-full overflow-hidden text-left"
      style={{ animationDelay: `${Math.min(index * 50, 300)}ms` }}
      whileTap={{ scale: 0.98 }}
      onClick={() => push({ name: "event", id: event.id })}
    >
      <div className={compact ? "flex gap-3 p-3" : ""}>
        <motion.div
          layoutId={`cover-${event.id}`}
          className={`relative overflow-hidden bg-black/20 ${compact ? "h-20 w-20 shrink-0 rounded-2xl" : "h-44 w-full"}`}
        >
          {event.cover_url ? (
            <img src={event.cover_url} alt="" className="h-full w-full object-cover" loading="lazy" />
          ) : (
            <div
              className="h-full w-full"
              style={{ background: "linear-gradient(135deg, var(--accent), #5e5ce6)" }}
            />
          )}
          {!compact && soldOut && (
            <span className="absolute right-3 top-3 rounded-pill bg-black/60 px-3 py-1 text-[11px] font-semibold text-white">
              {t("common.soldOut")}
            </span>
          )}
        </motion.div>

        <div className={compact ? "min-w-0 flex-1" : "p-4"}>
          <p className="text-[12px] font-medium uppercase tracking-wide text-[color:var(--muted)]">
            {formatDate(event.starts_at, lang)}
          </p>
          <h3 className={`mt-1 font-semibold leading-snug ${compact ? "line-clamp-2 text-[15px]" : "text-[19px]"}`}>
            {event.title}
          </h3>
          {event.venue_name && (
            <p className="mt-1 line-clamp-1 text-[13px] text-[color:var(--muted)]">{event.venue_name}</p>
          )}
          {!compact && (
            <div className="mt-3 flex items-center justify-between">
              <span className="text-[15px] font-semibold">
                {event.min_price !== null ? `${t("common.from")} ${formatMoney(event.min_price, event.currency)}` : "—"}
              </span>
              <span className="text-[12px] text-[color:var(--muted)]">
                {pluralSeats(lang, event.available_total)}
              </span>
            </div>
          )}
        </div>
      </div>
    </motion.button>
  );
}
