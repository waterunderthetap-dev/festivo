
import { InstagramIcon, TelegramIcon } from "../components/SocialIcons";
import { ScreenHeader } from "../components/ScreenHeader";
import { openLink } from "../tg";
import { useStore } from "../store";

/** О проекте: создатель, соцсети, версия. */
export function About() {
  const { t, settings, lang } = useStore();
  const accent = settings?.accent_color ?? "#0A84FF";
  const creator = settings?.creator;
  const aboutText = (settings?.about_text as Record<string, string>)?.[lang] || "";
  const bio = (creator?.bio as Record<string, string>)?.[lang] || "";

  const socials = [
    { key: "ig", label: t("about.instagram"), url: settings?.instagram_url, icon: <InstagramIcon size={22} /> },
    { key: "tg-group", label: t("about.telegramGroup"), url: settings?.telegram_group_url, icon: <TelegramIcon size={22} /> },
    { key: "tg-channel", label: t("about.telegramChannel"), url: settings?.telegram_channel_url, icon: <TelegramIcon size={22} /> },
  ].filter((item) => Boolean(item.url));

  return (
    <div className="safe-bottom">
      <ScreenHeader title={t("about.title")} />

      {creator?.name && (
        <div className="enter glass sheen mx-5 mt-3 p-5">
          <p className="text-[12px] uppercase tracking-[0.18em] text-[var(--muted)]">{t("about.creator")}</p>
          <div className="mt-3 flex items-center gap-4">
            {creator.photo_url ? (
              <img src={creator.photo_url} alt="" className="h-16 w-16 rounded-[22px] object-cover" />
            ) : (
              <div
                className="grid h-16 w-16 place-items-center rounded-[22px] text-[22px] font-semibold text-white"
                style={{ background: `linear-gradient(145deg, ${accent}, ${accent}aa)` }}
              >
                {creator.name.slice(0, 1)}
              </div>
            )}
            <div className="min-w-0">
              <p className="truncate text-[18px] font-semibold">{creator.name}</p>
              {creator.role && <p className="truncate text-[13px] text-[var(--muted)]">{creator.role}</p>}
            </div>
          </div>
          {bio && <p className="mt-4 text-[14px] leading-relaxed">{bio}</p>}
          <div className="mt-4 flex gap-2">
            {creator.instagram_url && (
              <button
                onClick={() => openLink(creator.instagram_url as string)}
                className="flex flex-1 items-center justify-center gap-2 rounded-2xl border border-[var(--glass-border)] py-2.5 text-[13px] font-medium active:scale-[0.98]"
              >
                <InstagramIcon size={18} /> Instagram
              </button>
            )}
            {creator.telegram_url && (
              <button
                onClick={() => openLink(creator.telegram_url as string)}
                className="flex flex-1 items-center justify-center gap-2 rounded-2xl border border-[var(--glass-border)] py-2.5 text-[13px] font-medium active:scale-[0.98]"
              >
                <TelegramIcon size={18} /> Telegram
              </button>
            )}
          </div>
        </div>
      )}

      {aboutText && (
        <div className="glass mx-5 mt-3 p-5">
          <p className="text-[12px] uppercase tracking-[0.18em] text-[var(--muted)]">{t("about.aboutApp")}</p>
          <p className="mt-3 whitespace-pre-line text-[14px] leading-relaxed">{aboutText}</p>
        </div>
      )}

      {socials.length > 0 && (
        <div className="glass mx-5 mt-3 overflow-hidden p-0">
          <p className="px-5 pt-4 text-[12px] uppercase tracking-[0.18em] text-[var(--muted)]">{t("about.socials")}</p>
          {socials.map((item, index) => (
            <button
              key={item.key}
              onClick={() => openLink(item.url as string)}
              className={`flex w-full items-center gap-3 px-5 py-3.5 text-left active:opacity-70 ${
                index > 0 ? "border-t border-[var(--glass-border)]" : ""
              }`}
            >
              {item.icon}
              <span className="flex-1 text-[15px] font-medium">{item.label}</span>
              <span className="text-[var(--muted)]">›</span>
            </button>
          ))}
        </div>
      )}

      <p className="mt-6 text-center text-[12px] text-[var(--muted)]">
        {t("about.version")} 1.0 · {settings?.brand_name}
      </p>
    </div>
  );
}
