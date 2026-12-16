import { useCallback, useEffect, useState } from "react";

import { api } from "../api";
import { Button } from "../components/Button";
import { ScreenHeader } from "../components/ScreenHeader";
import { formatDate } from "../hooks";
import { useStore } from "../store";
import { haptic } from "../tg";

const SEGMENTS = ["all", "buyers", "no_tickets"] as const;

export function AdminBroadcast() {
  const { t, lang } = useStore();
  const [text, setText] = useState("");
  const [photo, setPhoto] = useState("");
  const [buttonText, setButtonText] = useState("");
  const [buttonUrl, setButtonUrl] = useState("");
  const [segment, setSegment] = useState<(typeof SEGMENTS)[number]>("all");
  const [busy, setBusy] = useState(false);
  const [queued, setQueued] = useState(false);
  const [history, setHistory] = useState<{ id: number; text: string; status: string; sent: number; failed: number; created_at: string }[]>([]);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const data = await api.broadcastList();
      setHistory(data.items);
    } catch {
      /* история не критична */
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const send = async () => {
    if (!text.trim()) {
      setError(t("common.required"));
      return;
    }
    setBusy(true);
    setError(null);
    try {
      await api.broadcast({
        text: text.trim(),
        photo_url: photo.trim() || null,
        button_text: buttonText.trim() || null,
        button_url: buttonUrl.trim() || null,
        segment,
      });
      setQueued(true);
      setText("");
      haptic.success();
      await load();
      window.setTimeout(() => setQueued(false), 2500);
    } catch (err) {
      haptic.error();
      setError(err instanceof Error ? err.message : t("common.error"));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="relative z-10 px-4 pb-32 pt-2">
      <ScreenHeader title={t("admin.broadcast")} />

      <div className="glass mb-4 space-y-3 p-4">
        <textarea
          value={text}
          onChange={(event) => setText(event.target.value)}
          rows={4}
          placeholder={t("ab.text")}
          className="field resize-none"
        />
        <input value={photo} onChange={(event) => setPhoto(event.target.value)} placeholder={t("ab.photo")} className="field" />
        <div className="grid grid-cols-2 gap-2">
          <input value={buttonText} onChange={(event) => setButtonText(event.target.value)} placeholder={t("ab.buttonText")} className="field" />
          <input value={buttonUrl} onChange={(event) => setButtonUrl(event.target.value)} placeholder={t("ab.buttonUrl")} className="field" />
        </div>
        <div>
          <p className="mb-1 text-[13px] text-[color:var(--muted)]">{t("ab.segment")}</p>
          <div className="flex flex-wrap gap-2">
            {SEGMENTS.map((value) => (
              <button
                key={value}
                onClick={() => setSegment(value)}
                className="chip press"
                style={segment === value ? { background: "var(--accent)", color: "#fff" } : undefined}
              >
                {t(`ab.segment.${value}`)}
              </button>
            ))}
          </div>
        </div>
        {error && <p className="text-[13px] text-red-400">{error}</p>}
        {queued && <p className="text-[13px]" style={{ color: "var(--accent)" }}>{t("ab.queued")}</p>}
      </div>

      <div className="space-y-2">
        {history.map((item) => (
          <div key={item.id} className="glass p-3">
            <p className="line-clamp-2 text-[13px]">{item.text}</p>
            <p className="mt-1 text-[11px] text-[color:var(--muted)]">
              {item.status} · {item.sent} ✓ / {item.failed} ✕ · {formatDate(item.created_at, lang)}
            </p>
          </div>
        ))}
      </div>

      <div className="action-bar fixed inset-x-0 bottom-0 z-40 px-4 pb-[max(14px,env(safe-area-inset-bottom))]">
        <Button full loading={busy} onClick={() => void send()}>
          {t("ab.send")}
        </Button>
      </div>
    </div>
  );
}
