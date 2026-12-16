import { useCallback, useEffect, useState } from "react";

import { api } from "../api";
import { Button } from "../components/Button";
import { ScreenHeader } from "../components/ScreenHeader";
import { useStore } from "../store";
import { haptic } from "../tg";
import type { AdminUser } from "../types";

const ROLES = ["owner", "manager", "scanner", "user"] as const;

export function AdminUsers() {
  const { t, me } = useStore();
  const [users, setUsers] = useState<AdminUser[]>([]);
  const [query, setQuery] = useState("");
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const data = await api.adminUsers(query);
      setUsers(data.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : t("common.error"));
    }
  }, [query, t]);

  useEffect(() => {
    void load();
  }, [load]);

  const setRole = async (user: AdminUser, role: string) => {
    haptic.tap();
    try {
      await api.setUserRole(user.id, role);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : t("common.error"));
    }
  };

  const toggleBlock = async (user: AdminUser) => {
    haptic.medium();
    try {
      await api.blockUser(user.id, !user.is_blocked);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : t("common.error"));
    }
  };

  const isOwner = me?.role === "owner";

  return (
    <div className="relative z-10 px-4 pb-28 pt-2">
      <ScreenHeader title={t("admin.users")} />
      <input value={query} onChange={(event) => setQuery(event.target.value)} placeholder={t("common.search")} className="field mb-3" />
      {error && <p className="mb-3 text-[13px] text-red-400">{error}</p>}

      <div className="space-y-3">
        {users.map((user) => (
          <div key={user.id} className="glass p-4">
            <div className="flex items-start justify-between">
              <div className="min-w-0">
                <p className="line-clamp-1 text-[15px] font-semibold">
                  {user.first_name ?? "—"} {user.username ? `@${user.username}` : ""}
                </p>
                <p className="text-[12px] text-[color:var(--muted)]">{user.id}</p>
                {user.is_blocked && <p className="text-[12px] text-red-400">{t("au.blocked")}</p>}
              </div>
              <span className="rounded-pill px-2.5 py-1 text-[11px] font-semibold" style={{ background: "var(--accent-soft)", color: "var(--accent)" }}>
                {t(`au.${user.role}`)}
              </span>
            </div>

            {isOwner && (
              <div className="mt-3 flex flex-wrap gap-1.5">
                {ROLES.map((role) => (
                  <button
                    key={role}
                    onClick={() => void setRole(user, role)}
                    className="chip press text-[12px]"
                    style={user.role === role ? { background: "var(--accent)", color: "#fff" } : undefined}
                  >
                    {t(`au.${role}`)}
                  </button>
                ))}
              </div>
            )}

            <div className="mt-3">
              <Button variant={user.is_blocked ? "glass" : "danger"} onClick={() => void toggleBlock(user)}>
                {user.is_blocked ? t("au.unblock") : t("au.block")}
              </Button>
            </div>
          </div>
        ))}
        {users.length === 0 && <p className="text-center text-[14px] text-[color:var(--muted)]">{t("common.empty")}</p>}
      </div>
    </div>
  );
}
