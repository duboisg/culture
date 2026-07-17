import { EventExplorer } from "./event-explorer";
import type { CostItem, EventItem, SourceItem } from "./types";

export const dynamic = "force-dynamic";

const rawApiUrl = process.env.API_URL ?? "http://localhost:8000";
const apiUrl = rawApiUrl.includes("://")
  ? rawApiUrl
  : process.env.RENDER && !rawApiUrl.includes(".") && !rawApiUrl.includes(":")
    ? `https://${rawApiUrl}.onrender.com`
    : `http://${rawApiUrl}`;

async function loadData(): Promise<{
  events: EventItem[];
  sources: SourceItem[];
  costs: CostItem | null;
}> {
  try {
    const [eventsResponse, sourcesResponse, costsResponse] = await Promise.all([
      fetch(`${apiUrl}/api/events?days=14`, { cache: "no-store" }),
      fetch(`${apiUrl}/api/sources`, { cache: "no-store" }),
      fetch(`${apiUrl}/api/costs`, { cache: "no-store" }),
    ]);
    if (!eventsResponse.ok || !sourcesResponse.ok || !costsResponse.ok) {
      throw new Error("Culture API returned an error");
    }
    return {
      events: await eventsResponse.json(),
      sources: await sourcesResponse.json(),
      costs: await costsResponse.json(),
    };
  } catch (error) {
    console.error("Failed to load Culture API", error);
    return { events: [], sources: [], costs: null };
  }
}

function formatSyncDate(value: string | null) {
  if (!value) return "Jamais synchronisee";
  return new Intl.DateTimeFormat("fr-CA", {
    dateStyle: "medium",
    timeStyle: "short",
    timeZone: "America/Toronto",
  }).format(new Date(value));
}

export default async function Home() {
  const { events, sources, costs } = await loadData();
  const healthySources = sources.filter((source) => source.last_status === "success").length;

  return (
    <main>
      <header className="hero">
        <nav>
          <a className="wordmark" href="#top">Culture<span>.</span></a>
          <a href="#sources">Sources</a>
        </nav>
        <div className="hero-copy" id="top">
          <p className="eyebrow">Montreal, directement a la source</p>
          <h1>La ville bouge.<br />Regardons au bon endroit.</h1>
          <p className="lede">
            Une vue simple des evenements publics a venir, avec leur provenance et la fraicheur
            des donnees visibles. Aucun classement opaque.
          </p>
        </div>
        <div className="hero-stat" aria-label="Etat du catalogue">
          <strong>{events.length}</strong>
          <span>evenements a venir</span>
        </div>
      </header>

      <EventExplorer events={events} />

      <section className="sources" id="sources">
        <div>
          <p className="eyebrow">Registre transparent</p>
          <h2>D'ou viennent les evenements?</h2>
          <p>
            Chaque fiche renvoie vers sa publication officielle. La sante du catalogue est
            publique : {healthySources} source{healthySources === 1 ? "" : "s"} a jour sur {sources.length}.
          </p>
          {costs && (
            <p className="cost-line">
              <strong>{Number(costs.spent_cad).toFixed(4)} $ CA</strong> consommes ce mois-ci
              sur un budget experimental de {Number(costs.monthly_budget_cad).toFixed(0)} $.
            </p>
          )}
        </div>
        <div className="source-list">
          {sources.length === 0 ? (
            <p className="source-row">L'API n'est pas encore joignable.</p>
          ) : sources.map((source) => (
            <a className="source-row" href={source.homepage_url} key={source.slug} target="_blank" rel="noreferrer">
              <span className={`status status-${source.last_status}`} aria-hidden="true" />
              <span>
                <strong>{source.name}</strong>
                <small>{source.connector_type.toUpperCase()} / {formatSyncDate(source.last_synced_at)}</small>
              </span>
              <span aria-hidden="true">&#8599;</span>
            </a>
          ))}
        </div>
      </section>

      <footer>
        <p>Un prototype ouvert sur sa provenance, ses limites et sa fraicheur.</p>
        <span>Montreal / 2026</span>
      </footer>
    </main>
  );
}
