export type EventItem = {
  id: number;
  title: string;
  description: string | null;
  starts_on: string;
  ends_on: string | null;
  starts_at: string | null;
  ends_at: string | null;
  event_url: string;
  venue_name: string | null;
  address: string | null;
  borough: string | null;
  event_type: string | null;
  audience: string | null;
  cost: string | null;
  status: "scheduled" | "cancelled" | "postponed" | "unavailable";
  pricing_type: "free" | "paid" | "donation" | "unknown";
  price_min: string | null;
  price_max: string | null;
  price_currency: string | null;
  ticket_url: string | null;
  image_url: string | null;
  translations: Record<string, {
    title: string;
    description: string | null;
    event_url: string;
    event_type: string | null;
    audience: string | null;
  }>;
  source_name: string;
  source_slug: string;
  synced_at: string;
};

export type EventDetailItem = EventItem & {
  occurrences: Array<{
    starts_on: string;
    ends_on: string | null;
    starts_at: string | null;
    ends_at: string | null;
  }>;
};

export type SourceItem = {
  slug: string;
  name: string;
  homepage_url: string;
  connector_type: string;
  last_synced_at: string | null;
  last_status: string;
  last_error: string | null;
};
