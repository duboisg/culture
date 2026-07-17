"use client";

import { useDeferredValue, useState } from "react";
import type { EventItem } from "./types";

const dateFormatter = new Intl.DateTimeFormat("fr-CA", {
  weekday: "short",
  day: "numeric",
  month: "short",
  timeZone: "America/Toronto",
});

function dayKey(value: string) {
  return value.slice(0, 10);
}

function formatDate(value: string) {
  return dateFormatter.format(new Date(`${value}T12:00:00-04:00`));
}

type TimeWindow = "today" | "weekend" | "fortnight";

function torontoToday() {
  return new Intl.DateTimeFormat("en-CA", {
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    timeZone: "America/Toronto",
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

export function EventExplorer({ events }: { events: EventItem[] }) {
  const [query, setQuery] = useState("");
  const [borough, setBorough] = useState("all");
  const [timeWindow, setTimeWindow] = useState<TimeWindow>("today");
  const deferredQuery = useDeferredValue(query.trim().toLocaleLowerCase("fr"));
  const boroughs = Array.from(
    new Set(events.map((event) => event.borough).filter((value): value is string => Boolean(value))),
  ).sort((a, b) => a.localeCompare(b, "fr"));

  const filtered = events.filter((event) => {
    const matchesBorough = borough === "all" || event.borough === borough;
    const haystack = [event.title, event.venue_name, event.event_type, event.audience]
      .filter(Boolean)
      .join(" ")
      .toLocaleLowerCase("fr");
    return (
      matchesBorough &&
      isInWindow(dayKey(event.starts_on), timeWindow) &&
      (!deferredQuery || haystack.includes(deferredQuery))
    );
  });

  const groups = Map.groupBy(filtered, (event) => dayKey(event.starts_on));

  return (
    <section className="explorer" aria-labelledby="events-heading">
      <div className="explorer-heading">
        <div>
          <p className="eyebrow">Une fenetre a la fois</p>
          <h2 id="events-heading">{filtered.length} occasions de sortir</h2>
          <div className="time-windows" aria-label="Periode affichee">
            {([
              ["today", "Aujourd'hui"],
              ["weekend", "Ce week-end"],
              ["fortnight", "14 jours"],
            ] as const).map(([value, label]) => (
              <button
                className={timeWindow === value ? "active" : ""}
                key={value}
                onClick={() => setTimeWindow(value)}
                type="button"
              >
                {label}
              </button>
            ))}
          </div>
        </div>
        <div className="filters">
          <label>
            <span>Filtrer</span>
            <input
              type="search"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="concert, famille, musee..."
            />
          </label>
          <label>
            <span>Arrondissement</span>
            <select value={borough} onChange={(event) => setBorough(event.target.value)}>
              <option value="all">Tous</option>
              {boroughs.map((name) => (
                <option key={name} value={name}>{name}</option>
              ))}
            </select>
          </label>
        </div>
      </div>

      {filtered.length === 0 ? (
        <p className="empty">Aucun evenement ne correspond a ces filtres.</p>
      ) : (
        <div className="event-days">
          {Array.from(groups.entries()).map(([date, dayEvents]) => (
            <section className="event-day" key={date}>
              <h3>{formatDate(date)}</h3>
              <div className="event-grid">
                {dayEvents.map((event) => (
                  <article className="event-card" key={`${event.id}-${event.starts_on}`}>
                    <div className="event-meta">
                      {event.event_type && <span>{event.event_type}</span>}
                      {event.cost && <span>{event.cost}</span>}
                    </div>
                    <h4>{event.title}</h4>
                    <p className="venue">{event.venue_name ?? event.borough ?? "Montreal"}</p>
                    {event.description && <p className="description">{event.description}</p>}
                    <a href={event.event_url} target="_blank" rel="noreferrer">
                      Voir a la source <span aria-hidden="true">&#8599;</span>
                    </a>
                  </article>
                ))}
              </div>
            </section>
          ))}
        </div>
      )}
    </section>
  );
}
