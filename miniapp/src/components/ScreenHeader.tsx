import { motion } from "framer-motion";

import { useNav } from "../nav";

export function ScreenHeader({ title, right }: { title: string; right?: React.ReactNode }) {
  const { pop } = useNav();
  return (
    <div style={{ background: "linear-gradient(to bottom, var(--bg) 70%, transparent)" }} className="safe-top sticky top-0 z-30 -mx-4 mb-2 px-4 pb-2">
      <div className="flex items-center gap-2">
        <motion.button
          whileTap={{ scale: 0.92 }}
          onClick={pop}
          className="glass flex h-10 w-10 items-center justify-center rounded-full"
          aria-label="back"
        >
          <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none">
            <path d="M15 5l-7 7 7 7" stroke="var(--text)" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" />
          </svg>
        </motion.button>
        <h1 className="line-clamp-1 flex-1 text-[17px] font-semibold tracking-tight">{title}</h1>
        {right}
      </div>
    </div>
  );
}
