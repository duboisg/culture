export type EventItem = {
  id: number;
  title: string;
  description: string | null;
  starts_on: string;
  ends_on: string | null;
  event_url: string;
  venue_name: string | null;
  address: string | null;
  borough: string | null;
  event_type: string | null;
  audience: string | null;
  cost: string | null;
  source_name: string;
  source_slug: string;
  synced_at: string;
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

export type CostItem = {
  month: string;
  monthly_budget_cad: string;
  spent_cad: string;
  budget_used_percent: string;
  successful_runs: number;
  cost_per_successful_run_cad: string;
};
