/** Живые эффекты и форматирование. */
import { useEffect, useState } from "react";

/** Наклон телефона и скролл двигают блик на стекле (только transform, 60+ fps). */
export function useLiquidSheen(): void {
  useEffect(() => {
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduce) return;

    let frame = 0;
    let x = 0;
    let y = 0;

    const apply = () => {
      frame = 0;
      const root = document.documentElement;
      root.style.setProperty("--sheen-x", `${30 + x * 18}%`);
      root.style.setProperty("--tilt-x", `${y * -4}deg`);
      root.style.setProperty("--tilt-y", `${x * 4}deg`);
    };

    const schedule = () => {
      if (!frame) frame = requestAnimationFrame(apply);
    };

    const onOrientation = (event: DeviceOrientationEvent) => {
      x = Math.max(-1, Math.min(1, (event.gamma ?? 0) / 45));
      y = Math.max(-1, Math.min(1, ((event.beta ?? 0) - 45) / 45));
      schedule();
    };

    const onScroll = () => {
      x = Math.max(-1, Math.min(1, window.scrollY / 600));
      schedule();
    };

    window.addEventListener("deviceorientation", onOrientation);
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => {
      window.removeEventListener("deviceorientation", onOrientation);
      window.removeEventListener("scroll", onScroll);
      if (frame) cancelAnimationFrame(frame);
    };
  }, []);
}

/** Обратный отсчёт до истечения резерва. */
export function useCountdown(target: string | null): string {
  const [now, setNow] = useState(() => Date.now());

  useEffect(() => {
    if (!target) return;
    const id = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(id);
  }, [target]);

  if (!target) return "";
  const diff = new Date(target).getTime() - now;
  if (diff <= 0) return "0:00";
  const total = Math.floor(diff / 1000);
  return `${Math.floor(total / 60)}:${String(total % 60).padStart(2, "0")}`;
}

const MONTHS: Record<string, string[]> = {
  ru: ["янв", "фев", "мар", "апр", "мая", "июн", "июл", "авг", "сен", "окт", "ноя", "дек"],
  en: ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
  uz: ["yan", "fev", "mar", "apr", "may", "iyn", "iyl", "avg", "sen", "okt", "noy", "dek"],
  uz_cyrl: ["янв", "фев", "мар", "апр", "май", "июн", "июл", "авг", "сен", "окт", "ноя", "дек"],
};

/** Своё форматирование: не зависим от ICU-локалей в вебвью Telegram. */
export function formatDate(iso: string | null, lang: string): string {
  if (!iso) return "";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "";
  const months = MONTHS[lang] ?? MONTHS.ru;
  const day = date.getDate();
  const month = months[date.getMonth()];
  const hours = String(date.getHours()).padStart(2, "0");
  const minutes = String(date.getMinutes()).padStart(2, "0");
  const withYear = date.getFullYear() !== new Date().getFullYear();
  return `${day} ${month}${withYear ? ` ${date.getFullYear()}` : ""}, ${hours}:${minutes}`;
}

export function formatMoney(amount: number, currency = "UZS"): string {
  return `${amount.toLocaleString("ru-RU").replace(/\u00a0/g, " ")} ${currency}`;
}

export function googleCalendarUrl(title: string, start: string, location: string): string {
  const from = new Date(start);
  const to = new Date(from.getTime() + 3 * 60 * 60 * 1000);
  const fmt = (date: Date) => date.toISOString().replace(/[-:]|\.\d{3}/g, "");
  const params = new URLSearchParams({
    action: "TEMPLATE",
    text: title,
    dates: `${fmt(from)}/${fmt(to)}`,
    location,
  });
  return `https://calendar.google.com/calendar/render?${params.toString()}`;
}
