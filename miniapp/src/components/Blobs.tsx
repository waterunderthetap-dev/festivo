/** Медленно плавающие цветные пятна за стеклом. Цвет берётся из акцента. */
export function Blobs() {
  return (
    <div aria-hidden className="pointer-events-none fixed inset-0 overflow-hidden">
      <div
        className="blob blob-a"
        style={{
          width: 320,
          height: 320,
          top: -90,
          left: -70,
          background: "radial-gradient(circle at 30% 30%, var(--accent), transparent 70%)",
        }}
      />
      <div
        className="blob blob-b"
        style={{
          width: 380,
          height: 380,
          top: 180,
          right: -140,
          background: "radial-gradient(circle at 60% 40%, #ff3b7f, transparent 70%)",
          opacity: 0.4,
        }}
      />
      <div
        className="blob blob-a"
        style={{
          width: 300,
          height: 300,
          bottom: -120,
          left: 20,
          background: "radial-gradient(circle at 50% 50%, #5e5ce6, transparent 70%)",
          opacity: 0.35,
        }}
      />
    </div>
  );
}
