import { useEffect, useState } from "react";

import { api } from "../api";
import { Button } from "../components/Button";
import { ScreenHeader } from "../components/ScreenHeader";
import { useNav } from "../nav";
import { useStore } from "../store";
import { haptic } from "../tg";

/** Настройки бренда, соцсетей, подписки и создателя. Всё меняется без деплоя. */
export function AdminSettings() {
  const { t, refresh } = useStore();
  const { push } = useNav();
  const [form, setForm] = useState({
    brand_name: "",
    accent_color: "#0A84FF",
    card_number: "",
    card_holder: "",
    support_contact: "",
    payments_note: "",
    instagram_url: "",
    telegram_group_url: "",
    telegram_channel_url: "",
    subscription_gate: true,
    channels_text: "",
    creator_name: "",
    creator_role: "",
    creator_photo: "",
    creator_instagram: "",
    creator_telegram: "",
    creator_bio_ru: "",
    creator_bio_uz: "",
    about_ru: "",
    about_uz: "",
  });
  const [providers, setProviders] = useState<string[]>(["manual"]);
  const [busy, setBusy] = useState(false);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    api
      .settings()
      .then((data) => {
        const creator = (data.creator ?? {}) as Record<string, unknown>;
        const bio = (creator.bio ?? {}) as Record<string, string>;
        const about = (data.about_text ?? {}) as Record<string, string>;
        const channels = Array.isArray(data.required_channels) ? (data.required_channels as Record<string, string>[]) : [];
        setForm({
          brand_name: String(data.brand_name ?? ""),
          accent_color: String(data.accent_color ?? "#0A84FF"),
          card_number: String(data.card_number ?? ""),
          card_holder: String(data.card_holder ?? ""),
          support_contact: String(data.support_contact ?? ""),
          payments_note: String(data.payments_note ?? ""),
          instagram_url: String(data.instagram_url ?? ""),
          telegram_group_url: String(data.telegram_group_url ?? ""),
          telegram_channel_url: String(data.telegram_channel_url ?? ""),
          subscription_gate: Boolean(data.subscription_gate ?? true),
          channels_text: channels
            .map((c) => `${c.username ?? ""}${c.title ? ` | ${c.title}` : ""}`.trim())
            .join("\n"),
          creator_name: String(creator.name ?? ""),
          creator_role: String(creator.role ?? ""),
          creator_photo: String(creator.photo_url ?? ""),
          creator_instagram: String(creator.instagram_url ?? ""),
          creator_telegram: String(creator.telegram_url ?? ""),
          creator_bio_ru: String(bio.ru ?? ""),
          creator_bio_uz: String(bio.uz ?? ""),
          about_ru: String(about.ru ?? ""),
          about_uz: String(about.uz ?? ""),
        });
        setProviders(Array.isArray(data.enabled_providers) ? (data.enabled_providers as string[]) : ["manual"]);
      })
      .catch(() => undefined);
  }, []);

  const save = async () => {
    setBusy(true);
    try {
      const required_channels = form.channels_text
        .split("\n")
        .map((line) => line.trim())
        .filter(Boolean)
        .map((line) => {
          const [username, title] = line.split("|").map((part) => part.trim());
          const clean = username.replace(/^@/, "").replace(/^https?:\/\/t\.me\//, "");
          return { username: clean, title: title || `@${clean}`, url: `https://t.me/${clean}` };
        });

      await api.saveSettings({
        brand_name: form.brand_name,
        accent_color: form.accent_color,
        card_number: form.card_number,
        card_holder: form.card_holder,
        support_contact: form.support_contact,
        payments_note: form.payments_note,
        instagram_url: form.instagram_url || null,
        telegram_group_url: form.telegram_group_url || null,
        telegram_channel_url: form.telegram_channel_url || null,
        subscription_gate: form.subscription_gate,
        required_channels,
        about_text: { uz: form.about_uz, uz_cyrl: form.about_uz, ru: form.about_ru, en: form.about_ru },
        creator: {
          name: form.creator_name || null,
          role: form.creator_role || null,
          photo_url: form.creator_photo || null,
          instagram_url: form.creator_instagram || null,
          telegram_url: form.creator_telegram || null,
          bio: { uz: form.creator_bio_uz, uz_cyrl: form.creator_bio_uz, ru: form.creator_bio_ru, en: form.creator_bio_ru },
        },
        enabled_providers: providers,
      });
      await refresh();
      haptic.success();
      setSaved(true);
      window.setTimeout(() => setSaved(false), 2000);
    } catch {
      haptic.error();
    } finally {
      setBusy(false);
    }
  };

  const field = (key: keyof typeof form, label: string, type = "text") => (
    <div>
      <p className="mb-1 text-[13px] text-[color:var(--muted)]">{label}</p>
      <input
        type={type}
        value={String(form[key])}
        onChange={(event) => setForm((prev) => ({ ...prev, [key]: event.target.value }))}
        className="field"
      />
    </div>
  );

  const area = (key: keyof typeof form, label: string, rows = 3) => (
    <div>
      <p className="mb-1 text-[13px] text-[color:var(--muted)]">{label}</p>
      <textarea
        rows={rows}
        value={String(form[key])}
        onChange={(event) => setForm((prev) => ({ ...prev, [key]: event.target.value }))}
        className="field"
      />
    </div>
  );

  return (
    <div className="relative z-10 px-4 pb-32 pt-2">
      <ScreenHeader title={t("admin.settings")} />

      <div className="glass space-y-3 p-4">
        {field("brand_name", t("as.brand"))}
        {field("accent_color", t("as.accent"), "color")}
        {field("support_contact", t("as.support"))}
        {field("card_holder", t("checkout.cardHolder"))}
        {field("card_number", t("checkout.cardNumber"))}
        {field("payments_note", t("as.paymentsNote"))}
      </div>

      <div className="glass mt-3 space-y-3 p-4">
        <p className="text-[12px] uppercase tracking-[0.16em] text-[var(--muted)]">{t("about.socials")}</p>
        {field("instagram_url", t("as.instagram"))}
        {field("telegram_group_url", t("as.telegramGroup"))}
        {field("telegram_channel_url", t("as.telegramChannel"))}
      </div>

      <div className="glass mt-3 space-y-3 p-4">
        <label className="flex items-center justify-between">
          <span className="text-[14px] font-medium">{t("as.gate")}</span>
          <input
            type="checkbox"
            checked={form.subscription_gate}
            onChange={(event) => setForm((prev) => ({ ...prev, subscription_gate: event.target.checked }))}
            className="h-5 w-5 accent-[color:var(--accent)]"
          />
        </label>
        <p className="text-[12px] text-[var(--muted)]">{t("as.gateHint")}</p>
        {area("channels_text", t("as.channels"), 2)}
        <p className="text-[12px] text-[var(--muted)]">
          festivo_news | Festivo news
        </p>
      </div>

      <div className="glass mt-3 space-y-3 p-4">
        <p className="text-[12px] uppercase tracking-[0.16em] text-[var(--muted)]">{t("as.creator")}</p>
        {field("creator_name", t("as.creatorName"))}
        {field("creator_role", t("as.creatorRole"))}
        {field("creator_photo", t("as.creatorPhoto"))}
        {field("creator_instagram", t("as.instagram"))}
        {field("creator_telegram", t("about.telegramGroup"))}
        {area("creator_bio_ru", `${t("as.creatorBio")} — RU`, 2)}
        {area("creator_bio_uz", `${t("as.creatorBio")} — UZ`, 2)}
      </div>

      <div className="glass mt-3 space-y-3 p-4">
        <p className="text-[12px] uppercase tracking-[0.16em] text-[var(--muted)]">{t("as.about")}</p>
        {area("about_ru", "RU", 3)}
        {area("about_uz", "UZ", 3)}
      </div>

      <div className="glass mt-3 p-4">
        <p className="mb-2 text-[13px] text-[color:var(--muted)]">{t("as.providers")}</p>
        <div className="flex flex-wrap gap-2">
          {["manual", "click", "payme"].map((name) => (
            <button
              key={name}
              onClick={() =>
                setProviders((prev) => (prev.includes(name) ? prev.filter((p) => p !== name) : [...prev, name]))
              }
              className="chip press"
              style={providers.includes(name) ? { background: "var(--accent)", color: "#fff" } : undefined}
            >
              {name}
            </button>
          ))}
        </div>
        <p className="mt-2 text-[12px] text-[color:var(--muted)]">{t("as.providersHint")}</p>
      </div>

      <button
        onClick={() => push({ name: "adminVenues" })}
        className="glass press mt-3 flex w-full items-center justify-between p-4 text-[15px]"
      >
        <span>{t("admin.venues")}</span>
        <span className="text-[color:var(--muted)]">›</span>
      </button>

      <button
        onClick={() => push({ name: "adminLogs" })}
        className="glass press mt-3 flex w-full items-center justify-between p-4 text-[15px]"
      >
        <span>{t("admin.logs")}</span>
        <span className="text-[color:var(--muted)]">›</span>
      </button>

      <div className="action-bar fixed inset-x-0 bottom-0 z-40 px-4 pb-[max(14px,env(safe-area-inset-bottom))]">
        <Button full loading={busy} onClick={() => void save()}>
          {saved ? `✓ ${t("common.saved")}` : t("common.save")}
        </Button>
      </div>
    </div>
  );
}
