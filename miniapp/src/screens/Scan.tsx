import { motion } from "framer-motion";
import { useEffect, useRef, useState } from "react";

import { api } from "../api";
import { Button } from "../components/Button";
import { ScreenHeader } from "../components/ScreenHeader";
import { useStore } from "../store";
import { haptic } from "../tg";
import type { ScanResult } from "../types";

type Detector = { detect: (source: HTMLVideoElement) => Promise<{ rawValue: string }[]> };

const COLORS: Record<string, string> = {
  ok: "#30d158",
  used: "#ff9f0a",
  invalid: "#ff453a",
  not_found: "#ff453a",
  refunded: "#ff453a",
};

export function Scan() {
  const { t } = useStore();
  const videoRef = useRef<HTMLVideoElement>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const [active, setActive] = useState(false);
  const [result, setResult] = useState<ScanResult | null>(null);
  const [manual, setManual] = useState("");
  const [error, setError] = useState<string | null>(null);
  const lastToken = useRef<string>("");

  const beep = (ok: boolean) => {
    try {
      const ctx = new AudioContext();
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.frequency.value = ok ? 880 : 220;
      osc.connect(gain);
      gain.connect(ctx.destination);
      gain.gain.setValueAtTime(0.08, ctx.currentTime);
      osc.start();
      osc.stop(ctx.currentTime + (ok ? 0.12 : 0.4));
    } catch {
      /* звук не критичен */
    }
  };

  const check = async (token: string) => {
    if (!token || token === lastToken.current) return;
    lastToken.current = token;
    try {
      const data = await api.scan(token);
      setResult(data);
      const ok = data.status === "ok";
      if (ok) {
        haptic.success();
      } else {
        haptic.error();
      }
      beep(ok);
      if (navigator.vibrate) navigator.vibrate(ok ? 60 : [80, 60, 80]);
    } catch (err) {
      setError(err instanceof Error ? err.message : t("common.error"));
    } finally {
      window.setTimeout(() => {
        lastToken.current = "";
      }, 2500);
    }
  };

  const start = async () => {
    setError(null);
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } });
      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        await videoRef.current.play();
      }
      setActive(true);

      const detectorFactory = (window as unknown as { BarcodeDetector?: new (options: { formats: string[] }) => Detector })
        .BarcodeDetector;
      if (!detectorFactory) {
        setError(t("scan.noQr"));
        return;
      }
      const detector = new detectorFactory({ formats: ["qr_code"] });
      const loop = async () => {
        if (!streamRef.current || !videoRef.current) return;
        try {
          const codes = await detector.detect(videoRef.current);
          if (codes.length > 0) await check(codes[0].rawValue);
        } catch {
          /* пропускаем кадр */
        }
        window.setTimeout(() => void loop(), 350);
      };
      void loop();
    } catch {
      setError(t("scan.noCamera"));
    }
  };

  useEffect(() => {
    return () => {
      streamRef.current?.getTracks().forEach((track) => track.stop());
    };
  }, []);

  return (
    <div className="relative z-10 px-4 pb-28 pt-2">
      <ScreenHeader title={t("scan.title")} />

      <div className="glass relative mb-4 overflow-hidden p-0">
        <video ref={videoRef} playsInline muted className="h-64 w-full bg-black object-cover" />
        <div className="pointer-events-none absolute inset-6 rounded-3xl border-2 border-white/40" />
        {!active && (
          <div className="absolute inset-0 flex flex-col items-center justify-center gap-3 bg-black/50 p-4 text-center text-white">
            <p className="text-[14px]">{t("scan.hint")}</p>
            <Button onClick={() => void start()}>{t("scan.allow")}</Button>
          </div>
        )}
      </div>

      {result && (
        <motion.div
          key={result.message + String(result.ticket_id)}
          initial={{ opacity: 0, scale: 0.94 }}
          animate={{ opacity: 1, scale: 1 }}
          className="mb-4 rounded-[28px] p-5 text-center text-white"
          style={{ background: COLORS[result.status] ?? "var(--accent)" }}
        >
          <p className="text-[19px] font-semibold">{result.message}</p>
          {result.ticket_id && (
            <p className="mt-1 text-[13px] opacity-90">
              {t("tickets.number")} #{result.ticket_id}
            </p>
          )}
        </motion.div>
      )}

      {error && <p className="mb-3 text-center text-[13px] text-red-400">{error}</p>}

      <div className="glass p-4">
        <p className="mb-2 text-[13px] text-[color:var(--muted)]">{t("scan.manual")}</p>
        <div className="flex gap-2">
          <input value={manual} onChange={(e) => setManual(e.target.value)} className="field flex-1" placeholder="token" />
          <Button onClick={() => void check(manual.trim())}>{t("common.confirm")}</Button>
        </div>
      </div>
    </div>
  );
}
