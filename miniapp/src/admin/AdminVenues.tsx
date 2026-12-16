import { useEffect, useRef, useState } from "react";

import { api } from "../api";
import { Button } from "../components/Button";
import { ScreenHeader } from "../components/ScreenHeader";
import { Sheet } from "../components/Sheet";
import { Skeleton } from "../components/Skeleton";
import { useStore } from "../store";
import type { AdminVenue, AdminVenueInput, Lang } from "../types";

const EMPTY: AdminVenueInput = {
  name: "",
  city: "",
  address: "",
  lat: null,
  lng: null,
  cover_url: null,
  description: { uz: "", uz_cyrl: "", ru: "", en: "" },
  is_pinned: false,
  sort_order: 0,
};

const LANGS: Lang[] = ["uz", "uz_cyrl", "ru", "en"];
const LANG_LABEL: Record<Lang, string> = { uz: "UZ", uz_cyrl: "ЎЗ", ru: "RU", en: "EN" };

/** Локации в админке: создать, закрепить, загрузить фото, удалить. */
export function AdminVenues() {
  const { t, me } = useStore();
  const [confirmDel, setConfirmDel] = useState<string | null>(null);
  const [items, setItems] = useState<AdminVenue[]>([]);
  const [loading, setLoading] = useState(true);
  const [editing, setEditing] = useState<AdminVenue | null>(null);
  const [form, setForm] = useState<AdminVenueInput>(EMPTY);
  const [saving, setSaving] = useState(false);
  const [uploading, setUploading] = useState(0);
  const fileRef = useRef<HTMLInputElement>(null);

  const load = async () => {
    setLoading(true);
    try {
      const data = await api.adminVenues();
      setItems(data.items);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const openNew = () => {
    setForm(EMPTY);
    setEditing(null);
    setSaving(false);
    setUploading(0);
  };

  const openEdit = (venue: AdminVenue) => {
    setEditing(venue);
    setForm({
      name: venue.name,
      city: venue.city ?? "",
      address: venue.address ?? "",
      lat: venue.lat,
      lng: venue.lng,
      cover_url: venue.cover_url,
      description: { uz: "", uz_cyrl: "", ru: "", en: "", ...(venue.description || {}) },
      is_pinned: venue.is_pinned,
      sort_order: venue.sort_order,
    });
  };

  const close = () => {
    setEditing(undefined as unknown as AdminVenue | null);
    setEditing(null);
    setForm(EMPTY);
  };

  const pickCover = async (file: File) => {
    setUploading(1);
    try {
      const media = await api.uploadMediaWithProgress(file, (percent) => setUploading(percent));
      setForm((prev) => ({ ...prev, cover_url: media.url }));
    } finally {
      setUploading(0);
    }
  };

  const save = async () => {
    if (!form.name.trim()) return;
    setSaving(true);
    try {
      await api.saveVenue(form, editing?.id);
      await load();
      close();
    } finally {
      setSaving(false);
    }
  };

  const remove = async (venue: AdminVenue) => {
    const key = `venue:${venue.id}`;
    if (confirmDel !== key) {
      setConfirmDel(key);
      return;
    }
    setConfirmDel(null);
    await api.deleteVenue(venue.id);
    await load();
  };

  const isOpen = editing !== null || form.name !== "" || form.cover_url !== null;

  return (
    <div className="pb-32">
      <ScreenHeader title={t("admin.venues")} />
      <div className="px-5">
        <Button className="w-full" onClick={openNew}>
          + {t("admin.newVenue")}
        </Button>
      </div>

      <div className="mt-4 space-y-2 px-5">
        {loading && [0, 1].map((i) => <Skeleton key={i} className="h-16 rounded-2xl" />)}
        {!loading && items.length === 0 && (
          <p className="py-8 text-center text-[14px] text-[var(--muted)]">{t("loc.empty")}</p>
        )}
        {items.map((venue) => (
          <div key={venue.id} className="glass flex items-center gap-3 p-3">
            <div className="h-12 w-12 shrink-0 overflow-hidden rounded-xl bg-[var(--glass-border)]">
              {venue.cover_url ? (
                <img src={venue.cover_url} alt="" className="h-full w-full object-cover" />
              ) : null}
            </div>
            <button onClick={() => openEdit(venue)} className="min-w-0 flex-1 text-left">
              <p className="truncate text-[15px] font-medium">
                {venue.is_pinned ? "★ " : ""}
                {venue.name}
              </p>
              <p className="truncate text-[12px] text-[var(--muted)]">{venue.address || venue.city || ""}</p>
            </button>
            {me?.role === "owner" && (
              <button
                onClick={() => void remove(venue)}
                className={`shrink-0 rounded-full px-2 text-[18px] ${
                  confirmDel === `venue:${venue.id}` ? "bg-red-500/20 px-3 text-[12px] font-semibold text-red-400" : "text-[var(--muted)]"
                }`}
              >
                {confirmDel === `venue:${venue.id}` ? t("admin.confirmDelete") : "×"}
              </button>
            )}
          </div>
        ))}
      </div>

      <Sheet open={isOpen} onClose={close} title={editing ? t("common.edit") : t("admin.newVenue")}>
        <div className="space-y-3 pb-6">
          <input
            className="field"
            placeholder={t("adminEvent.name")}
            value={form.name}
            onChange={(e) => setForm({ ...form, name: e.target.value })}
          />
          <input
            className="field"
            placeholder={t("adminEvent.city")}
            value={form.city ?? ""}
            onChange={(e) => setForm({ ...form, city: e.target.value })}
          />
          <input
            className="field"
            placeholder={t("adminEvent.address")}
            value={form.address ?? ""}
            onChange={(e) => setForm({ ...form, address: e.target.value })}
          />
          <div className="flex gap-2">
            <input
              className="field"
              placeholder="Lat"
              inputMode="decimal"
              value={form.lat ?? ""}
              onChange={(e) => setForm({ ...form, lat: e.target.value ? Number(e.target.value) : null })}
            />
            <input
              className="field"
              placeholder="Lng"
              inputMode="decimal"
              value={form.lng ?? ""}
              onChange={(e) => setForm({ ...form, lng: e.target.value ? Number(e.target.value) : null })}
            />
          </div>

          <div className="flex gap-2 overflow-x-auto">
            {LANGS.map((code) => (
              <input
                key={code}
                className="field min-w-[46%]"
                placeholder={`${LANG_LABEL[code]} — ${t("adminEvent.description")}`}
                value={form.description?.[code] ?? ""}
                onChange={(e) =>
                  setForm({ ...form, description: { ...form.description, [code]: e.target.value } })
                }
              />
            ))}
          </div>

          <input
            ref={fileRef}
            type="file"
            accept="image/*"
            className="hidden"
            onChange={(e) => {
              const file = e.target.files?.[0];
              if (file) void pickCover(file);
            }}
          />
          <Button variant="ghost" className="w-full" onClick={() => fileRef.current?.click()}>
            {uploading > 0 ? `${t("admin.uploading")} ${uploading}%` : `🖼 ${t("adminEvent.cover")}`}
          </Button>
          {form.cover_url && <img src={form.cover_url} alt="" className="h-28 w-full rounded-2xl object-cover" />}

          <label className="flex items-center justify-between rounded-2xl border border-[var(--glass-border)] px-4 py-3">
            <span className="text-[14px]">★ {t("loc.pinned")}</span>
            <input
              type="checkbox"
              checked={form.is_pinned}
              onChange={(e) => setForm({ ...form, is_pinned: e.target.checked })}
              className="h-5 w-5 accent-[color:var(--accent)]"
            />
          </label>

          <Button className="w-full" onClick={save} disabled={saving || !form.name.trim()}>
            {saving ? t("common.loading") : t("common.save")}
          </Button>
        </div>
      </Sheet>
    </div>
  );
}
