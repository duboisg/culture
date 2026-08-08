"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";
import type { Locale } from "./localization";

const copy = {
  fr: "Reveil du catalogue",
  en: "Waking catalog",
};

function wait(milliseconds: number) {
  return new Promise((resolve) => setTimeout(resolve, milliseconds));
}

export function ApiWakeStat({
  count,
  unavailable,
  healthUrl,
  locale,
  countLabel,
}: {
  count: number;
  unavailable: boolean;
  healthUrl: string;
  locale: Locale;
  countLabel: string;
}) {
  const router = useRouter();

  useEffect(() => {
    if (!unavailable) return;

    let stopped = false;
    const controller = new AbortController();

    async function wakeApi() {
      while (!stopped) {
        try {
          await fetch(healthUrl, {
            cache: "no-store",
            mode: "no-cors",
            signal: controller.signal,
          });
        } catch (error) {
          if (error instanceof Error && error.name === "AbortError") return;
        }

        if (stopped) return;
        router.refresh();
        await wait(6_000);
      }
    }

    void wakeApi();
    return () => {
      stopped = true;
      controller.abort();
    };
  }, [healthUrl, router, unavailable]);

  if (unavailable) {
    return (
      <div className="hero-stat hero-stat-waking" role="status" aria-live="polite">
        <span className="wake-orbit" aria-hidden="true" />
        <span className="wake-label">{copy[locale]}</span>
      </div>
    );
  }

  return (
    <div className="hero-stat" aria-label={countLabel}>
      <strong>{count}</strong><span>{countLabel}</span>
    </div>
  );
}
