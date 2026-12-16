/** Логотипы соцсетей: инлайн SVG, без внешних картинок и шрифтов. */
type IconProps = { size?: number; className?: string };

export function InstagramIcon({ size = 20, className }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" className={className} aria-hidden="true">
      <defs>
        <radialGradient id="ig-grad" cx="30%" cy="107%" r="150%">
          <stop offset="0%" stopColor="#fdf497" />
          <stop offset="5%" stopColor="#fdf497" />
          <stop offset="45%" stopColor="#fd5949" />
          <stop offset="60%" stopColor="#d6249f" />
          <stop offset="90%" stopColor="#285AEB" />
        </radialGradient>
      </defs>
      <rect x="2" y="2" width="20" height="20" rx="6" fill="url(#ig-grad)" />
      <rect x="6.2" y="6.2" width="11.6" height="11.6" rx="3.6" stroke="#fff" strokeWidth="1.7" />
      <circle cx="12" cy="12" r="3.1" stroke="#fff" strokeWidth="1.7" />
      <circle cx="16.4" cy="7.6" r="1.15" fill="#fff" />
    </svg>
  );
}

export function TelegramIcon({ size = 20, className }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" className={className} aria-hidden="true">
      <circle cx="12" cy="12" r="10" fill="#29A9EB" />
      <path
        d="M6.5 11.9l9.6-3.7c.5-.2 1 .1.9.7l-1.6 7.6c-.1.5-.5.6-.9.4l-2.5-1.8-1.3 1.2c-.2.2-.4.2-.5-.1l-.4-2.2-2.9-1.1c-.6-.2-.6-.8-.4-1z"
        fill="#fff"
      />
    </svg>
  );
}

export function SparkIcon({ size = 20, className }: IconProps) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" className={className} aria-hidden="true">
      <path
        d="M12 2.5l1.9 5.2 5.2 1.9-5.2 1.9L12 16.7l-1.9-5.2L4.9 9.6l5.2-1.9L12 2.5z"
        fill="currentColor"
      />
      <path d="M18.6 15.2l.9 2.4 2.4.9-2.4.9-.9 2.4-.9-2.4-2.4-.9 2.4-.9.9-2.4z" fill="currentColor" opacity=".6" />
    </svg>
  );
}
