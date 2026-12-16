import { useState } from "react";

import { api } from "../api";
import { Button } from "../components/Button";
import { TelegramIcon } from "../components/SocialIcons";
import { haptic, openLink } from "../tg";
import { useStore } from "../store";

/** Обязательная подписка: без неё Mini App не открывается. */
export function SubscribeGate() {
  const { t, settings, subscription, refreshSubscription } = useStore();
  const accent = settings?.accent_color ?? "#0A84FF";
  const [checking, setChecking] = useState(false);
  const [error, setError] = useState(false);
  const channels = subscription?.channels ?? [];

  const check = async () => {
    setChecking(true);
    setError(false);
    haptic.tap();
    try {
      const result = await api.checkSubscription();
      await refreshSubscription(result);
      if (!result.all_joined) {
        setError(true);
        haptic.error();
      } else {
        haptic.success();
      }
    } catch {
      setError(true);
    } finally {
      setChecking(false);
    }
  };

  return (
    <div className="flex min-h-[100dvh] flex-col justify-center px-5 py-10">
      <div className="enter glass sheen p-6">
        <div className="mx-auto grid h-14 w-14 place-items-center rounded-2xl text-white"
             style={{ background: `linear-gradient(145deg, ${accent}, ${accent}aa)` }}>
          <TelegramIcon size={28} />
        </div>

        <h1 className="mt-5 text-center text-[24px] font-semibold tracking-tight">{t("sub.title")}</h1>
        <p className="mt-2 text-center text-[14px] leading-relaxed text-[var(--muted)]">{t("sub.text")}</p>

        <div className="mt-6 space-y-2.5">
          {channels.map((channel) => (
            <button
              key={channel.username}
              onClick={() => openLink(channel.url)}
              className="flex w-full items-center gap-3 rounded-2xl border border-[var(--glass-border)] bg-[var(--glass)] px-4 py-3 text-left transition active:scale-[0.98]"
            >
              <TelegramIcon size={22} />
              <span className="min-w-0 flex-1">
                <span className="block truncate text-[15px] font-medium">{channel.title}</span>
                <span className="block truncate text-[12px] text-[var(--muted)]">@{channel.username}</span>
              </span>
              <span className="text-[13px] font-medium" style={{ color: accent }}>
                {channel.joined ? "✓" : "→"}
              </span>
            </button>
          ))}
        </div>

        {error && <p className="mt-4 text-center text-[13px] text-red-500">{t("sub.notYet")}</p>}

        <Button className="mt-5 w-full" onClick={check} disabled={checking}>
          {checking ? t("common.loading") : t("sub.check")}
        </Button>
      </div>
    </div>
  );
}
