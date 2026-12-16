import { ScreenHeader } from "../components/ScreenHeader";
import { formatDate, formatMoney, googleCalendarUrl } from "../hooks";
import { useStore } from "../store";
import { haptic, openBot, openLink, shareUrl } from "../tg";
import type { Ticket } from "../types";

export function TicketScreen({ ticket }: { ticket: Ticket }) {
  const { t, lang, settings } = useStore();

  const statusLabel = t(`tickets.${ticket.status}`);
  const active = ticket.status === "active";

  return (
    <div className="relative z-10 px-4 pb-28 pt-2">
      <ScreenHeader title={statusLabel} />

      {/* Билет: строгий поток сверху вниз, ничего не наезжает друг на друга */}
      <div className="glass overflow-hidden p-5">
        <div className="flex items-center justify-between gap-3">
          <p className="min-w-0 truncate text-[11px] font-semibold uppercase tracking-[0.14em]" style={{ color: "var(--accent)" }}>
            {ticket.ticket_type || t("tickets.number")}
          </p>
          <span
            className="shrink-0 rounded-pill px-3 py-1 text-[11px] font-semibold"
            style={{ background: "var(--accent-soft)", color: "var(--accent)" }}
          >
            #{ticket.id}
          </span>
        </div>

        <h1 className="mt-2 text-[22px] font-bold leading-snug">{ticket.event_title}</h1>

        <div className="mt-2 space-y-0.5">
          <p className="text-[13px] text-[color:var(--muted)]">{formatDate(ticket.event_starts_at, lang)}</p>
          {ticket.venue_name && <p className="text-[13px] text-[color:var(--muted)]">{ticket.venue_name}</p>}
        </div>

        <div className="relative my-5 flex items-center">
          <div className="h-px flex-1 border-t border-dashed border-white/20" />
          <div className="mx-3 h-5 w-5 shrink-0 rounded-full bg-[color:var(--bg)]" />
          <div className="h-px flex-1 border-t border-dashed border-white/20" />
        </div>

        {/* QR всегда квадратный и одного размера: 220px на телефоне, не сжимается */}
        <div className="flex justify-center">
          <div className="w-[220px] rounded-2xl bg-white p-3">
            {ticket.qr_url ? (
              <img src={ticket.qr_url} alt="QR" width={196} height={196} className="block h-[196px] w-[196px]" />
            ) : (
              <div className="flex h-[196px] w-[196px] flex-col items-center justify-center gap-2 rounded-xl bg-[#0a0a14] px-2 text-center">
                <span className="text-[10px] uppercase tracking-[0.18em] text-white/50">{t("tickets.number")}</span>
                <span className="break-all font-mono text-[15px] font-bold leading-tight text-white">{ticket.token}</span>
              </div>
            )}
          </div>
        </div>

        <p className="mt-3 text-center text-[12px] text-[color:var(--muted)]">
          {active ? t("tickets.showQr") : statusLabel}
        </p>
      </div>

      <div className="mt-4 space-y-2">
        {!ticket.qr_url && settings?.bot_username && (
          <button
            onClick={() => {
              haptic.tap();
              openBot(settings.bot_username as string, `q${ticket.token}`);
            }}
            className="glass press flex w-full items-center justify-between p-4 text-[15px]"
          >
            <span>{t("tickets.getQr")}</span>
            <span className="text-[color:var(--muted)]">↗</span>
          </button>
        )}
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
