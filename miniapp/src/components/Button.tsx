import { motion } from "framer-motion";
import type { ReactNode } from "react";

import { haptic } from "../tg";

interface Props {
  children: ReactNode;
  onClick?: () => void;
  variant?: "primary" | "glass" | "ghost" | "danger";
  disabled?: boolean;
  loading?: boolean;
  full?: boolean;
  type?: "button" | "submit";
  className?: string;
}

const SPRING = { type: "spring" as const, stiffness: 300, damping: 30 };

export function Button({
  children,
  onClick,
  variant = "primary",
  disabled,
  loading,
  full,
  type = "button",
  className,
}: Props) {
  const base =
    "relative inline-flex items-center justify-center gap-2 rounded-pill px-5 py-3.5 text-[15px] font-semibold select-none";
  const styles: Record<string, string> = {
    primary: "text-white",
    glass: "glass text-[color:var(--text)]",
    ghost: "text-[color:var(--muted)]",
    danger: "bg-red-500/90 text-white",
  };

  return (
    <motion.button
      type={type}
      whileTap={{ scale: disabled || loading ? 1 : 0.96 }}
      transition={SPRING}
      className={[base, styles[variant], full ? "w-full" : "", disabled || loading ? "opacity-50" : "", className ?? ""]
        .filter(Boolean)
        .join(" ")}
      style={variant === "primary" ? { background: "var(--accent)" } : undefined}
      onClick={() => {
        if (disabled || loading) return;
        haptic.tap();
        onClick?.();
      }}
      disabled={disabled || loading}
    >
      {loading && (
        <span className="h-4 w-4 animate-spin rounded-full border-2 border-white/40 border-t-white" />
      )}
      {children}
    </motion.button>
  );
}
