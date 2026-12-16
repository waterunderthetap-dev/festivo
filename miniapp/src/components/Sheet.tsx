/** Нижняя шторка: содержимое прокручивается до конца, закрывается свайпом за ручку. */
import { AnimatePresence, motion, useDragControls } from "framer-motion";
import type { ReactNode } from "react";
import { createPortal } from "react-dom";

interface Props {
  open: boolean;
  onClose: () => void;
  children: ReactNode;
  title?: string;
}

export function Sheet({ open, onClose, children, title }: Props) {
  const dragControls = useDragControls();

  // Портал в body: шторка всегда считается от экрана, а не от анимированного контейнера
  return createPortal(
    <AnimatePresence>
      {open && (
        <>
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={onClose}
            className="fixed inset-0 z-50 bg-black/60"
          />
          <motion.div
            initial={{ y: "100%" }}
            animate={{ y: 0 }}
            exit={{ y: "100%" }}
            transition={{ type: "spring", stiffness: 320, damping: 34 }}
            drag="y"
            dragListener={false}
            dragControls={dragControls}
            dragConstraints={{ top: 0, bottom: 0 }}
            dragElastic={{ top: 0, bottom: 0.5 }}
            onDragEnd={(_, info) => {
              if (info.offset.y > 120 || info.velocity.y > 700) onClose();
            }}
            className="glass glass-strong fixed inset-x-0 bottom-0 z-50 flex max-h-[90dvh] flex-col rounded-t-[36px]"
          >
            {/* Тянется только ручка: содержимое ниже прокручивается пальцем */}
            <div
              className="shrink-0 touch-none px-5 pt-3"
              onPointerDown={(event) => dragControls.start(event)}
            >
              <div className="mx-auto h-1.5 w-10 rounded-pill bg-[color:var(--muted)]/40" />
              {title && <h2 className="mb-3 mt-3 text-[22px] font-semibold tracking-tight">{title}</h2>}
            </div>

            <div
              className="min-h-0 flex-1 overflow-y-auto overscroll-contain px-5 pb-[max(28px,env(safe-area-inset-bottom))]"
              style={{ WebkitOverflowScrolling: "touch" }}
            >
              {children}
            </div>
          </motion.div>
        </>
      )}
    </AnimatePresence>,
    document.body,
  );
}
