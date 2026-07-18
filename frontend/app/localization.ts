import type { EventItem } from "./types";

export type Locale = "fr" | "en";

export function getLocale(value: string | undefined): Locale {
  return value === "en" ? "en" : "fr";
}

export function localizeEvent(event: EventItem, locale: Locale) {
  const content = event.translations[locale] ?? event.translations.fr ?? event.translations.en;
  return {
    title: content?.title ?? event.title,
    description: content?.description ?? event.description,
    eventUrl: content?.event_url ?? event.event_url,
    eventType: content?.event_type ?? event.event_type,
    audience: content?.audience ?? event.audience,
  };
}

export function languageHref(path: string, locale: Locale) {
  return `${path}?lang=${locale}`;
}
