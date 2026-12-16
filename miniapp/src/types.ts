export type Lang = "uz" | "uz_cyrl" | "ru" | "en";

export interface Me {
  id: number;
  username: string | null;
  first_name: string | null;
  last_name: string | null;
  language: Lang;
  role: "owner" | "manager" | "scanner" | "user";
  is_admin: boolean;
  is_scanner?: boolean;
  is_staff: boolean;
  avatar: string | null;
}

export interface BrandSettings {
  brand_name: string;
  brand_name_uz?: string | null;
  accent_color: string;
  logo_url: string | null;
  support_contact: string;
  support_url: string | null;
  payments_note: string;
  card_number: string;
  card_holder: string;
  enabled_providers: string[];
  terms_url: string | null;
  welcome_text: Record<string, string>;
  instagram_url: string | null;
  telegram_group_url: string | null;
  telegram_channel_url: string | null;
  subscription_gate: boolean;
  mode?: "server" | "github" | "bot";
  bot_username?: string | null;
  about_text: Record<string, string>;
  creator: {
    name: string | null;
    role: string | null;
    photo_url: string | null;
    instagram_url: string | null;
    telegram_url: string | null;
    bio: Record<string, string>;
  };
}

export interface Venue {
  id: number;
  name: string;
  city: string | null;
  address: string | null;
  lat: number | null;
  lng: number | null;
  cover_url: string | null;
  description: string;
  is_pinned: boolean;
  events_count: number;
  map_url: string | null;
}

export interface SubscriptionChannel {
  username: string;
  title: string;
  url: string;
  joined: boolean | null;
}

export interface Subscription {
  required: boolean;
  all_joined: boolean;
  unverified: boolean;
  channels: SubscriptionChannel[];
}

export interface TicketType {
  id: number;
  title: string;
  price: number;
  price_regular?: number;
  is_early?: boolean;
  early_until?: string | null;
  currency: string;
  available: number;
  quantity: number;
  max_per_user: number;
  is_active: boolean;
  sale_start: string | null;
  sale_end: string | null;
}

export interface EventItem {
  id: number;
  slug: string;
  title: string;
  description: string;
  program: string;
  tips?: string;
  category: string;
  venue_name: string | null;
  address: string | null;
  lat: number | null;
  lng: number | null;
  starts_at: string;
  ends_at: string | null;
  status: "draft" | "published" | "hidden";
  cover_url: string | null;
  gallery: string[];
  video_url: string | null;
  currency: string;
  is_featured: boolean;
  min_price: number | null;
  server_time?: string;
  available_total: number;
  ticket_types: TicketType[];
  title_i18n?: Record<string, string>;
  description_i18n?: Record<string, string>;
  program_i18n?: Record<string, string>;
}

export interface OrderItem {
  ticket_type_id: number;
  title: string;
  qty: number;
  unit_price: number;
  total: number;
}

export interface Ticket {
  id: number;
  token: string;
  status: "active" | "used" | "refunded";
  event_id: number;
  event_title: string;
  event_starts_at: string | null;
  venue_name: string | null;
  address: string | null;
  cover_url: string | null;
  ticket_type: string;
  qr_url: string;
  used_at: string | null;
}

export interface Order {
  id: number;
  status: "created" | "pending" | "review" | "paid" | "cancelled" | "refunded";
  subtotal: number;
  discount: number;
  total: number;
  currency: string;
  provider: string;
  promo_code: string | null;
  receipt_url: string | null;
  expires_at: string | null;
  created_at: string;
  paid_at: string | null;
  event_id: number;
  items: OrderItem[];
  tickets: Ticket[];
}

export interface AdminUser {
  id: number;
  username: string | null;
  first_name: string | null;
  role: "owner" | "manager" | "scanner" | "user";
  is_blocked: boolean;
  language: string;
  created_at: string;
}

export interface Promo {
  id: number;
  code: string;
  event_id: number | null;
  percent: number;
  amount: number;
  usage_limit: number;
  used: number;
  is_active: boolean;
  valid_until: string | null;
}

export interface ScanResult {
  status: "ok" | "used" | "invalid" | "not_found" | "refunded";
  message: string;
  ticket_id?: number;
  event_id?: number;
  used_at?: string | null;
}

export interface Stats {
  revenue: number;
  revenue_today: number;
  orders: number;
  tickets_sold: number;
  pending_review: number;
  by_day: { date: string; value: number }[];
  top_events: { id: number; title: string; revenue: number }[];
}

export interface AdminVenue {
  id: number;
  name: string;
  city: string | null;
  address: string | null;
  lat: number | null;
  lng: number | null;
  cover_url: string | null;
  description: Record<string, string>;
  is_pinned: boolean;
  sort_order: number;
}

export interface AdminVenueInput {
  name: string;
  city: string | null;
  address: string | null;
  lat: number | null;
  lng: number | null;
  cover_url: string | null;
  description: Record<string, string>;
  is_pinned: boolean;
  sort_order: number;
}
