/** Глобальное состояние: пользователь, настройки бренда, язык, тема. */
import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";

import { api, setApiLang } from "./api";
import { makeT } from "./i18n";
import { inTelegram, initTelegram, tg } from "./tg";
import type { BrandSettings, Lang, Me, Subscription } from "./types";

export type Theme = "dark" | "light";

interface Store {
  me: Me | null;
  settings: BrandSettings | null;
  providers: string[];
  lang: Lang;
  theme: Theme;
  loading: boolean;
  error: string | null;
  subscription: Subscription | null;
  /** растёт, когда данные на сайте обновились: экраны перечитывают каталог сами */
  dataVersion: number;
  refreshSubscription: (next?: Subscription) => Promise<void>;
  t: (key: string) => string;
  setLang: (lang: Lang) => void;
  setTheme: (theme: Theme) => void;
  refresh: () => Promise<void>;
}

const StoreContext = createContext<Store | null>(null);

const FALLBACK_SETTINGS: BrandSettings = {
  brand_name: "Золотая молодёжь",
  accent_color: "#0A84FF",
  logo_url: null,
  support_contact: "",
  support_url: null,
  payments_note: "",
  card_number: "",
  card_holder: "",
  enabled_providers: ["manual"],
  terms_url: null,
  welcome_text: {},
  instagram_url: null,
  telegram_group_url: null,
  telegram_channel_url: null,
  subscription_gate: true,
  mode: "server",
  bot_username: null,
  about_text: {},
  creator: { name: null, role: null, photo_url: null, instagram_url: null, telegram_url: null, bio: {} },
};

const LANG_KEY = "festivo_lang";

function detectLang(): Lang {
  try {
    const saved = localStorage.getItem(LANG_KEY);
    if (saved === "ru" || saved === "uz" || saved === "uz_cyrl" || saved === "en") return saved;
  } catch {
    /* хранилище недоступно: берём язык Telegram */
  }
  const fromTg = tg?.initDataUnsafe?.user?.language_code ?? "";
  if (fromTg.startsWith("ru")) return "ru";
  if (fromTg.startsWith("en")) return "en";
  return "uz";
}

function applyTheme(theme: Theme, accent: string): void {
  const background = theme === "dark" ? "#07070b" : "#eef0f5";
  document.documentElement.dataset.theme = theme;
  document.documentElement.style.setProperty("--accent", accent);
  document.documentElement.style.setProperty("--accent-soft", `${accent}29`);
  document.querySelector('meta[name="theme-color"]')?.setAttribute("content", background);
  // Шапка Telegram в тон теме приложения
  tg?.setHeaderColor?.(background);
  tg?.setBackgroundColor?.(background);
}

export function StoreProvider({ children }: { children: ReactNode }) {
  const [me, setMe] = useState<Me | null>(null);
  const [settings, setSettings] = useState<BrandSettings | null>(null);
  const [providers, setProviders] = useState<string[]>(["manual"]);
  const [lang, setLangState] = useState<Lang>(() => {
    const initial = detectLang();
    setApiLang(initial); // до первого рендера детей, иначе данные придут на чужом языке
    return initial;
  });
  const [theme, setThemeState] = useState<Theme>(tg?.colorScheme === "light" ? "light" : "dark");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [subscription, setSubscription] = useState<Subscription | null>(null);
  const [dataVersion, setDataVersion] = useState(0);

  const refresh = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.session();
      setMe(data.me);
      setSettings({ ...FALLBACK_SETTINGS, ...(data.settings as Partial<BrandSettings>) });
      setProviders(data.providers);
      setSubscription(data.subscription ?? null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "network error");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    initTelegram();
    void refresh();
  }, [refresh]);

  useEffect(() => {
    setApiLang(lang);
  }, [lang]);

  // Каталог обновляется сам: раз в 30 секунд сравниваем события с сайтом.
  // Правка в админке → коммит → Pages → здесь появляется без перезапуска.
  useEffect(() => {
    // только статический режим: в локальной версии каталог отдаёт API
    if (import.meta.env.VITE_DATA_MODE !== "static") return;
    const base = import.meta.env.BASE_URL ?? "/";
    let stopped = false;
    let seen = "";
    const tick = async () => {
      if (document.visibilityState === "hidden") return;
      try {
        const response = await fetch(`${base}data/events.json?t=${Date.now()}`, { cache: "no-store" });
        if (!response.ok) return;
        const text = await response.text();
        if (stopped) return;
        if (seen && text !== seen) {
          setDataVersion((value) => value + 1);
          void refresh();
        }
        seen = text;
      } catch {
        /* сеть пропала — просто попробуем на следующем тике */
      }
    };
    void tick();
    const id = window.setInterval(tick, 30000);
    const onVisible = () => {
      if (document.visibilityState === "visible") void tick();
    };
    document.addEventListener("visibilitychange", onVisible);
    return () => {
      stopped = true;
      window.clearInterval(id);
      document.removeEventListener("visibilitychange", onVisible);
    };
  }, [refresh]);

  useEffect(() => {
    applyTheme(theme, settings?.accent_color ?? "#0A84FF");
  }, [theme, settings?.accent_color]);

  const refreshSubscription = useCallback(async (next?: Subscription) => {
    const value = next ?? (await api.checkSubscription());
    setSubscription(value);
  }, []);

  const setLang = useCallback((next: Lang) => {
    setApiLang(next);
    setLangState(next);
    try {
      localStorage.setItem(LANG_KEY, next);
    } catch {
      /* не критично */
    }
  }, []);

  const value = useMemo<Store>(
    () => ({
      me,
      settings,
      providers,
      lang,
      theme,
      loading,
      error,
      subscription,
      dataVersion,
      refreshSubscription,
      t: makeT(lang),
      setLang,
      setTheme: setThemeState,
      refresh,
    }),
    [me, settings, providers, lang, theme, loading, error, subscription, refreshSubscription, setLang, refresh],
  );

  return <StoreContext.Provider value={value}>{children}</StoreContext.Provider>;
}

export function useStore(): Store {
  const ctx = useContext(StoreContext);
  if (!ctx) throw new Error("useStore must be used inside StoreProvider");
  return ctx;
}

export const isBrowserPreview = !inTelegram;
