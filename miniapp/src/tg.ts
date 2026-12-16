/** Тонкая обёртка над Telegram WebApp SDK: haptics, тема, кнопки, шаринг. */
type TelegramWebApp = {
  initData: string;
  initDataUnsafe: { user?: { id: number; first_name?: string; username?: string; language_code?: string }; start_param?: string };
  colorScheme: "light" | "dark";
  themeParams: Record<string, string>;
  ready: () => void;
  expand: () => void;
  close: () => void;
  isExpanded: boolean;
  viewportStableHeight: number;
  setHeaderColor?: (color: string) => void;
  setBackgroundColor?: (color: string) => void;
  disableVerticalSwipes?: () => void;
  openTelegramLink?: (url: string) => void;
  openLink?: (url: string, options?: { try_instant_view?: boolean }) => void;
  shareToStory?: (mediaUrl: string, params?: Record<string, unknown>) => void;
  HapticFeedback?: {
    impactOccurred: (style: "light" | "medium" | "heavy" | "rigid" | "soft") => void;
    notificationOccurred: (type: "error" | "success" | "warning") => void;
    selectionChanged: () => void;
  };
  BackButton?: { show: () => void; hide: () => void; onClick: (cb: () => void) => void; offClick: (cb: () => void) => void };
  MainButton?: {
    setText: (text: string) => void;
    show: () => void;
    hide: () => void;
    enable: () => void;
    disable: () => void;
    onClick: (cb: () => void) => void;
    offClick: (cb: () => void) => void;
    showProgress: (leaveActive?: boolean) => void;
    hideProgress: () => void;
  };
  showPopup?: (params: Record<string, unknown>, cb?: (id: string) => void) => void;
};

const w = window as unknown as { Telegram?: { WebApp?: TelegramWebApp } };
export const tg = w.Telegram?.WebApp;

/** Внутри Telegram всегда есть подписанный initData. В браузере — нет. */
export const inTelegram = Boolean(tg?.initData);

export function initTelegram(): void {
  if (!tg) return;
  tg.ready();
  tg.expand();
  tg.disableVerticalSwipes?.();
  tg.setHeaderColor?.("#07070b");
  tg.setBackgroundColor?.("#07070b");
}

export const haptic = {
  tap() {
    tg?.HapticFeedback?.impactOccurred("light");
  },
  medium() {
    tg?.HapticFeedback?.impactOccurred("medium");
  },
  success() {
    tg?.HapticFeedback?.notificationOccurred("success");
  },
  error() {
    tg?.HapticFeedback?.notificationOccurred("error");
  },
  select() {
    tg?.HapticFeedback?.selectionChanged();
  },
};

export function openLink(url: string): void {
  if (tg?.openLink) tg.openLink(url);
  else window.open(url, "_blank", "noopener");
}

export function openTelegramLink(url: string): void {
  if (tg?.openTelegramLink) tg.openTelegramLink(url);
  else openLink(url);
}

export function shareUrl(url: string, text: string): void {
  const share = `https://t.me/share/url?url=${encodeURIComponent(url)}&text=${encodeURIComponent(text)}`;
  openTelegramLink(share);
}

/** Открыть чат бота с параметром (оформление заказа, поддержка). */
/** Отправить данные в бота (Telegram закроет приложение и доставит web_app_data). */
export function sendData(payload: string): boolean {
  const app = tg as unknown as { sendData?: (data: string) => void } | undefined;
  if (!app?.sendData) return false;
  try {
    app.sendData(payload);
    return true;
  } catch {
    return false;
  }
}

export function openBot(username: string, payload?: string): void {
  const base = `https://t.me/${username.replace(/^@/, "")}`;
  const url = payload ? `${base}?start=${encodeURIComponent(payload)}` : base;
  if (tg?.openTelegramLink) tg.openTelegramLink(url);
  else window.open(url, "_blank");
}

export function bindBackButton(handler: (() => void) | null): () => void {
  const button = tg?.BackButton;
  if (!button) return () => {};
  if (!handler) {
    button.hide();
    return () => {};
  }
  button.show();
  button.onClick(handler);
  return () => {
    button.offClick(handler);
    button.hide();
  };
}


/** Проверка кода в чате бота без sendData: ссылка вида ?start=iКОД работает всегда. */
export function checkInBot(username: string, code: string, redeem: boolean): void {
  openBot(username, `${redeem ? "i" : "c"}${code.trim().toUpperCase()}`);
}

/** Камера для десктопа: если Telegram не умеет свой сканер, читаем QR через BarcodeDetector. */
type DetectorLike = { detect: (source: HTMLVideoElement) => Promise<Array<{ rawValue?: string }>> };

export async function startCameraScan(onCode: (text: string) => void): Promise<() => void> {
  const Detector = (window as unknown as { BarcodeDetector?: new (options?: { formats?: string[] }) => DetectorLike }).BarcodeDetector;
  if (!Detector || !navigator.mediaDevices?.getUserMedia) throw new Error("camera_unsupported");
  const video = document.createElement("video");
  video.setAttribute("playsinline", "true");
  video.muted = true;
  video.style.cssText = "position:fixed;inset:0;width:100%;height:100%;object-fit:cover;z-index:90;background:#000";
  document.body.appendChild(video);
  const stream = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } });
  video.srcObject = stream;
  await video.play();
  const detector = new Detector({ formats: ["qr_code"] });
  let stopped = false;
  const stop = () => {
    if (stopped) return;
    stopped = true;
    stream.getTracks().forEach((track) => track.stop());
    video.remove();
  };
  const loop = async () => {
    if (stopped) return;
    try {
      const found = await detector.detect(video);
      const value = found.find((item) => item.rawValue)?.rawValue;
      if (value) {
        stop();
        onCode(value);
        return;
      }
    } catch {
      /* кадр не разобрался — пробуем следующий */
    }
    window.setTimeout(loop, 350);
  };
  void loop();
  return stop;
}

/** Нативный сканер QR внутри Telegram. Возвращает false, если версия клиента его не умеет. */
export function scanQr(onCode: (text: string) => void): boolean {
  const app = (window as unknown as { Telegram?: { WebApp?: { showScanQrPopup?: (p: { text?: string }, cb: (text: string) => boolean | void) => void; closeScanQrPopup?: () => void } } }).Telegram?.WebApp;
  if (!app?.showScanQrPopup) return false;
  app.showScanQrPopup({ text: "QR" }, (text: string) => {
    if (!text) return;
    onCode(text);
    app.closeScanQrPopup?.();
    return true;
  });
  return true;
}
