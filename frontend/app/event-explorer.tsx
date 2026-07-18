"use client";

import Link from "next/link";
import { useDeferredValue, useState } from "react";
import { languageHref, localizeEvent, type Locale } from "./localization";
import type { EventItem } from "./types";

type TimeWindow = "today" | "weekend" | "fortnight";
type PricingFilter = "all" | "free" | "paid";
type StatusFilter = "all" | EventItem["status"];

const copy = {
  fr: {
    eyebrow: "Une fenetre a la fois", opportunities: "occasions de sortir", period: "Periode affichee",
    today: "Aujourd'hui", weekend: "Ce week-end", fortnight: "14 jours", filter: "Filtrer",
    placeholder: "concert, famille, musee...", borough: "Arrondissement", allBoroughs: "Tous",
    price: "Acces", allPrices: "Tous", free: "Gratuit", paid: "Payant", donation: "Contribution",
    unknown: "Prix inconnu", empty: "Aucun evenement ne correspond a ces filtres.", details: "Voir la fiche",
    montreal: "Montreal", source: "Source", allSources: "Toutes", status: "Etat", allStatuses: "Tous", scheduled: "Confirme",
    cancelled: "Annule", postponed: "Reporte", unavailable: "Information indisponible",
  },
  en: {
    eyebrow: "One window at a time", opportunities: "reasons to go out", period: "Displayed period",
    today: "Today", weekend: "This weekend", fortnight: "14 days", filter: "Filter",
    placeholder: "concert, family, museum...", borough: "Borough", allBoroughs: "All",
    price: "Admission", allPrices: "All", free: "Free", paid: "Paid", donation: "Donation",
    unknown: "Price unknown", empty: "No events match these filters.", details: "View event",
    montreal: "Montreal", source: "Source", allSources: "All", status: "Status", allStatuses: "All", scheduled: "Confirmed",
    cancelled: "Cancelled", postponed: "Postponed", unavailable: "Information unavailable",
  },
};

function dayKey(value: string) { return value.slice(0, 10); }

function torontoToday() {
  return new Intl.DateTimeFormat("en-CA", {
    year: "numeric", month: "2-digit", day: "2-digit", timeZone: "America/Toronto",
  }).format(new Date());
}

function isInWindow(value: string, window: TimeWindow) {
  const today = torontoToday();
  if (window === "today") return value === today;
  if (window === "fortnight") return true;
  const current = new Date(`${today}T12:00:00-04:00`);
  const day = current.getDay();
  const daysUntilSaturday = day === 6 ? 0 : day === 0 ? -1 : 6 - day;
  const saturday = new Date(current);
  saturday.setDate(current.getDate() + daysUntilSaturday);
  const sunday = new Date(saturday);
  sunday.setDate(saturday.getDate() + 1);
  return value >= dayKey(saturday.toISOString()) && value <= dayKey(sunday.toISOString());
}

function priceLabel(event: EventItem, locale: Locale) {
  const text = copy[locale];
  if (event.pricing_type === "free") return text.free;
  if (event.price_min) {
    const amount = new Intl.NumberFormat(`${locale}-CA`, {
      style: "currency", currency: event.price_currency ?? "CAD",
    }).format(Number(event.price_min));
    return event.price_max && event.price_max !== event.price_min ? `${amount}+` : amount;
  }
  return text[event.pricing_type];
}

