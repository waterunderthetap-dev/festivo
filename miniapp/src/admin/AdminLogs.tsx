import { useEffect, useState } from "react";

import { api } from "../api";
import { ScreenHeader } from "../components/ScreenHeader";
import { formatDate } from "../hooks";
import { useStore } from "../store";

interface LogRow {
  id: number;
  user_id: number;
  action: string;
  payload: Record<string, unknown>;
  created_at: string;
}

export function AdminLogs() {
  const { t, lang } = useStore();
  const [rows, setRows] = useState<LogRow[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .logs()
      .then((data) => setRows(data.items))
      .catch((err: Error) => setError(err.message));
  }, []);

  return (
    <div className="relative z-10 px-4 pb-28 pt-2">
      <ScreenHeader title={t("admin.logs")} />
      {error && <p className="mb-3 text-[13px] text-red-400">{error}</p>}
      <div className="space-y-2">
        {rows.map((row) => (
          <div key={row.id} className="glass p-3">
            <div className="flex items-center justify-between">
              <p className="text-[14px] font-medium">{row.action}</p>
              <p className="text-[11px] text-[color:var(--muted)]">{formatDate(row.created_at, lang)}</p>
            </div>
            <p className="mt-1 text-[12px] text-[color:var(--muted)]">
              {row.user_id} · {JSON.stringify(row.payload)}
            </p>
          </div>
        ))}
        {rows.length === 0 && !error && <p className="text-center text-[14px] text-[color:var(--muted)]">{t("common.empty")}</p>}
      </div>
    </div>
  );
}
