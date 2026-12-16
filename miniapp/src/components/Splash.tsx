import { motion, useReducedMotion } from "framer-motion";

import { brandName } from "../i18n";
import { useStore } from "../store";

/** Заставка: логотип собирается из двух половин и расходится блик. */
export function Splash() {
  const { settings, lang } = useStore();
  const reduce = useReducedMotion();
  const accent = settings?.accent_color || "#0A84FF";
  const brand = brandName(settings, lang);
  const logo = settings?.logo_url ?? null;

  return (
    <motion.div
      className="fixed inset-0 z-[100] flex flex-col items-center justify-center"
      style={{ background: "var(--bg)" }}
      initial={{ opacity: 1 }}
      exit={{ opacity: 0, scale: 1.02 }}
      transition={{ duration: 0.45, ease: [0.32, 0.72, 0, 1] }}
    >
      <div className="pointer-events-none absolute inset-0 overflow-hidden">
        <div
          className="absolute left-1/2 top-1/2 h-[420px] w-[420px] -translate-x-1/2 -translate-y-1/2 rounded-full"
          style={{ background: `radial-gradient(circle, ${accent}66 0%, transparent 70%)` }}
        />
      </div>

      <div
        className="pop-enter relative grid h-[92px] w-[92px] place-items-center overflow-hidden rounded-[30px] text-white"
        style={{ background: `linear-gradient(145deg, ${accent}, ${accent}aa)`, boxShadow: `0 24px 60px -18px ${accent}99` }}
      >
        {logo ? (
          <img src={logo} alt="" className="h-full w-full object-cover" />
        ) : (
          <span className="text-[38px] font-semibold tracking-tight">{brand.slice(0, 1)}</span>
        )}
        {!reduce && (
          <motion.span
            className="absolute inset-y-0 w-1/2 bg-white/20"
            initial={{ x: "-140%" }}
            animate={{ x: "240%" }}
            transition={{ duration: 1.4, ease: "easeInOut", repeat: Infinity, repeatDelay: 0.6 }}
          />
        )}
      </div>

      <p className="enter mt-6 text-[22px] font-semibold tracking-tight" style={{ animationDelay: "120ms" }}>
        {brand}
      </p>

      <div className="mt-5 h-[3px] w-24 overflow-hidden rounded-full bg-[var(--glass-border)]">
        <motion.div
          className="h-full w-1/3 rounded-full"
          style={{ background: accent }}
          animate={reduce ? {} : { x: ["-110%", "330%"] }}
          transition={{ duration: 1.1, repeat: Infinity, ease: "easeInOut" }}
        />
      </div>
    </motion.div>
  );
}
