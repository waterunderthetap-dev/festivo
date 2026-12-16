import { AnimatePresence, motion } from "framer-motion";
import { useCallback, useEffect, useRef, useState } from "react";

import { api } from "../api";
import { Button } from "../components/Button";
import { Confetti } from "../components/Confetti";
import { ScreenHeader } from "../components/ScreenHeader";
import { formatMoney, useCountdown } from "../hooks";
import { useNav } from "../nav";
import { useStore } from "../store";
import { haptic, openBot, openLink } from "../tg";
import { orderPayload } from "../apiStatic";
import type { EventItem, Order } from "../types";

interface Props {
  eventId: number;
  items: { ticket_type_id: number; qty: number }[];
}

const PROVIDER_LABEL_KEYS: Record<string, string> = {
  manual: "checkout.card",
  click: "Click",
  payme: "Payme",
};

export function Checkout({ eventId, items }: Props) {
  const { t, settings, providers, lang } = useStore();
  const { reset, setTab } = useNav();
  const [event, setEvent] = useState<EventItem | null>(null);
  const [provider, setProvider] = useState(providers[0] ?? "manual");
  const [promo, setPromo] = useState("");
  const [order, setOrder] = useState<Order | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [receiptSent, setReceiptSent] = useState(false);
  const botMode = settings?.mode === "bot";
  const [copied, setCopied] = useState(false);
  const [paymentUrl, setPaymentUrl] = useState<string | null>(null);
  const fileRef = useRef<HTMLInputElement>(null);
  const countdown = useCountdown(order?.expires_at ?? null);

  const providerLabel = (name: string) => {
    const key = PROVIDER_LABEL_KEYS[name] ?? name;
    return key.includes(".") ? t(key) : key;
  };

  useEffect(() => {
    api.event(eventId).then(setEvent).catch(() => undefined);
  }, [eventId]);

  const poll = useCallback(async (orderId: number) => {
    try {
      const fresh = await api.order(orderId);
      setOrder(fresh);
      if (fresh.status === "paid") haptic.success();
      return fresh;
    } catch {
      return null;
    }
  }, []);

  useEffect(() => {
    if (!order || order.status === "paid" || order.status === "cancelled") return;
    const id = window.setInterval(() => void poll(order.id), 3000);
    return () => window.clearInterval(id);
  }, [order, poll]);

  const submit = async () => {
    setBusy(true);
    setError(null);
    try {
      const result = await api.createOrder({
        event_id: eventId,
        items,
        promo_code: promo.trim() ? promo.trim() : null,
        provider,
      });
      setOrder(result.order);
      setPaymentUrl(result.payment.url ?? null);
      haptic.medium();
      if (result.payment.url) openLink(result.payment.url);
    } catch (err) {
      haptic.error();
      setError(err instanceof Error ? err.message : t("common.error"));
    } finally {
      setBusy(false);
    }
  };

  const upload = async (file: File) => {
    if (!order) return;
    setBusy(true);
    setError(null);
    try {
      const result = await api.uploadReceipt(order.id, file);
      setOrder(result.order);
      setReceiptSent(true);
      haptic.success();
    } catch (err) {
      haptic.error();
      setError(err instanceof Error ? err.message : t("common.error"));
    } finally {
      setBusy(false);
    }
  };

  const copyCard = async () => {
    try {
      await navigator.clipboard.writeText(settings?.card_number ?? "");
      setCopied(true);
      haptic.success();
      window.setTimeout(() => setCopied(false), 1600);
    } catch {
      /* буфер обмена может быть недоступен */
    }
  };

  const summary = order
    ? order.items
    : (event?.ticket_types ?? [])
        .filter((type) => items.some((item) => item.ticket_type_id === type.id))
        .map((type) => ({
          ticket_type_id: type.id,
          title: type.title,
          qty: items.find((item) => item.ticket_type_id === type.id)?.qty ?? 0,
          unit_price: type.price,
          total: type.price * (items.find((item) => item.ticket_type_id === type.id)?.qty ?? 0),
        }));

  const total = order?.total ?? summary.reduce((sum, item) => sum + item.total, 0);
  const currency = order?.currency ?? event?.currency ?? "UZS";
  const paid = order?.status === "paid";

  return (
    <div className="relative z-10 px-4 pb-32 pt-2">
      <ScreenHeader title={t("checkout.title")} />

      <div className="glass mb-4 p-4">
        <h2 className="mb-3 text-[15px] font-semibold">{event?.title ?? "…"}</h2>
        <div className="space-y-2">
          {summary.map((item) => (
            <div key={item.ticket_type_id} className="flex items-center justify-between text-[14px]">
              <span className="text-[color:var(--muted)]">
                {item.title} × {item.qty}
              </span>
              <span className="font-medium">{formatMoney(item.total, currency)}</span>
            </div>
          ))}
        </div>

        {order && order.discount > 0 && (
          <div className="mt-2 flex items-center justify-between text-[14px]" style={{ color: "var(--accent)" }}>
            <span>−{order.promo_code}</span>
            <span>−{formatMoney(order.discount, currency)}</span>
          </div>
        )}

        <div className="mt-3 flex items-center justify-between border-t border-white/10 pt-3">
          <span className="text-[13px] uppercase tracking-wide text-[color:var(--muted)]">{t("checkout.total")}</span>
          <span className="text-[19px] font-semibold">{formatMoney(total, currency)}</span>
        </div>

        {order?.expires_at && !paid && order.status !== "cancelled" && (
          <p className="mt-2 text-[12px] text-[color:var(--muted)]">
            {t("checkout.expires")}: {countdown}
          </p>
        )}
      </div>

      {!order && (
        <>
          <div className="glass mb-4 p-4">
            <label className="mb-2 block text-[13px] text-[color:var(--muted)]">{t("checkout.promo")}</label>
            <input
              value={promo}
              onChange={(event) => setPromo(event.target.value.toUpperCase())}
              placeholder="FEST10"
              className="field"
            />
          </div>

          <div className="glass mb-4 p-4">
            <p className="mb-3 text-[13px] text-[color:var(--muted)]">{t("checkout.method")}</p>
            <div className="space-y-2">
              {providers.map((name) => (
                <button
                  key={name}
                  onClick={() => {
                    haptic.select();
                    setProvider(name);
                  }}
                  className="flex w-full items-center justify-between rounded-2xl border px-4 py-3 text-[15px]"
                  style={{
                    borderColor: provider === name ? "var(--accent)" : "var(--glass-border)",
                    background: provider === name ? "var(--accent-soft)" : "transparent",
                  }}
                >
                  <span>{providerLabel(name)}</span>
                  <span
                    className="h-4 w-4 rounded-full border"
                    style={{
                      borderColor: "var(--accent)",
                      background: provider === name ? "var(--accent)" : "transparent",
                    }}
                  />
                </button>
              ))}
            </div>
          </div>
        </>
      )}

      {order && !paid && order.status !== "cancelled" && (
        <div className="glass mb-4 p-4">
          <p className="text-[13px] uppercase tracking-wide text-[color:var(--muted)]">{t("checkout.waiting")}</p>

          {order.provider === "manual" ? (
            <>
              <p className="mt-2 text-[14px]">{settings?.payments_note}</p>
              <div className="mt-3 rounded-2xl border border-white/10 p-3">
                <p className="text-[12px] text-[color:var(--muted)]">{t("checkout.cardHolder")}</p>
                <p className="mt-0.5 text-[14px] font-medium">{settings?.card_holder}</p>
                <p className="mt-2 text-[12px] text-[color:var(--muted)]">{t("checkout.cardNumber")}</p>
                <button onClick={() => void copyCard()} className="mt-0.5 flex items-center gap-2 text-[17px] font-semibold tracking-wide">
                  {settings?.card_number}
                  <span className="text-[11px] font-medium" style={{ color: "var(--accent)" }}>
                    {copied ? t("common.copied") : t("common.copy")}
                  </span>
                </button>
                <p className="mt-2 text-[13px]">{formatMoney(order.total, order.currency)}</p>
              </div>
              <input
                ref={fileRef}
                type="file"
                accept="image/*"
                className="hidden"
                onChange={(event) => {
                  const file = event.target.files?.[0];
                  if (file) void upload(file);
                }}
              />
              <div className="mt-3">
                {botMode ? (
                  <Button
                    full
                    onClick={() => settings?.bot_username && openBot(settings.bot_username, orderPayload(eventId, items))}
                  >
                    {t("checkout.openChat")}
                  </Button>
                ) : (
                  <Button full variant={receiptSent ? "glass" : "primary"} loading={busy} onClick={() => fileRef.current?.click()}>
                    {receiptSent ? `✅ ${t("checkout.receiptSent")}` : t("checkout.receipt")}
                  </Button>
                )}
              </div>
              {botMode && (
                <p className="mt-2 text-[12px] leading-relaxed text-[color:var(--muted)]">{t("checkout.ghHint")}</p>
              )}
            </>
          ) : (
            <div className="mt-2 space-y-3">
              <p className="text-[14px] text-[color:var(--muted)]">{t("checkout.opened")}</p>
              {paymentUrl && (
                <Button variant="glass" full onClick={() => openLink(paymentUrl)}>
                  {t("checkout.openAgain")}
                </Button>
              )}
            </div>
          )}
        </div>
      )}

      {error && <p className="mb-3 text-center text-[13px] text-red-400">{error}</p>}

      <AnimatePresence>
        {paid && (
          <motion.div
            initial={{ opacity: 0, y: 30, scale: 0.94 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            transition={{ type: "spring", stiffness: 260, damping: 24 }}
            className="glass relative overflow-hidden p-6 text-center"
          >
            <Confetti seed={order?.id ?? 1} />
            <motion.div
              initial={{ scale: 0.4, rotate: -14, y: 40 }}
              animate={{ scale: 1, rotate: 0, y: 0 }}
              transition={{ type: "spring", stiffness: 240, damping: 16, delay: 0.05 }}
              className="mx-auto mb-3 text-[46px]"
            >
              🎫
            </motion.div>
            <h2 className="text-[21px] font-semibold">{t("checkout.paid")}</h2>
            <p className="mt-1 text-[14px] text-[color:var(--muted)]">{t("checkout.ready")}</p>
            <div className="mt-4">
              <Button
                full
                onClick={() => {
                  reset();
                  setTab("tickets");
                }}
              >
                {t("tabs.tickets")}
              </Button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {!order && (
        <div className="action-bar fixed inset-x-0 bottom-0 z-40 px-4 pb-[max(14px,env(safe-area-inset-bottom))]">
          <Button full loading={busy} onClick={() => void submit()}>
            {t("checkout.pay")} · {formatMoney(total, currency)}
          </Button>
        </div>
      )}

      <p className="mt-4 text-center text-[11px] text-[color:var(--muted)]">{lang.toUpperCase()} · {settings?.brand_name}</p>
    </div>
  );
}
