import { motion } from "framer-motion";

import { useNav } from "../nav";
import type { Tab } from "../nav";
import { useStore } from "../store";

const ICONS: Record<Tab, string> = {
  home: "M3 10.5 12 3l9 7.5V21a1 1 0 0 1-1 1h-5v-7H9v7H4a1 1 0 0 1-1-1z",
  locations: "M12 21s7-5.2 7-11a7 7 0 1 0-14 0c0 5.8 7 11 7 11z M12 12.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5z",
  tickets: "M3 8a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2v2a2 2 0 0 0 0 4v2a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-2a2 2 0 0 0 0-4z",
  profile: "M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8m0 2c-4 0-7 2-7 4.5V21h14v-2.5C19 16 16 14 12 14",
};

export function TabBar() {
  const { tab, setTab, stack } = useNav();
  const { t } = useStore();
  if (stack.length > 0) return null;

  const items: { key: Tab; label: string }[] = [
    { key: "home", label: t("tabs.home") },
    { key: "locations", label: t("tabs.locations") },
    { key: "tickets", label: t("tabs.tickets") },
    { key: "profile", label: t("tabs.profile") },
  ];

  return (
    <div className="fixed inset-x-0 bottom-0 z-40 flex justify-center px-4 pb-[max(14px,env(safe-area-inset-bottom))]">
      <div className="glass glass-strong flex w-full max-w-md items-center gap-1 rounded-pill p-1.5">
        {items.map((item) => {
          const active = tab === item.key;
          return (
            <button
              key={item.key}
              onClick={() => setTab(item.key)}
              className="relative flex flex-1 flex-col items-center gap-1 rounded-pill px-2 py-2"
              aria-current={active}
            >
              {active && (
                <motion.span
                  layoutId="tab-pill"
                  transition={{ type: "spring", stiffness: 380, damping: 32 }}
                  className="absolute inset-0 rounded-pill"
                  style={{ background: "var(--accent-soft)" }}
                />
              )}
              <svg viewBox="0 0 24 24" className="relative h-5 w-5" fill="none">
                <path
                  d={ICONS[item.key]}
                  stroke={active ? "var(--accent)" : "var(--muted)"}
                  strokeWidth="1.7"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
              </svg>
              <span
                className="relative text-[11px] font-medium"
                style={{ color: active ? "var(--accent)" : "var(--muted)" }}
              >
                {item.label}
              </span>
            </button>
          );
        })}
      </div>
    </div>
  );
}
