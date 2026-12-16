import { useEffect, useRef, useState } from "react";

import { Button } from "../components/Button";
import { ScreenHeader } from "../components/ScreenHeader";
import { useStore } from "../store";
import { checkInBot, haptic, scanQr, sendData, startCameraScan } from "../tg";

/** Сканер билетов: нативный QR в Telegram, камера на десктопе, ручной ввод как запасной путь.
 *
 * Код всегда проверяет бот: он один знает, сколько мест осталось. Результат приходит
 * в чат. Если приложение открыто кнопкой меню, sendData недоступен — тогда код уходит
 * боту ссылкой ?start=iКОД, она работает в любом клиенте.
 */
export function Scan() {
  const { t, me, settings } = useStore();
  const [manual, setManual] = useState("");
  const [note, setNote] = useState<string | null>(null);
  const [camera, setCamera] = useState(false);
  const stopCamera = useRef<(() => void) | null>(null);

  const allowed = Boolean(me?.is_admin || me?.is_scanner);
  const bot = settings?.bot_username || "";

  useEffect(() => () => stopCamera.current?.(), []);

  const submit = (raw: string, redeem: boolean) => {
    const code = raw.trim().toUpperCase();
    if (!code) return;
    haptic.medium();
    const sent = sendData(JSON.stringify({ v: 1, op: "scan", code, in: redeem }));
    if (sent) {
      setNote(t("scan.sent"));
      return;
    }
    if (bot) {
      setNote(t("scan.viaBot"));
      checkInBot(bot, code, redeem);
      return;
    }
    setNote(t("ad.noTelegram"));
  };

  const startCamera = async () => {
    haptic.tap();
    const native = scanQr((text) => submit(text, true));
    if (native) return;
    try {
      stopCamera.current = await startCameraScan((text) => {
        setCamera(false);
        submit(text, true);
      });
      setCamera(true);
      setNote(null);
    } catch {
      setNote(t("scan.noQr"));
    }
  };

  const stop = () => {
    stopCamera.current?.();
    stopCamera.current = null;
    setCamera(false);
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
        <Button full onClick={camera ? stop : () => void startCamera()}>
          {camera ? t("scan.stop") : t("scan.allow")}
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
          autoCorrect="off"
          spellCheck={false}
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
