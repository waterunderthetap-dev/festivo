import { motion, useMotionValue, useTransform } from "framer-motion";
import type { PointerEvent } from "react";

import { ScreenHeader } from "../components/ScreenHeader";
import { formatDate, formatMoney, googleCalendarUrl } from "../hooks";
import { useStore } from "../store";
import { haptic, openLink, shareUrl } from "../tg";
import type { Ticket } from "../types";

export function TicketScreen({ ticket }: { ticket: Ticket }) {
  const { t, lang } = useStore();
  const rotateX = useMotionValue(0);
  const rotateY = useMotionValue(0);
  const glareX = useTransform(rotateY, [-12, 12], ["20%", "80%"]);

  const onMove = (event: PointerEvent<HTMLDivElement>) => {
    const rect = event.currentTarget.getBoundingClientRect();
    const px = (event.clientX - rect.left) / rect.width - 0.5;
    const py = (event.clientY - rect.top) / rect.height - 0.5;
    rotateY.set(px * 18);
    rotateX.set(-py * 14);
  };

  const statusLabel = t(`tickets.${ticket.status}`);
  const active = ticket.status === "active";

  return (
    <div className="relative z-10 px-4 pb-28 pt-2">
      <ScreenHeader title={statusLabel} />

      <div className="[perspective:1000px]">
        <motion.div
          onPointerMove={onMove}
          onPointerLeave={() => {
            rotateX.set(0);
            rotateY.set(0);
          }}
          style={{ rotateX, rotateY, transformStyle: "preserve-3d" }}
          transition={{ type: "spring", stiffness: 220, damping: 22 }}
          className="glass sheen relative overflow-hidden p-5"
        >
          <motion.div
            className="pointer-events-none absolute inset-0"
            style={{
              background: useTransform(
                glareX,
                (value) => `radial-gradient(420px circle at ${value} 0%, rgba(255,255,255,.22), transparent 60%)`,
              ),
            }}
          />
          <div className="flex items-start justify-between">
            <div className="min-w-0 pr-3">
              <p className="text-[11px] font-semibold uppercase tracking-[0.14em]" style={{ color: "var(--accent)" }}>
                {ticket.ticket_type || t("tickets.number")}
              </p>
              <h1 className="mt-1 line-clamp-2 text-[22px] font-bold leading-tight">{ticket.event_title}</h1>
              <p className="mt-1 text-[13px] text-[color:var(--muted)]">{formatDate(ticket.event_starts_at, lang)}</p>
              {ticket.venue_name && <p className="text-[13px] text-[color:var(--muted)]">{ticket.venue_name}</p>}
            </div>
            <span className="rounded-pill px-3 py-1 text-[11px] font-semibold" style={{ background: "var(--accent-soft)", color: "var(--accent)" }}>
              #{ticket.id}
            </span>
          </div>

          <div className="relative my-5 flex items-center">
            <div className="h-px flex-1 border-t border-dashed border-white/20" />
            <div className="mx-3 h-6 w-6 rounded-full bg-[color:var(--bg)]" />
            <div className="h-px flex-1 border-t border-dashed border-white/20" />
          </div>

          <div className="flex justify-center">
            <div className="rounded-2xl bg-white p-3">
              <img src={ticket.qr_url} alt="QR" className="h-52 w-52" />
            </div>
          </div>

          <p className="mt-3 text-center text-[12px] text-[color:var(--muted)]">
            {active ? t("tickets.showQr") : statusLabel}
          </p>
        </motion.div>
      </div>

      <div className="mt-4 space-y-2">
        <button
          onClick={() => {
            haptic.tap();
            shareUrl(`https://t.me/share/url?text=${encodeURIComponent(ticket.event_title)}`, ticket.event_title);
          }}
          className="glass press flex w-full items-center justify-between p-4 text-[15px]"
        >
          <span>{t("tickets.share")}</span>
          <span className="text-[color:var(--muted)]">↗</span>
        </button>
        <button
          onClick={() => {
            haptic.tap();
            openLink(
              googleCalendarUrl(ticket.event_title, ticket.event_starts_at ?? new Date().toISOString(), ticket.venue_name ?? ""),
            );
          }}
          className="glass press flex w-full items-center justify-between p-4 text-[15px]"
        >
          <span>{t("tickets.calendar")}</span>
          <span className="text-[color:var(--muted)]">＋</span>
        </button>
      </div>

      {ticket.used_at && (
        <p className="mt-4 text-center text-[12px] text-[color:var(--muted)]">
          {formatDate(ticket.used_at, lang)}
        </p>
      )}
    </div>
  );
}

export function ticketPriceLabel(price: number, currency: string): string {
  return formatMoney(price, currency);
}
