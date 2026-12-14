"use client";

import { useRouter } from "next/navigation";
import type { FormEvent } from "react";
import { DRAFT_KEY } from "@/lib/destinations";
import { DestinationCards } from "./Destinations";

const FIELDS = [
  { name: "destination", label: "Where to", type: "text", placeholder: "Japan, Bali…" },
  { name: "days", label: "Days", type: "number", placeholder: "5", min: 1, max: 60 },
  { name: "budget", label: "Budget (USD)", type: "number", placeholder: "1500", min: 50 },
];

/** Keeps what the visitor asked for, so chat can prefill it after sign-up. */
function saveDraft(draft: object) {
  try {
    sessionStorage.setItem(DRAFT_KEY, JSON.stringify(draft));
  } catch {
    /* storage blocked - the visitor just retypes after signing up */
  }
}

function SearchBar() {
  const router = useRouter();

  function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    saveDraft(Object.fromEntries(new FormData(event.currentTarget)));
    router.push("/register");
  }

  return (
    <form
      onSubmit={onSubmit}
      className="mt-6 grid gap-2 rounded-3xl bg-white p-2 text-left text-paper border border-line shadow-lg shadow-black/5 sm:grid-cols-[2fr_1fr_1.3fr_auto] sm:rounded-full"
    >
      {FIELDS.map(({ label, ...input }) => (
        <label key={input.name} className="min-w-0 px-4 py-1 sm:border-r sm:border-line">
          <span className="block text-[11px] font-semibold text-mist">{label}</span>
          <input
            {...input}
            required
            className="w-full bg-transparent text-sm font-medium placeholder:font-normal placeholder:text-mist focus:outline-none"
          />
        </label>
      ))}
      <button
        type="submit"
        className="rounded-full bg-[#151515] px-7 py-3 text-sm font-semibold text-white transition hover:bg-black/80"
      >
        Plan my trip
      </button>
    </form>
  );
}

/** One focal point: headline and search, destinations underneath. */
export default function Landing() {
  const router = useRouter();

  return (
    <section className="mx-auto flex min-h-svh max-w-6xl flex-col justify-center px-4 pb-6 pt-28 text-center sm:px-8">
      <div className="glass mx-auto w-full max-w-4xl px-4 py-8">
        <h1 className="rise text-[clamp(2.5rem,6vw,4.5rem)] font-semibold leading-[1.05] tracking-tight">
          Plan smarter. Travel better.
        </h1>
        <p className="rise mx-auto mt-4 max-w-md text-base leading-relaxed text-paper/80 [--delay:100ms]">
          Say where, how long and what you can spend. You get a day-by-day plan.
        </p>
        <div className="rise mt-4 [--delay:200ms]">
          <SearchBar />
        </div>
      </div>

      <DestinationCards
        onPick={(destination) => {
          saveDraft({ destination, days: 5, budget: 1500 });
          router.push("/register");
        }}
      />
    </section>
  );
}
