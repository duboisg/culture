import type { EventDetailItem, EventItem, SourceItem } from "./types";

const rawApiUrl = process.env.API_URL ?? "http://localhost:8000";
const apiUrl = rawApiUrl.includes("://")
  ? rawApiUrl
  : process.env.RENDER
    ? `https://${rawApiUrl}`
    : `http://${rawApiUrl}`;

export const apiHealthUrl = new URL("/health", apiUrl).toString();

function traceApi(event: string, state: Record<string, unknown>, note?: string) {
  console.log(JSON.stringify({
    ts_ms: Date.now(),
    event,
    layer: "service",
    state,
    ...(note ? { note } : {}),
  }));
}

function errorState(error: unknown) {
  return {
    error_name: error instanceof Error ? error.name : "UnknownError",
    error_message: error instanceof Error ? error.message : String(error),
    error_cause: error instanceof Error && error.cause ? String(error.cause) : null,
  };
}

async function apiFetch(path: string) {
  const apiKey = process.env.CULTURE_API_KEY;
  if (!apiKey) {
    traceApi("api.fetch.configuration_error", { path, api_key_configured: false });
    throw new Error("CULTURE_API_KEY is not configured");
  }

  const startedAt = Date.now();
  const url = new URL(path, apiUrl);
  const requestState = {
    path,
    origin: url.origin,
    api_key_configured: true,
  };
  traceApi("api.fetch.started", requestState);

  try {
    const response = await fetch(url, {
      headers: { "X-API-Key": apiKey },
      cache: "no-store",
    });
    traceApi("api.fetch.completed", {
      ...requestState,
      elapsed_ms: Date.now() - startedAt,
      status: response.status,
      ok: response.ok,
      redirected: response.redirected,
      response_url: response.url,
      content_type: response.headers.get("content-type"),
    });
    return response;
  } catch (error) {
    traceApi("api.fetch.failed", {
      ...requestState,
      elapsed_ms: Date.now() - startedAt,
      ...errorState(error),
    });
    throw error;
  }
}

export async function loadCatalog(): Promise<{
  events: EventItem[];
  sources: SourceItem[];
  available: boolean;
}> {
  try {
    const [eventsResponse, sourcesResponse] = await Promise.all([
      apiFetch("/api/events?days=14"),
      apiFetch("/api/sources"),
    ]);
    if (!eventsResponse.ok || !sourcesResponse.ok) throw new Error("Culture API returned an error");
    return {
      events: await eventsResponse.json(),
      sources: await sourcesResponse.json(),
      available: true,
    };
  } catch (error) {
    traceApi("api.catalog.failed", errorState(error));
    console.error("Failed to load Culture API", error);
    return { events: [], sources: [], available: false };
  }
}

export async function loadEvent(id: string): Promise<EventDetailItem | null> {
  try {
    const response = await apiFetch(`/api/events/${encodeURIComponent(id)}`);
    if (response.status === 404) return null;
    if (!response.ok) throw new Error("Culture API returned an error");
    return response.json();
  } catch (error) {
    traceApi("api.event.failed", { id, ...errorState(error) });
    console.error("Failed to load event", error);
    return null;
  }
}
