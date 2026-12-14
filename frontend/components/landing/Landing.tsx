"use client";

import { useRouter } from "next/navigation";
import type { FormEvent } from "react";
import { saveDraft } from "@/lib/chat";
import { planPrompt } from "@/lib/destinations";
import { DestinationCards } from "./Destinations";

/** One headline, one question box, destinations underneath. */
export default function Landing() {
  const router = useRouter();

  /** The question is sent for them as soon as they have an account. */
  function ask(question: string) {
    saveDraft(question, true);
    router.push("/register");
  }

  function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const question = String(new FormData(event.currentTarget).get("question")).trim();
    if (question) ask(question);
  }

  return (
    <section className="mx-auto flex min-h-svh max-w-6xl flex-col justify-center px-4 pb-6 pt-28 text-center sm:px-8">
      <div className="glass mx-auto w-full max-w-4xl px-4 py-8">
        <h1 className="rise text-[clamp(2.5rem,6vw,4.5rem)] font-semibold leading-[1.05] tracking-tight">
          Plan smarter. Travel better.
        </h1>
        <p className="rise mx-auto mt-4 max-w-md text-base leading-relaxed text-paper/80 [--delay:100ms]">
          Ask about visas and local rules, or tell us the trip you have in mind.
        </p>
        <form
          onSubmit={onSubmit}
          className="rise mt-6 flex flex-col gap-2 rounded-3xl border border-line bg-white p-2 shadow-lg shadow-black/5 [--delay:200ms] sm:flex-row sm:rounded-full"
        >
          <input
            name="question"
            required
            maxLength={2000}
            aria-label="Your question"
            placeholder="3 days in Yogyakarta, temples and local food"
            className="min-w-0 flex-1 bg-transparent px-4 py-2 text-sm font-medium placeholder:font-normal placeholder:text-mist focus:outline-none"
          />
          <button
            type="submit"
            className="rounded-full bg-[#151515] px-7 py-3 text-sm font-semibold text-white transition hover:bg-black/80"
          >
            Plan my trip
          </button>
        </form>
      </div>

      <DestinationCards onPick={(destination) => ask(planPrompt(destination))} />
    </section>
  );
}
