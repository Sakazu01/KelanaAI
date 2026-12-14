"use client";

import { useState } from "react";
import { useAuth } from "./AuthProvider";

const CHOICES = [
  { value: "foreign", label: "🌏 Foreign tourist" },
  { value: "domestic", label: "🇮🇩 Indonesian" },
] as const;

/** Picks who the answers are for: visa rules and currency differ. */
export default function TravellerChoice() {
  const { user, setTravellerType } = useAuth();
  const [error, setError] = useState("");

  return (
    <div>
      <div role="group" aria-label="Traveller type" className="flex flex-wrap justify-center gap-2">
        {CHOICES.map(({ value, label }) => (
          <button
            key={value}
            type="button"
            aria-pressed={user?.traveller_type === value}
            onClick={() => setTravellerType(value).catch(() => setError("Couldn't save that. Try again."))}
            className="rounded-full border border-line bg-panel px-4 py-2 text-xs font-semibold transition hover:-translate-y-0.5 hover:shadow aria-pressed:border-signal aria-pressed:bg-signal aria-pressed:text-ink"
          >
            {label}
          </button>
        ))}
      </div>
      {error && <p role="alert" className="mt-2 text-center text-xs text-signal">{error}</p>}
    </div>
  );
}
