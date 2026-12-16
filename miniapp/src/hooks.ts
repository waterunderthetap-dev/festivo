/** Живые эффекты и форматирование. */
import { useEffect, useState } from "react";

/** Раньше блик следил за наклоном и скроллом и перерисовывал страницу на каждый
 *  тик. Теперь он статичный: плавность важнее. Хук оставлен для совместимости. */
export function useLiquidSheen(): void {}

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
/** Все события проходят в Узбекистане: показываем ташкентское время на любом устройстве. */
const TZ = "Asia/Tashkent";

function tashkentParts(date: Date): { day: number; month: number; year: number; hours: string; minutes: string } {
  const parts = new Intl.DateTimeFormat("en-GB", {
    timeZone: TZ, day: "numeric", month: "numeric", year: "numeric",
    hour: "2-digit", minute: "2-digit", hourCycle: "h23",
  }).formatToParts(date);
  const get = (type: string) => parts.find((part) => part.type === type)?.value ?? "0";
  return { day: Number(get("day")), month: Number(get("month")) - 1, year: Number(get("year")), hours: get("hour"), minutes: get("minute") };
}

export function formatDate(iso: string | null, lang: string): string {
  if (!iso) return "";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "";
  const months = MONTHS[lang] ?? MONTHS.ru;
  const p = tashkentParts(date);
  const withYear = p.year !== tashkentParts(new Date()).year;
  return `${p.day} ${months[p.month]}${withYear ? ` ${p.year}` : ""}, ${p.hours}:${p.minutes}`;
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
