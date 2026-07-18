import Link from "next/link";
import { notFound } from "next/navigation";
import { loadEvent } from "../../api";
import { getLocale, languageHref, localizeEvent } from "../../localization";

export const revalidate = 300;
export const dynamic = "force-dynamic";

const copy = {
  fr: { back: "Tous les evenements", date: "Date", place: "Lieu", admission: "Acces", status: "Etat", scheduled: "Confirme", cancelled: "Annule", postponed: "Reporte", unavailable: "Information indisponible", free: "Gratuit", paid: "Payant", donation: "Contribution", unknown: "Prix a confirmer", tickets: "Billetterie officielle", source: "Voir la source", provenance: "Source et provenance" },
  en: { back: "All events", date: "Date", place: "Venue", admission: "Admission", status: "Status", scheduled: "Confirmed", cancelled: "Cancelled", postponed: "Postponed", unavailable: "Information unavailable", free: "Free", paid: "Paid", donation: "Donation", unknown: "Price to be confirmed", tickets: "Official tickets", source: "View source", provenance: "Source and provenance" },
};

export default async function EventPage({ params, searchParams }: { params: Promise<{ id: string }>; searchParams: Promise<{ lang?: string }> }) {
  const locale = getLocale((await searchParams).lang);
  const event = await loadEvent((await params).id);
  if (!event) notFound();
  const text = copy[locale];
  const localized = localizeEvent(event, locale);
  const date = new Intl.DateTimeFormat(`${locale}-CA`, { dateStyle: "full", timeZone: "America/Toronto" })
    .format(new Date(`${event.starts_on}T12:00:00-04:00`));
  const exactPrice = event.price_min ? new Intl.NumberFormat(`${locale}-CA`, {
    style: "currency", currency: event.price_currency ?? "CAD",
  }).format(Number(event.price_min)) : null;

  return (
    <main className="event-detail">
      <nav>
        <Link className="wordmark" href={languageHref("/", locale)}>Culture<span>.</span></Link>
        <div className="nav-actions"><Link href={languageHref("/", locale)}>&larr; {text.back}</Link><span className="language-switch"><a className={locale === "fr" ? "active" : ""} href={languageHref(`/events/${event.id}`, "fr")}>FR</a><a className={locale === "en" ? "active" : ""} href={languageHref(`/events/${event.id}`, "en")}>EN</a></span></div>
      </nav>
      <article className="detail-layout">
        <div className="detail-main">
          <p className="eyebrow">{localized.eventType ?? event.source_name}</p>
          {event.status !== "scheduled" && <p className={`detail-status status-${event.status}`}>{text[event.status]}</p>}
          <h1>{localized.title}</h1>
          {localized.description && <p className="detail-description">{localized.description}</p>}
          <div className="detail-actions">
            {event.ticket_url && <a className="primary-action" href={event.ticket_url} target="_blank" rel="noreferrer">{text.tickets} &#8599;</a>}
            <a href={localized.eventUrl} target="_blank" rel="noreferrer">{text.source} &#8599;</a>
          </div>
        </div>
        <aside className="detail-facts">
          {event.image_url && <img src={event.image_url} alt="" />}
          <dl>
            <div><dt>{text.date}</dt><dd>{date}</dd></div>
            <div><dt>{text.place}</dt><dd>{event.venue_name ?? event.borough}{event.address && <small>{event.address}</small>}</dd></div>
            <div><dt>{text.admission}</dt><dd className={`price-text price-${event.pricing_type}`}>{exactPrice ?? text[event.pricing_type]}</dd></div>
            <div><dt>{text.status}</dt><dd className={`status-text status-${event.status}`}>{text[event.status]}</dd></div>
            <div><dt>{text.provenance}</dt><dd>{event.source_name}<small>{new Intl.DateTimeFormat(`${locale}-CA`, { dateStyle: "medium", timeStyle: "short", timeZone: "America/Toronto" }).format(new Date(event.synced_at))}</small></dd></div>
          </dl>
        </aside>
      </article>
    </main>
  );
}
