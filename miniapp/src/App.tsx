import { useReducedMotion } from "framer-motion";
import { useEffect, useState } from "react";

import { AdminBroadcast } from "./admin/AdminBroadcast";
import { AdminEventEdit } from "./admin/AdminEventEdit";
import { AdminEvents } from "./admin/AdminEvents";
import { AdminHome } from "./admin/AdminHome";
import { AdminStatic } from "./admin/AdminStatic";
import { AdminLogs } from "./admin/AdminLogs";
import { AdminOrders } from "./admin/AdminOrders";
import { AdminPromos } from "./admin/AdminPromos";
import { AdminSettings } from "./admin/AdminSettings";
import { AdminUsers } from "./admin/AdminUsers";
import { AdminVenues } from "./admin/AdminVenues";
import { Blobs } from "./components/Blobs";
import { Splash as SplashScreen } from "./components/Splash";
import { TabBar } from "./components/TabBar";
import { useLiquidSheen } from "./hooks";
import { useNav } from "./nav";
import { useStore } from "./store";
import { Checkout } from "./screens/Checkout";
import { EventScreen } from "./screens/EventScreen";
import { About } from "./screens/About";
import { Home } from "./screens/Home";
import { Locations } from "./screens/Locations";
import { SubscribeGate } from "./screens/SubscribeGate";
import { Profile } from "./screens/Profile";
import { Scan } from "./screens/Scan";
import { TicketScreen } from "./screens/TicketScreen";
import { Tickets } from "./screens/Tickets";
import { tg } from "./tg";

const STATIC_MODE = (import.meta.env.VITE_DATA_MODE as string | undefined) === "static";

export function App() {
  const { tab, stack, push, setTab } = useNav();
  const { loading, error, refresh, t, subscription } = useStore();
  const reduce = useReducedMotion();
  const [bootstrapped, setBootstrapped] = useState(false);
  const [splashElapsed, setSplashElapsed] = useState(false);
  useLiquidSheen();

  // Заставка держится минимум 900 мс, чтобы не мигала на быстрой сети
  useEffect(() => {
    const timer = setTimeout(() => setSplashElapsed(true), 900);
    return () => clearTimeout(timer);
  }, []);

  // Прямые ссылки: ?tab=tickets (полезно для веб-версии и отладки)
  useEffect(() => {
    const requested = new URLSearchParams(window.location.search).get("tab");
    if (requested === "tickets" || requested === "profile" || requested === "home" || requested === "locations") {
      setTab(requested);
      return;
    }
    if (requested === "about") {
      push({ name: "about" });
      return;
    }
    // Быстрый вход в админку по ссылке: ?tab=admin (доступ всё равно проверяет сервер)
    const adminRoutes: Record<
      string,
      | "admin"
      | "adminEvents"
      | "adminOrders"
      | "adminSettings"
      | "adminUsers"
      | "adminPromos"
      | "adminBroadcast"
      | "adminLogs"
      | "adminVenues"
    > = {
      admin: "admin",
      events: "adminEvents",
      orders: "adminOrders",
      settings: "adminSettings",
      users: "adminUsers",
      promos: "adminPromos",
      broadcast: "adminBroadcast",
      logs: "adminLogs",
      venues: "adminVenues",
    };
    if (requested && adminRoutes[requested]) {
      push({ name: adminRoutes[requested] });
    }
  }, [setTab, push]);

  // Глубокая ссылка: t.me/bot/app?startapp=event_12
  useEffect(() => {
    if (bootstrapped) return;
    const startParam = tg?.initDataUnsafe?.start_param ?? new URLSearchParams(window.location.search).get("event");
    const match = startParam?.match(/(?:event_)?(\d+)/);
    if (match) {
      push({ name: "event", id: Number(match[1]) });
      setBootstrapped(true);
    }
  }, [push, bootstrapped]);

  // Заставка размонтируется сразу, без exit-анимации: fixed-оверлей не должен
  // задерживать приложение, если браузер не крутит анимации.
  // Новый экран всегда открывается сверху. Хук стоит выше ранних return.
  const screenKey = stack.length > 0 ? `${stack[stack.length - 1].name}-${stack.length}` : tab;
  useEffect(() => {
    window.scrollTo(0, 0);
  }, [screenKey]);

  if (loading || !splashElapsed) {
    return (
      <>
        <Blobs />
        <SplashScreen />
      </>
    );
  }

  if (error) {
    return (
      <>
        <Blobs />
        <div className="flex h-screen flex-col items-center justify-center gap-3 px-8 text-center">
          <p className="text-[16px] font-semibold">{t("common.error")}</p>
          <p className="text-[13px] text-[color:var(--muted)]">{error}</p>
          <button
            onClick={() => void refresh()}
            className="rounded-pill px-5 py-3 text-[15px] font-semibold text-white"
            style={{ background: "var(--accent)" }}
          >
            {t("common.retry")}
          </button>
          <p className="mt-2 text-[12px] text-[color:var(--muted)]">
            Если открыли не из Telegram, откройте мини-апп кнопкой в боте.
          </p>
        </div>
      </>
    );
  }

  if (subscription?.required && !subscription.all_joined) {
    return (
      <>
        <Blobs />
        <SubscribeGate />
      </>
    );
  }

  const top = stack[stack.length - 1];


  const screen = (() => {
    if (top) {
      switch (top.name) {
        case "event":
          return <EventScreen id={top.id} />;
        case "checkout":
          return <Checkout eventId={top.eventId} items={top.items} />;
        case "ticket":
          return <TicketScreen ticket={top.ticket} />;
        case "scan":
          return <Scan />;
        case "about":
          return <About />;
        case "admin":
          return STATIC_MODE ? <AdminStatic /> : <AdminHome />;
        case "adminEvents":
          return <AdminEvents />;
        case "adminEvent":
          return <AdminEventEdit id={top.id} />;
        case "adminOrders":
          return <AdminOrders />;
        case "adminSettings":
          return <AdminSettings />;
        case "adminUsers":
          return <AdminUsers />;
        case "adminPromos":
          return <AdminPromos />;
        case "adminBroadcast":
          return <AdminBroadcast />;
        case "adminLogs":
          return <AdminLogs />;
        case "adminVenues":
          return <AdminVenues />;
        default:
          return <Home />;
      }
    }
    if (tab === "locations") return <Locations />;
    if (tab === "tickets") return <Tickets />;
    if (tab === "profile") return <Profile />;
    return <Home />;
  })();

  const { dataVersion } = useStore();
  const key = top ? `${top.name}-${"id" in top ? top.id : ""}-${dataVersion}` : `tab-${tab}-${dataVersion}`;

  return (
    <>
      <Blobs />
      <main
        key={key}
        className={`page-enter mx-auto w-full max-w-[560px] md:max-w-[720px] ${reduce ? "reduce-motion" : ""}`}
      >
        {screen}
      </main>
      {/* На вложенных экранах меню скрыто: кнопка покупки занимает низ и ничего не перекрывает */}
      {stack.length === 0 && <TabBar />}
    </>
  );
}
