import { apiHealthUrl, loadCatalog } from "./api";
import { ApiWakeStat } from "./api-wake-stat";
import { EventExplorer } from "./event-explorer";
import { getLocale, languageHref } from "./localization";

export const dynamic = "force-dynamic";

const copy = {
  fr: {
    sources: "Sources",
    eyebrow: "Montreal, directement a la source",
    title: <>La ville bouge.<br />Regardons au bon endroit.</>,
    lede: "Une vue simple des evenements publics a venir, avec leur provenance et la fraicheur des donnees visibles. Aucun classement opaque.",
    count: "evenements a venir",
    registry: "Registre transparent",
    sourceTitle: "D'ou viennent les evenements?",
    sourceText: "Chaque fiche renvoie vers sa publication officielle. La sante du catalogue est publique",
    current: "a jour sur",
    unavailable: "L'API n'est pas encore joignable.",
    never: "Jamais synchronisee",
    footer: "Un prototype ouvert sur sa provenance, ses limites et sa fraicheur.",
  },
  en: {
    sources: "Sources",
    eyebrow: "Montreal, straight from the source",
    title: <>The city is moving.<br />Let us look in the right place.</>,
    lede: "A simple view of upcoming public events, with visible provenance and data freshness. No opaque ranking.",
    count: "upcoming events",
    registry: "Transparent registry",
    sourceTitle: "Where do the events come from?",
    sourceText: "Every event links to its official publication. The health of the catalog is public",
    current: "current out of",
    unavailable: "The API is not reachable yet.",
    never: "Never synchronized",
    footer: "A prototype transparent about its sources, limits and freshness.",
  },
};

export default async function Home({ searchParams }: { searchParams: Promise<{ lang?: string }> }) {
  const locale = getLocale((await searchParams).lang);
  const text = copy[locale];
  const { events, sources, available } = await loadCatalog();
  const healthySources = sources.filter((source) => source.last_status === "success").length;
  const formatSyncDate = (value: string | null) => value
    ? new Intl.DateTimeFormat(`${locale}-CA`, {
        dateStyle: "medium", timeStyle: "short", timeZone: "America/Toronto",
      }).format(new Date(value))
    : text.never;

  return (
    <main>
      <header className="hero">
        <nav>
          <a className="wordmark" href="#top">Culture<span>.</span></a>
          <div className="nav-actions">
            <a href="#sources">{text.sources}</a>
            <span className="language-switch" aria-label="Language">
              <a className={locale === "fr" ? "active" : ""} href={languageHref("/", "fr")}>FR</a>
              <a className={locale === "en" ? "active" : ""} href={languageHref("/", "en")}>EN</a>
            </span>
          </div>
        </nav>
        <div className="hero-copy" id="top">
          <p className="eyebrow">{text.eyebrow}</p>
          <h1>{text.title}</h1>
          <p className="lede">{text.lede}</p>
        </div>
        <ApiWakeStat
          count={events.length}
          unavailable={!available}
          healthUrl={apiHealthUrl}
          locale={locale}
          countLabel={text.count}
        />
      </header>

      <EventExplorer events={events} locale={locale} />

      <section className="sources" id="sources">
        <div>
          <p className="eyebrow">{text.registry}</p>
          <h2>{text.sourceTitle}</h2>
          <p>{text.sourceText}: {healthySources} {text.current} {sources.length}.</p>
        </div>
        <div className="source-list">
          {!available ? <p className="source-row">{text.unavailable}</p> : sources.map((source) => (
            <a className="source-row" href={source.homepage_url} key={source.slug} target="_blank" rel="noreferrer">
              <span className={`status status-${source.last_status}`} aria-hidden="true" />
              <span><strong>{source.name}</strong><small>{source.connector_type.toUpperCase()} / {formatSyncDate(source.last_synced_at)}</small></span>
              <span aria-hidden="true">&#8599;</span>
            </a>
          ))}
        </div>
      </section>
      <footer><p>{text.footer}</p><span>Montreal / 2026</span></footer>
    </main>
  );
}
