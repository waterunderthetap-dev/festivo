import { useCallback, useEffect, useState } from "react";

import { api } from "../api";
import { Button } from "../components/Button";
import { ScreenHeader } from "../components/ScreenHeader";
import { useStore } from "../store";
import { haptic } from "../tg";
import type { Promo } from "../types";

export function AdminPromos() {
  const { t } = useStore();
  const [promos, setPromos] = useState<Promo[]>([]);
  const [code, setCode] = useState("");
  const [percent, setPercent] = useState("10");
  const [amount, setAmount] = useState("0");
  const [limit, setLimit] = useState("0");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const data = await api.promos();
      setPromos(data.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : t("common.error"));
    }
  }, [t]);

  useEffect(() => {
    void load();
  }, [load]);

  const create = async () => {
    if (!code.trim()) {
      setError(t("common.required"));
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await api.createPromo({
        code: code.trim().toUpperCase(),
        percent: Number(percent) || 0,
        amount: Number(amount) || 0,
        usage_limit: Number(limit) || 0,
        is_active: true,
      });
      setCode("");
      haptic.success();
      await load();
    } catch (err) {
      haptic.error();
      setError(err instanceof Error ? err.message : t("common.error"));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="relative z-10 px-4 pb-28 pt-2">
      <ScreenHeader title={t("admin.promos")} />

      <div className="glass mb-4 space-y-3 p-4">
        <input value={code} onChange={(event) => setCode(event.target.value.toUpperCase())} placeholder={t("ap.code")} className="field" />
        <div className="grid grid-cols-3 gap-2">
          <input value={percent} onChange={(event) => setPercent(event.target.value)} type="number" placeholder={t("ap.percent")} className="field" />
          <input value={amount} onChange={(event) => setAmount(event.target.value)} type="number" placeholder={t("ap.amount")} className="field" />
          <input value={limit} onChange={(event) => setLimit(event.target.value)} type="number" placeholder={t("ap.limit")} className="field" />
        </div>
        <Button full loading={busy} onClick={() => void create()}>
          {t("ap.create")}
        </Button>
        {error && <p className="text-[13px] text-red-400">{error}</p>}
      </div>

      <div className="space-y-2">
        {promos.map((promo) => (
          <div key={promo.id} className="glass flex items-center justify-between p-4">
            <div>
              <p className="text-[15px] font-semibold">{promo.code}</p>
              <p className="text-[12px] text-[color:var(--muted)]">
                {promo.percent > 0 ? `${promo.percent}%` : `${promo.amount}`} · {t("ap.used")}: {promo.used}
                {promo.usage_limit > 0 ? ` / ${promo.usage_limit}` : ""}
              </p>
            </div>
            <span
              className="rounded-pill px-2.5 py-1 text-[11px] font-semibold"
              style={{
                background: promo.is_active ? "rgba(48,209,88,.18)" : "rgba(142,142,147,.18)",
                color: promo.is_active ? "#30d158" : "var(--muted)",
              }}
            >
              {promo.is_active ? "on" : "off"}
            </span>
          </div>
        ))}
        {promos.length === 0 && <p className="text-center text-[14px] text-[color:var(--muted)]">{t("common.empty")}</p>}
      </div>
    </div>
  );
}
