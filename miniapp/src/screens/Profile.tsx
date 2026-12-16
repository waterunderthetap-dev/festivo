import { motion } from "framer-motion";
import { useEffect, useState } from "react";

import { api } from "../api";
import { Button } from "../components/Button";
import { InstagramIcon, TelegramIcon } from "../components/SocialIcons";
import { LANGS } from "../i18n";
import { formatDate, formatMoney } from "../hooks";
import { useNav } from "../nav";
import { isBrowserPreview, useStore } from "../store";
import { haptic, openBot, openLink } from "../tg";
import type { Lang, Order } from "../types";

export function Profile() {
  const { me, t, lang, setLang, theme, setTheme, settings } = useStore();
  const { push } = useNav();
  const botMode = settings?.mode === "bot";
  const [orders, setOrders] = useState<Order[]>([]);
  const [message, setMessage] = useState("");
  const [sent, setSent] = useState(false);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api
      .myOrders()
      .then((data) => setOrders(data.items))
      .catch(() => setOrders([]));
  }, []);

  const send = async () => {
    if (!message.trim()) return;
    setBusy(true);
    try {
      await api.support(message.trim());
      setSent(true);
      setMessage("");
      haptic.success();
    } catch {
      haptic.error();
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="safe-bottom relative z-10 px-4 pt-2">
      <header className="safe-top mb-5">
        <h1 className="title-large">{t("profile.title")}</h1>
      </header>

      <div className="glass sheen mb-4 flex items-center gap-4 p-4">
        <div
          className="grid h-14 w-14 shrink-0 place-items-center overflow-hidden rounded-full text-[20px] font-semibold text-white"
          style={{ background: "linear-gradient(135deg, var(--accent), #5e5ce6)" }}
        >
          {me?.avatar ? (
            <img src={me.avatar} alt="" className="h-full w-full object-cover" />
          ) : (
            (me?.first_name ?? "F").slice(0, 1).toUpperCase()
          )}
        </div>
        <div className="min-w-0 flex-1">
          <p className="truncate text-[17px] font-semibold">
            {[me?.first_name, me?.last_name].filter(Boolean).join(" ") || t("profile.you")}
          </p>
          <p className="truncate text-[13px] text-[color:var(--muted)]">
            {me?.username ? `@${me.username}` : t("profile.you")}
          </p>
          <p className="mt-0.5 truncate text-[11px] text-[color:var(--muted)] opacity-70">
            {t("profile.telegramId")}: {me?.id}
          </p>
        </div>
      </div>

      <section className="glass mb-4 p-4">
        <p className="mb-3 text-[13px] uppercase tracking-wide text-[color:var(--muted)]">{t("profile.language")}</p>
        <div className="grid grid-cols-2 gap-2">
          {LANGS.map((item) => (
            <button
              key={item.code}
              onClick={() => {
                haptic.select();
                setLang(item.code as Lang);
              }}
              className="rounded-2xl border px-3 py-2.5 text-[14px] font-medium"
              style={{
                borderColor: lang === item.code ? "var(--accent)" : "var(--glass-border)",
                background: lang === item.code ? "var(--accent-soft)" : "transparent",
              }}
            >
              {item.label}
            </button>
          ))}
        </div>
      </section>

      <section className="glass mb-4 flex items-center justify-between p-4">
        <span className="text-[15px]">
          {t("profile.theme")} · {theme === "dark" ? t("profile.dark") : t("profile.light")}
        </span>
        <button
          onClick={() => {
            haptic.tap();
            setTheme(theme === "dark" ? "light" : "dark");
          }}
          className="relative h-8 w-14 rounded-pill"
          style={{ background: theme === "dark" ? "var(--accent)" : "var(--field)" }}
        >
          <motion.span
            layout
            transition={{ type: "spring", stiffness: 400, damping: 30 }}
            className="absolute top-1 h-6 w-6 rounded-full bg-white shadow"
            style={{ left: theme === "dark" ? 28 : 4 }}
          />
        </button>
      </section>

      {orders.length > 0 && (
        <section className="glass mb-4 p-4">
          <p className="mb-3 text-[13px] uppercase tracking-wide text-[color:var(--muted)]">{t("profile.orders")}</p>
          <div className="space-y-2">
            {orders.slice(0, 5).map((order) => (
              <div key={order.id} className="flex items-center justify-between text-[14px]">
                <span className="text-[color:var(--muted)]">
                  #{order.id} · {formatDate(order.created_at, lang)}
                </span>
                <span className="font-medium">{formatMoney(order.total, order.currency)}</span>
              </div>
            ))}
          </div>
        </section>
      )}

      <section className="glass mb-4 p-4">
        <p className="mb-2 text-[13px] uppercase tracking-wide text-[color:var(--muted)]">{t("profile.support")}</p>
        {botMode ? (
          <>
            <Button full onClick={() => settings?.bot_username && openBot(settings.bot_username, "support")}>
              {t("profile.openChat")}
            </Button>
          </>
        ) : (
          <>
            <textarea
              value={message}
              onChange={(event) => setMessage(event.target.value)}
              placeholder={t("profile.supportPlaceholder")}
              rows={3}
              className="field resize-none"
            />
            <div className="mt-3 flex items-center gap-2">
              <Button loading={busy} onClick={() => void send()} disabled={!message.trim()}>
                {t("profile.send")}
              </Button>
              {sent && <span className="text-[12px]" style={{ color: "var(--accent)" }}>{t("profile.supportSent")}</span>}
              {settings?.support_contact && (
                <button
                  onClick={() => openLink(`https://t.me/${settings.support_contact.replace("@", "")}`)}
                  className="ml-auto text-[13px]"
                  style={{ color: "var(--accent)" }}
                >
                  {settings.support_contact}
                </button>
              )}
            </div>
          </>
        )}
      </section>

      <section className="glass mb-4 overflow-hidden p-0">
        {settings?.instagram_url && (
          <button
            onClick={() => openLink(settings.instagram_url as string)}
            className="flex w-full items-center gap-3 px-4 py-3.5 text-left active:opacity-70"
          >
            <InstagramIcon size={20} />
            <span className="flex-1">
              <span className="block text-[15px] font-medium">{t("about.instagram")}</span>
              <span className="block text-[12px] text-[color:var(--muted)]">@zalatie_uz</span>
            </span>
            <span className="text-[color:var(--muted)]">›</span>
          </button>
        )}
        {settings?.telegram_group_url && (
          <button
            onClick={() => openLink(settings.telegram_group_url as string)}
            className="flex w-full items-center gap-3 border-t border-[var(--glass-border)] px-4 py-3.5 text-left active:opacity-70"
          >
            <TelegramIcon size={20} />
            <span className="flex-1">
              <span className="block text-[15px] font-medium">{t("about.telegramGroup")}</span>
              <span className="block text-[12px] text-[color:var(--muted)]">@zalatie</span>
            </span>
            <span className="text-[color:var(--muted)]">›</span>
          </button>
        )}
        <button
          onClick={() => push({ name: "about" })}
          className={`flex w-full items-center gap-3 px-4 py-3.5 text-left active:opacity-70 ${
            settings?.instagram_url || settings?.telegram_group_url ? "border-t border-[var(--glass-border)]" : ""
          }`}
        >
          <span className="grid h-5 w-5 place-items-center text-[15px]">ℹ️</span>
          <span className="flex-1 text-[15px] font-medium">{t("about.title")}</span>
          <span className="text-[color:var(--muted)]">›</span>
        </button>
      </section>

      {me?.is_staff && (
        <section className="mb-4 space-y-2">
          <button
            onClick={() => push({ name: "scan" })}
            className="glass press flex w-full items-center justify-between p-4 text-[15px]"
          >
            <span>{t("profile.scanner")}</span>
            <span className="text-[color:var(--muted)]">▣</span>
          </button>
          {me?.is_admin && (
            <button
              onClick={() => push({ name: "admin" })}
              className="glass press flex w-full items-center justify-between p-4 text-[15px]"
            >
              <span>{t("profile.admin")}</span>
              <span className="text-[color:var(--muted)]">›</span>
            </button>
          )}
        </section>
      )}

      {isBrowserPreview && (
        <p className="mt-4 text-center text-[12px] text-[color:var(--muted)]">{t("profile.preview")}</p>
      )}
    </div>
  );
}