export function EventExplorer({ events, locale }: { events: EventItem[]; locale: Locale }) {
  const text = copy[locale];
  const [query, setQuery] = useState("");
  const [borough, setBorough] = useState("all");
  const [source, setSource] = useState("all");
  const [pricing, setPricing] = useState<PricingFilter>("all");
  const [status, setStatus] = useState<StatusFilter>("all");
  const [timeWindow, setTimeWindow] = useState<TimeWindow>("fortnight");
  const deferredQuery = useDeferredValue(query.trim().toLocaleLowerCase(locale));
  const dateFormatter = new Intl.DateTimeFormat(`${locale}-CA`, {
    weekday: "short", day: "numeric", month: "short", timeZone: "America/Toronto",
  });
  const boroughs = Array.from(new Set(events.map((event) => event.borough).filter((value): value is string => Boolean(value))))
    .sort((a, b) => a.localeCompare(b, locale));
  const sources = Array.from(
    new Map(events.map((event) => [event.source_slug, event.source_name])).entries(),
  ).sort(([, first], [, second]) => first.localeCompare(second, locale));
  const filtered = events.filter((event) => {
    const localized = localizeEvent(event, locale);
    const matchesPricing = pricing === "all" || event.pricing_type === pricing;
    const matchesStatus = status === "all" || event.status === status;
    const haystack = [localized.title, event.venue_name, localized.eventType, localized.audience]
      .filter(Boolean).join(" ").toLocaleLowerCase(locale);
    return (borough === "all" || event.borough === borough)
      && (source === "all" || event.source_slug === source)
      && matchesPricing && matchesStatus
      && isInWindow(dayKey(event.starts_on), timeWindow)
      && (!deferredQuery || haystack.includes(deferredQuery));
  });
  const groups = Map.groupBy(filtered, (event) => dayKey(event.starts_on));

  return (
    <section className="explorer" aria-labelledby="events-heading">
      <div className="explorer-heading">
        <div>
          <p className="eyebrow">{text.eyebrow}</p>
          <h2 id="events-heading">{filtered.length} {text.opportunities}</h2>
          <div className="time-windows" aria-label={text.period}>
            {([ ["today", text.today], ["weekend", text.weekend], ["fortnight", text.fortnight] ] as const).map(([value, label]) => (
              <button className={timeWindow === value ? "active" : ""} key={value} onClick={() => setTimeWindow(value)} type="button">{label}</button>
            ))}
          </div>
        </div>
        <div className="filters">
          <label><span>{text.filter}</span><input type="search" value={query} onChange={(event) => setQuery(event.target.value)} placeholder={text.placeholder} /></label>
          <label><span>{text.borough}</span><select value={borough} onChange={(event) => setBorough(event.target.value)}><option value="all">{text.allBoroughs}</option>{boroughs.map((name) => <option key={name} value={name}>{name}</option>)}</select></label>
          <label><span>{text.source}</span><select value={source} onChange={(event) => setSource(event.target.value)}><option value="all">{text.allSources}</option>{sources.map(([slug, name]) => <option key={slug} value={slug}>{name}</option>)}</select></label>
          <label><span>{text.price}</span><select value={pricing} onChange={(event) => setPricing(event.target.value as PricingFilter)}><option value="all">{text.allPrices}</option><option value="free">{text.free}</option><option value="paid">{text.paid}</option></select></label>
          <label><span>{text.status}</span><select value={status} onChange={(event) => setStatus(event.target.value as StatusFilter)}><option value="all">{text.allStatuses}</option><option value="scheduled">{text.scheduled}</option><option value="cancelled">{text.cancelled}</option><option value="postponed">{text.postponed}</option><option value="unavailable">{text.unavailable}</option></select></label>
        </div>
      </div>
      {filtered.length === 0 ? <p className="empty">{text.empty}</p> : (
        <div className="event-days">
          {Array.from(groups.entries()).map(([date, dayEvents]) => (
            <section className="event-day" key={date}>
              <h3>{dateFormatter.format(new Date(`${date}T12:00:00-04:00`))}</h3>
              <div className="event-grid">
                {dayEvents.map((event, index) => {
                  const localized = localizeEvent(event, locale);
                  return (
                    <article className={`event-card event-${event.status}`} key={`${event.id}-${event.starts_at ?? event.starts_on}-${index}`}>
                      <div className="event-meta"><span className={`price price-${event.pricing_type}`}>{priceLabel(event, locale)}</span>{event.status !== "scheduled" && <span className={`event-status status-${event.status}`}>{text[event.status]}</span>}{localized.eventType && <span>{localized.eventType}</span>}</div>
                      <h4>{localized.title}</h4>
                      <p className="venue">{event.venue_name ?? event.borough ?? text.montreal}</p>
                      {localized.description && <p className="description">{localized.description}</p>}
                      <Link href={languageHref(`/events/${event.id}`, locale)}>{text.details} <span aria-hidden="true">&#8594;</span></Link>
                    </article>
                  );
                })}
              </div>
            </section>
          ))}
        </div>
      )}
    </section>
  );
}
