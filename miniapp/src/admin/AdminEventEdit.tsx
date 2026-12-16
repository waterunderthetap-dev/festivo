import { Reorder } from "framer-motion";
import { useEffect, useRef, useState } from "react";

import { api } from "../api";
import { Button } from "../components/Button";
import { ScreenHeader } from "../components/ScreenHeader";
import { useNav } from "../nav";
import { useStore } from "../store";
import { haptic } from "../tg";
import type { EventItem } from "../types";

interface Props {
  id?: number;
}

interface TypeDraft {
  id?: number;
  title: { uz: string; uz_cyrl: string; ru: string; en: string };
  price: number;
  early_price: number | "";
  early_until: string;
  quantity: number;
  max_per_user: number;
}

const EMPTY_LANG = { uz: "", uz_cyrl: "", ru: "", en: "" };

function toLocalInput(iso: string | null): string {
  if (!iso) return "";
  const date = new Date(iso);
  const pad = (value: number) => String(value).padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

export function AdminEventEdit({ id }: Props) {
  const { t } = useStore();
  const { pop } = useNav();
  const [loading, setLoading] = useState(Boolean(id));
  const [busy, setBusy] = useState(false);
  const [uploadPercent, setUploadPercent] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [title, setTitle] = useState({ ...EMPTY_LANG });
  const [description, setDescription] = useState({ ...EMPTY_LANG });
  const [program, setProgram] = useState({ ...EMPTY_LANG });
  const [startsAt, setStartsAt] = useState("");
  const [venue, setVenue] = useState("");
  const [address, setAddress] = useState("");
  const [category, setCategory] = useState("festival");
  const [status, setStatus] = useState<"draft" | "published" | "hidden">("draft");
  const [cover, setCover] = useState<string | null>(null);
  const [gallery, setGallery] = useState<string[]>([]);
  const [types, setTypes] = useState<TypeDraft[]>([
    { title: { ...EMPTY_LANG }, price: 100000, early_price: "", early_until: "", quantity: 100, max_per_user: 6 },
  ]);

  const coverInput = useRef<HTMLInputElement>(null);
  const galleryInput = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (!id) return;
    api
      .adminEvents()
      .then((data) => {
        const event = data.items.find((item: EventItem) => item.id === id);
        if (!event) return;
        setTitle({ ...EMPTY_LANG, ...(event.title_i18n ?? {}) });
        setDescription({ ...EMPTY_LANG, ...(event.description_i18n ?? {}) });
        setProgram({ ...EMPTY_LANG, ...(event.program_i18n ?? {}) });
        setStartsAt(toLocalInput(event.starts_at));
        setVenue(event.venue_name ?? "");
        setAddress(event.address ?? "");
        setCategory(event.category);
        setStatus(event.status);
        setCover(event.cover_url);
        setGallery(event.gallery ?? []);
        setTypes(
          event.ticket_types.map((type) => ({
            id: type.id,
            title: { ...EMPTY_LANG, ru: type.title },
            price: type.price_regular ?? type.price,
            early_price: type.is_early && type.price !== type.price_regular ? type.price : "",
            early_until: toLocalInput(type.early_until ?? null),
            quantity: type.quantity,
            max_per_user: type.max_per_user,
          })),
        );
      })
      .catch(() => undefined)
      .finally(() => setLoading(false));
  }, [id]);

  const upload = async (file: File, target: "cover" | "gallery") => {
    setBusy(true);
    setUploadPercent(0);
    try {
      const saved = await api.uploadMediaWithProgress(file, setUploadPercent);
      if (target === "cover") setCover(saved.url);
      else setGallery((prev) => [...prev, saved.url]);
      haptic.success();
    } catch (err) {
      setError(err instanceof Error ? err.message : t("common.error"));
    } finally {
      setBusy(false);
      setUploadPercent(null);
    }
  };

  const save = async () => {
    if (!title.ru && !title.uz && !title.en && !title.uz_cyrl) {
      setError(t("common.required"));
      return;
    }
    if (!startsAt) {
      setError(t("common.required"));
      return;
    }
    setBusy(true);
    setError(null);
    const payload = {
      title,
      description,
      program,
      category,
      venue_name: venue || null,
      address: address || null,
      starts_at: new Date(startsAt).toISOString(),
      status,
      cover_url: cover,
      gallery,
      ticket_types: types.map((type, index) => ({
        id: type.id,
        title: type.title,
        price: Number(type.price) || 0,
        early_price: type.early_price === "" ? null : Number(type.early_price),
        early_until: type.early_until ? new Date(type.early_until).toISOString() : null,
        quantity: Number(type.quantity) || 0,
        max_per_user: Number(type.max_per_user) || 6,
        is_active: true,
        sort_order: index,
      })),
    };
    try {
      if (id) await api.updateEvent(id, payload);
      else await api.createEvent(payload);
      haptic.success();
      pop();
    } catch (err) {
      haptic.error();
      setError(err instanceof Error ? err.message : t("common.error"));
    } finally {
      setBusy(false);
    }
  };

  const uploadBar = uploadPercent !== null && (
    <div className="mt-2 h-1.5 w-full overflow-hidden rounded-pill bg-white/10">
      <div className="h-full rounded-pill transition-all" style={{ width: `${uploadPercent}%`, background: "var(--accent)" }} />
    </div>
  );

  return (
    <div className="relative z-10 px-4 pb-32 pt-2">
      <ScreenHeader title={id ? t("common.edit") : t("admin.newEvent")} />

      {loading ? (
        <p className="text-center text-[14px] text-[color:var(--muted)]">{t("common.loading")}</p>
      ) : (
        <div className="space-y-3">
          <div className="glass p-4">
            <p className="mb-2 text-[13px] text-[color:var(--muted)]">{t("ae.name")}</p>
            {(["ru", "uz", "uz_cyrl", "en"] as const).map((code) => (
              <input
                key={code}
                value={title[code]}
                onChange={(event) => setTitle((prev) => ({ ...prev, [code]: event.target.value }))}
                placeholder={code}
                className="field mb-2"
              />
            ))}
          </div>

          <div className="glass p-4">
            <p className="mb-2 text-[13px] text-[color:var(--muted)]">{t("ae.description")}</p>
            <textarea
              value={description.ru}
              onChange={(event) => setDescription((prev) => ({ ...prev, ru: event.target.value }))}
              rows={4}
              className="field resize-none"
            />
            <p className="mb-2 mt-3 text-[13px] text-[color:var(--muted)]">{t("ae.program")}</p>
            <textarea
              value={program.ru}
              onChange={(event) => setProgram((prev) => ({ ...prev, ru: event.target.value }))}
              rows={3}
              className="field resize-none"
            />
          </div>

          <div className="glass space-y-3 p-4">
            <div>
              <p className="mb-1 text-[13px] text-[color:var(--muted)]">{t("ae.date")}</p>
              <input type="datetime-local" value={startsAt} onChange={(event) => setStartsAt(event.target.value)} className="field" />
            </div>
            <div>
              <p className="mb-1 text-[13px] text-[color:var(--muted)]">{t("ae.location")}</p>
              <input value={venue} onChange={(event) => setVenue(event.target.value)} className="field mb-2" placeholder={t("ae.venue")} />
              <input value={address} onChange={(event) => setAddress(event.target.value)} className="field" placeholder={t("ae.address")} />
            </div>
            <div>
              <p className="mb-1 text-[13px] text-[color:var(--muted)]">{t("ae.category")}</p>
              <input value={category} onChange={(event) => setCategory(event.target.value)} className="field" />
            </div>
            <div>
              <p className="mb-1 text-[13px] text-[color:var(--muted)]">{t("ae.status")}</p>
              <div className="flex gap-2">
                {(["draft", "published", "hidden"] as const).map((value) => (
                  <button
                    key={value}
                    onClick={() => setStatus(value)}
                    className="chip press"
                    style={status === value ? { background: "var(--accent)", color: "#fff" } : undefined}
                  >
                    {value}
                  </button>
                ))}
              </div>
            </div>
          </div>

          <div className="glass p-4">
            <p className="mb-2 text-[13px] text-[color:var(--muted)]">{t("ae.cover")}</p>
            <div className="flex items-center gap-3">
              <div className="h-20 w-20 overflow-hidden rounded-2xl bg-black/20">
                {cover && <img src={cover} alt="" className="h-full w-full object-cover" />}
              </div>
              <input
                ref={coverInput}
                type="file"
                accept="image/*,video/*"
                className="hidden"
                onChange={(event) => {
                  const file = event.target.files?.[0];
                  if (file) void upload(file, "cover");
                }}
              />
              <Button variant="glass" loading={busy} onClick={() => coverInput.current?.click()}>
                {t("common.upload")}
              </Button>
            </div>
            {uploadBar}

            <p className="mb-1 mt-4 text-[13px] text-[color:var(--muted)]">
              {t("ae.gallery")} · {t("ae.dragHint")}
            </p>
            <Reorder.Group axis="x" values={gallery} onReorder={setGallery} className="no-scrollbar flex gap-2 overflow-x-auto py-1">
              {gallery.map((src) => (
                <Reorder.Item key={src} value={src} className="relative shrink-0">
                  <img src={src} alt="" className="h-20 w-28 rounded-xl object-cover" />
                  <button
                    onClick={() => setGallery((prev) => prev.filter((item) => item !== src))}
                    className="absolute -right-1 -top-1 flex h-5 w-5 items-center justify-center rounded-full bg-black/70 text-[11px] text-white"
                  >
                    ✕
                  </button>
                </Reorder.Item>
              ))}
            </Reorder.Group>
            <input
              ref={galleryInput}
              type="file"
              accept="image/*"
              className="hidden"
              onChange={(event) => {
                const file = event.target.files?.[0];
                if (file) void upload(file, "gallery");
              }}
            />
            <button onClick={() => galleryInput.current?.click()} className="mt-2 text-[13px]" style={{ color: "var(--accent)" }}>
              + {t("common.add")}
            </button>
          </div>

          <div className="glass p-4">
            <p className="mb-3 text-[13px] text-[color:var(--muted)]">{t("ae.ticketTypes")}</p>
            <div className="space-y-3">
              {types.map((type, index) => (
                <div key={index} className="rounded-2xl border border-white/10 p-3">
                  <input
                    value={type.title.ru}
                    onChange={(event) =>
                      setTypes((prev) =>
                        prev.map((item, i) => (i === index ? { ...item, title: { ...item.title, ru: event.target.value } } : item)),
                      )
                    }
                    placeholder="Standard / VIP"
                    className="field mb-2"
                  />
                  <div className="grid grid-cols-3 gap-2">
                    <input
                      type="number"
                      value={type.price}
                      onChange={(event) =>
                        setTypes((prev) => prev.map((item, i) => (i === index ? { ...item, price: Number(event.target.value) } : item)))
                      }
                      className="field"
                      placeholder={t("ae.price")}
                    />
                    <input
                      type="number"
                      value={type.quantity}
                      onChange={(event) =>
                        setTypes((prev) => prev.map((item, i) => (i === index ? { ...item, quantity: Number(event.target.value) } : item)))
                      }
                      className="field"
                      placeholder={t("ae.qty")}
                    />
                    <input
                      type="number"
                      value={type.max_per_user}
                      onChange={(event) =>
                        setTypes((prev) =>
                          prev.map((item, i) => (i === index ? { ...item, max_per_user: Number(event.target.value) } : item)),
                        )
                      }
                      className="field"
                      placeholder={t("ae.limit")}
                    />
                  </div>
                  <div className="mt-2 grid grid-cols-2 gap-2">
                    <input
                      type="number"
                      value={type.early_price}
                      onChange={(event) =>
                        setTypes((prev) =>
                          prev.map((item, i) =>
                            i === index ? { ...item, early_price: event.target.value === "" ? "" : Number(event.target.value) } : item,
                          ),
                        )
                      }
                      className="field"
                      placeholder={t("ae.earlyPrice")}
                    />
                    <input
                      type="datetime-local"
                      value={type.early_until}
                      onChange={(event) =>
                        setTypes((prev) => prev.map((item, i) => (i === index ? { ...item, early_until: event.target.value } : item)))
                      }
                      className="field"
                    />
                  </div>
                  {types.length > 1 && (
                    <button onClick={() => setTypes((prev) => prev.filter((_, i) => i !== index))} className="mt-2 text-[12px] text-red-400">
                      {t("common.delete")}
                    </button>
                  )}
                </div>
              ))}
            </div>
            <button
              onClick={() =>
                setTypes((prev) => [
                  ...prev,
                  { title: { ...EMPTY_LANG }, price: 0, early_price: "", early_until: "", quantity: 50, max_per_user: 6 },
                ])
              }
              className="mt-3 text-[13px]"
              style={{ color: "var(--accent)" }}
            >
              + {t("ae.addType")}
            </button>
          </div>

          {error && <p className="text-center text-[13px] text-red-400">{error}</p>}
        </div>
      )}

      <div className="action-bar fixed inset-x-0 bottom-0 z-40 px-4 pb-[max(14px,env(safe-area-inset-bottom))]">
        <Button full loading={busy} onClick={() => void save()}>
          {t("common.save")}
        </Button>
      </div>
    </div>
  );
}
