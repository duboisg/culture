import type { EventDetailItem, EventItem, SourceItem } from "./types";

const rawApiUrl = process.env.API_URL ?? "http://localhost:8000";
const apiUrl = rawApiUrl.includes("://")
  ? rawApiUrl
  : process.env.RENDER && !rawApiUrl.includes(".") && !rawApiUrl.includes(":")
    ? `https://${rawApiUrl}.onrender.com`
    : `http://${rawApiUrl}`;

async function apiFetch(path: string) {
  const apiKey = process.env.CULTURE_API_KEY;
  if (!apiKey) throw new Error("CULTURE_API_KEY is not configured");
  return fetch(`${apiUrl}${path}`, {
    headers: { "X-API-Key": apiKey },
    next: { revalidate: 300 },
  });
}

export async function loadCatalog(): Promise<{ events: EventItem[]; sources: SourceItem[] }> {
  try {
    const [eventsResponse, sourcesResponse] = await Promise.all([
      apiFetch("/api/events?days=14"),
      apiFetch("/api/sources"),
    ]);
    if (!eventsResponse.ok || !sourcesResponse.ok) throw new Error("Culture API returned an error");
    return { events: await eventsResponse.json(), sources: await sourcesResponse.json() };
  } catch (error) {
    console.error("Failed to load Culture API", error);
    return { events: [], sources: [] };
  }
}

export async function loadEvent(id: string): Promise<EventDetailItem | null> {
  try {
    const response = await apiFetch(`/api/events/${encodeURIComponent(id)}`);
    if (response.status === 404) return null;
    if (!response.ok) throw new Error("Culture API returned an error");
    return response.json();
  } catch (error) {
    console.error("Failed to load event", error);
    return null;
  }
}
