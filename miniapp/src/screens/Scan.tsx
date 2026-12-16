import { useState } from "react";

import { Button } from "../components/Button";
import { ScreenHeader } from "../components/ScreenHeader";
import { useStore } from "../store";
import { haptic, scanQr, sendData } from "../tg";

/** Сканер билетов: код уходит боту, а бот отвечает в чате (событие, покупатель, остаток мест). */
export function Scan() {
  const { t, me } = useStore();
  const [manual, setManual] = useState("");
  const [note, setNote] = useState<string | null>(null);

  const allowed = Boolean(me?.is_admin || me?.is_scanner);

  const submit = (raw: string, redeem: boolean) => {
    const code = raw.trim();
    if (!code) return;
    haptic.medium();
    const ok = sendData(JSON.stringify({ v: 1, op: "scan", code, in: redeem }));
    setNote(ok ? t("scan.sent") : t("ad.noTelegram"));
  };

  const camera = () => {
    haptic.tap();
    const started = scanQr((text) => submit(text, true));
    if (!started) setNote(t("scan.noQr"));
  };

  if (!allowed) {
    return (
      <div className="relative z-10 px-4 pb-28 pt-2">
        <ScreenHeader title={t("scan.title")} />
        <p className="glass p-4 text-[15px]">{t("ad.noAccess")}</p>
      </div>
    );
  }

  return (
    <div className="relative z-10 px-4 pb-28 pt-2">
      <ScreenHeader title={t("scan.title")} />

      <div className="glass mb-4 p-5 text-center">
        <div className="mx-auto mb-4 flex h-20 w-20 items-center justify-center rounded-3xl" style={{ background: "var(--accent)" }}>
          <svg viewBox="0 0 24 24" className="h-10 w-10" fill="none" stroke="#fff" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
            <path d="M4 8V6a2 2 0 0 1 2-2h2M16 4h2a2 2 0 0 1 2 2v2M20 16v2a2 2 0 0 1-2 2h-2M8 20H6a2 2 0 0 1-2-2v-2" />
            <path d="M7 12h10" />
          </svg>
        </div>
        <p className="mb-4 text-[14px] text-[color:var(--muted)]">{t("scan.hint")}</p>
        <Button full onClick={camera}>
          {t("scan.allow")}
        </Button>
      </div>

      <div className="glass p-4">
        <p className="mb-2 text-[13px] text-[color:var(--muted)]">{t("scan.manual")}</p>
        <input
          value={manual}
          onChange={(event) => setManual(event.target.value)}
          className="field mb-3 w-full"
          placeholder="ABVSFBJW-XXXXXX"
          autoCapitalize="characters"
        />
        <div className="grid grid-cols-2 gap-2">
          <Button variant="glass" onClick={() => submit(manual, false)}>
            {t("scan.peek")}
          </Button>
          <Button onClick={() => submit(manual, true)}>{t("scan.let")}</Button>
        </div>
      </div>

      {note && <p className="mt-4 text-center text-[13px] text-[color:var(--muted)]">{note}</p>}
      <p className="mt-3 px-2 text-center text-[12px] leading-relaxed text-[color:var(--muted)]">{t("scan.where")}</p>
    </div>
  );
}
