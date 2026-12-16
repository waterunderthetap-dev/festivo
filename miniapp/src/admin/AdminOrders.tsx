import { useCallback, useEffect, useState } from "react";

import { api } from "../api";
import { Button } from "../components/Button";
import { ScreenHeader } from "../components/ScreenHeader";
import { formatDate, formatMoney } from "../hooks";
import { openLink } from "../tg";
import { useStore } from "../store";
import { haptic } from "../tg";
import type { Order } from "../types";

const TABS = ["all", "review", "paid", "created", "cancelled"] as const;

export function AdminOrders() {
  const { t, lang, me } = useStore();
  const [tab, setTab] = useState<(typeof TABS)[number]>("review");
  const [orders, setOrders] = useState<Order[]>([]);
  const [query, setQuery] = useState("");
  const [busyId, setBusyId] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const data = await api.adminOrders(tab, query);
      setOrders(data.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : t("common.error"));
    }
  }, [tab, query]);

  useEffect(() => {
    void load();
  }, [load]);

  const act = async (order: Order, action: "confirm" | "refund") => {
    setBusyId(order.id);
    haptic.medium();
    try {
      if (action === "confirm") await api.confirmOrder(order.id);
      else await api.refundOrder(order.id);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : t("common.error"));
    } finally {
      setBusyId(null);
    }
  };

  return (
    <div className="relative z-10 px-4 pb-28 pt-2">
      <ScreenHeader
        title={t("admin.orders")}
        right={
          me?.role === "owner" || me?.is_admin ? (
            <button
              onClick={() => openLink(api.exportCsvUrl())}
              className="glass rounded-pill px-3 py-2 text-[12px] font-medium"
            >
              CSV
            </button>
          ) : undefined
        }
      />

      <div className="no-scrollbar -mx-4 mb-3 flex gap-2 overflow-x-auto px-4">
        {TABS.map((value) => (
          <button
            key={value}
            onClick={() => setTab(value)}
            className="chip press"
            style={tab === value ? { background: "var(--accent)", color: "#fff" } : undefined}
          >
            {value === "all" ? t("common.all") : t(`ao.status.${value}`)}
          </button>
        ))}
      </div>

      <input
        value={query}
        onChange={(event) => setQuery(event.target.value)}
        placeholder={t("common.search")}
        className="field mb-3"
      />

      {error && <p className="mb-3 text-[13px] text-red-400">{error}</p>}

      <div className="space-y-3">
        {orders.map((order) => (
          <div key={order.id} className="glass p-4">
            <div className="flex items-start justify-between">
              <div>
                <p className="text-[15px] font-semibold">#{order.id}</p>
                <p className="text-[13px] text-[color:var(--muted)]">{formatDate(order.created_at, lang)}</p>
                <p className="text-[12px] text-[color:var(--muted)]">
                  {order.provider} · {t(`ao.status.${order.status}`)}
                </p>
              </div>
              <p className="text-[16px] font-semibold">{formatMoney(order.total, order.currency)}</p>
            </div>

            <div className="mt-2 space-y-1">
              {order.items.map((item, index) => (
                <p key={index} className="text-[13px] text-[color:var(--muted)]">
                  {item.title} × {item.qty}
                </p>
              ))}
            </div>

            {order.receipt_url && (
              <a href={order.receipt_url} target="_blank" rel="noreferrer" className="mt-2 block text-[13px]" style={{ color: "var(--accent)" }}>
                {t("ao.openReceipt")}
              </a>
            )}

            <div className="mt-3 flex gap-2">
              {order.status !== "paid" && order.status !== "refunded" && (
                <Button loading={busyId === order.id} onClick={() => void act(order, "confirm")}>
                  {t("admin.confirm")}
                </Button>
              )}
              {order.status === "paid" && (
                <Button variant="glass" loading={busyId === order.id} onClick={() => void act(order, "refund")}>
                  {t("admin.refund")}
                </Button>
              )}
            </div>
          </div>
        ))}
        {orders.length === 0 && <p className="text-center text-[14px] text-[color:var(--muted)]">{t("common.empty")}</p>}
      </div>
    </div>
  );
}
