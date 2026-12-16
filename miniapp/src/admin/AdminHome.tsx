import { useEffect, useState } from "react";

import { api } from "../api";
import { ScreenHeader } from "../components/ScreenHeader";
import { Skeleton } from "../components/Skeleton";
import { formatMoney } from "../hooks";
import { useNav } from "../nav";
import { useStore } from "../store";
import type { Stats } from "../types";

export function AdminHome() {
  const { t } = useStore();
  const { push } = useNav();
  const [stats, setStats] = useState<Stats | null>(null);

  useEffect(() => {
    api.stats().then(setStats).catch(() => undefined);
  }, []);

  const cards = [
    { label: t("admin.revenue"), value: stats ? formatMoney(stats.revenue) : "—" },
    { label: t("common.today"), value: stats ? formatMoney(stats.revenue_today) : "—" },
    { label: t("admin.orders"), value: stats ? String(stats.orders) : "—" },
    { label: t("admin.tickets"), value: stats ? String(stats.tickets_sold) : "—" },
  ];

  const links: { label: string; route: Parameters<typeof push>[0] }[] = [
    { label: t("admin.events"), route: { name: "adminEvents" } },
    { label: t("admin.orders"), route: { name: "adminOrders" } },
    { label: t("admin.promos"), route: { name: "adminPromos" } },
    { label: t("admin.users"), route: { name: "adminUsers" } },
    { label: t("admin.broadcast"), route: { name: "adminBroadcast" } },
    { label: t("admin.settings"), route: { name: "adminSettings" } },
    { label: t("admin.logs"), route: { name: "adminLogs" } },
  ];

  const max = Math.max(1, ...(stats?.by_day.map((day) => day.value) ?? [1]));

  return (
    <div className="relative z-10 px-4 pb-28 pt-2">
      <ScreenHeader title={t("admin.title")} />

      <div className="mb-4 grid grid-cols-2 gap-3">
        {cards.map((card) => (
          <div key={card.label} className="glass p-4">
            <p className="text-[11px] uppercase tracking-wide text-[color:var(--muted)]">{card.label}</p>
            {stats ? <p className="mt-1 text-[17px] font-semibold">{card.value}</p> : <Skeleton className="mt-2 h-5 w-20" />}
          </div>
        ))}
      </div>

      {stats && stats.pending_review > 0 && (
        <button
          onClick={() => push({ name: "adminOrders" })}
          className="glass mb-4 flex w-full items-center justify-between p-4 text-left"
          style={{ borderColor: "var(--accent)" }}
        >
          <span className="text-[15px] font-medium">{t("admin.review")}</span>
          <span className="rounded-pill px-2.5 py-1 text-[13px] font-semibold" style={{ background: "var(--accent)", color: "#fff" }}>
            {stats.pending_review}
          </span>
        </button>
      )}

      {stats && stats.by_day.length > 0 && (
        <div className="glass mb-4 p-4">
          <p className="mb-3 text-[13px] uppercase tracking-wide text-[color:var(--muted)]">{t("admin.revenue")}</p>
          <div className="flex h-24 items-end gap-1">
            {stats.by_day.slice(-14).map((day) => (
              <div
                key={day.date}
                className="flex-1 rounded-t-md"
                style={{
                  height: `${Math.max(6, (day.value / max) * 100)}%`,
                  background: "linear-gradient(180deg, var(--accent), transparent)",
                }}
                title={`${day.date}: ${day.value}`}
              />
            ))}
          </div>
        </div>
      )}

      {stats && stats.top_events.length > 0 && (
        <div className="glass mb-4 p-4">
          <p className="mb-2 text-[13px] uppercase tracking-wide text-[color:var(--muted)]">{t("admin.topEvents")}</p>
          <div className="space-y-1.5">
            {stats.top_events.map((event) => (
              <div key={event.id} className="flex items-center justify-between text-[14px]">
                <span className="line-clamp-1 pr-2">{event.title}</span>
                <span className="shrink-0 font-medium">{formatMoney(event.revenue)}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="space-y-2">
        {links.map((link) => (
          <button
            key={link.label}
            onClick={() => push(link.route)}
            className="glass press flex w-full items-center justify-between p-4 text-[15px]"
          >
            <span>{link.label}</span>
            <span className="text-[color:var(--muted)]">›</span>
          </button>
        ))}
      </div>
    </div>
  );
}
