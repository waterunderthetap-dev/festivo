/** Конфетти без зависимостей: 26 частиц на transform/opacity, живёт 1.6 секунды. */
import { motion } from "framer-motion";
import { useMemo } from "react";

const COLORS = ["#0A84FF", "#FF3B7F", "#FFD60A", "#30D158", "#5E5CE6", "#FF9F0A"];

export function Confetti({ seed = 0 }: { seed?: number }) {
  const pieces = useMemo(
    () =>
      Array.from({ length: 26 }, (_, index) => {
        const angle = (Math.PI * 2 * index) / 26 + seed;
        const distance = 90 + ((index * 37 + seed * 11) % 120);
        return {
          id: index,
          x: Math.cos(angle) * distance,
          y: Math.sin(angle) * distance - 40,
          rotate: ((index * 47) % 360) - 180,
          color: COLORS[index % COLORS.length],
          delay: (index % 6) * 0.02,
          size: 6 + (index % 3) * 3,
        };
      }),
    [seed],
  );

  return (
    <div aria-hidden className="pointer-events-none absolute inset-0 overflow-visible">
      {pieces.map((piece) => (
        <motion.span
          key={piece.id}
          initial={{ opacity: 0, x: 0, y: 0, scale: 0.4 }}
          animate={{ opacity: [0, 1, 1, 0], x: piece.x, y: piece.y, scale: 1, rotate: piece.rotate }}
          transition={{ duration: 1.5, delay: piece.delay, ease: [0.16, 1, 0.3, 1] }}
          className="absolute left-1/2 top-1/2 block rounded-[2px]"
          style={{ width: piece.size, height: piece.size * 1.6, background: piece.color }}
        />
      ))}
    </div>
  );
}
