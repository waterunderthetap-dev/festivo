/** Навигация: таб + стек экранов поверх таба (как в нативных приложениях). */
import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import type { ReactNode } from "react";

import { bindBackButton, haptic } from "./tg";
import type { Ticket } from "./types";

export type Tab = "home" | "locations" | "tickets" | "profile";

export type Route =
  | { name: "event"; id: number }
  | { name: "checkout"; eventId: number; items: { ticket_type_id: number; qty: number }[] }
  | { name: "ticket"; ticket: Ticket }
  | { name: "scan" }
  | { name: "about" }
  | { name: "admin" }
  | { name: "adminEvents" }
  | { name: "adminEvent"; id?: number }
  | { name: "adminOrders" }
  | { name: "adminSettings" }
  | { name: "adminUsers" }
  | { name: "adminPromos" }
  | { name: "adminBroadcast" }
  | { name: "adminLogs" }
  | { name: "adminVenues" };

interface Nav {
  tab: Tab;
  stack: Route[];
  setTab: (tab: Tab) => void;
  push: (route: Route) => void;
  pop: () => void;
  reset: () => void;
}

const NavContext = createContext<Nav | null>(null);

export function NavProvider({ children }: { children: ReactNode }) {
  const [tab, setTabState] = useState<Tab>("home");
  const [stack, setStack] = useState<Route[]>([]);

  const push = useCallback((route: Route) => {
    haptic.tap();
    setStack((prev) => [...prev, route]);
  }, []);

  const pop = useCallback(() => {
    haptic.tap();
    setStack((prev) => prev.slice(0, -1));
  }, []);

  const reset = useCallback(() => setStack([]), []);

  const setTab = useCallback((next: Tab) => {
    haptic.select();
    setStack([]);
    setTabState(next);
  }, []);

  // Аппаратная кнопка «назад» в Telegram
  useEffect(() => {
    return bindBackButton(stack.length > 0 ? pop : null);
  }, [stack.length, pop]);

  const value = useMemo<Nav>(
    () => ({ tab, stack, setTab, push, pop, reset }),
    [tab, stack, setTab, push, pop, reset],
  );

  return <NavContext.Provider value={value}>{children}</NavContext.Provider>;
}

export function useNav(): Nav {
  const ctx = useContext(NavContext);
  if (!ctx) throw new Error("useNav must be used inside NavProvider");
  return ctx;
}
