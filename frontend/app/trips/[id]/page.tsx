"use client";

import Image from "next/image";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import ItineraryDays from "@/components/trip/ItineraryDays";
import Markdown from "@/components/ui/Markdown";
import Nav from "@/components/layout/Nav";
import SourceList from "@/components/ui/SourceList";
import RequireAuth from "@/components/auth/RequireAuth";
import { authFetch } from "@/lib/auth";
import { API_BASE } from "@/lib/api";
import { findDestination } from "@/lib/destinations";
import { parseItinerary } from "@/lib/itinerary";
import type { Trip } from "@/lib/types";
import { CHAT_ID_KEY, saveDraft } from "@/lib/chat";
import { formatUsd } from "@/lib/trips";

type Phase = "loading" | "done" | "error" | "not-found";

export default function TripDetail() {
  const { id } = useParams<{ id: string }>();
  const [trip, setTrip] = useState<Trip | null>(null);
  const [phase, setPhase] = useState<Phase>("loading");
  const [error, setError] = useState("");
  const [deleteError, setDeleteError] = useState("");
  const router = useRouter();

  async function deleteTrip() {
    if (!window.confirm("Delete this trip? This can't be undone.")) return;
    const response = await authFetch(`/api/v1/trips/${id}`, { method: "DELETE" });
    if (response.ok) router.push("/trips");
    else setDeleteError(`Couldn't delete this trip (${response.status}).`);
  }

  useEffect(() => {
    let cancelled = false;
    authFetch(`/api/v1/trips/${id}`)
      .then((response) => {
        if (response.status === 404 || response.status === 403) throw new Error("not-found");
        if (!response.ok) throw new Error(`GET /api/v1/trips/${id} returned ${response.status}`);
        return response.json();
      })
      .then((data: Trip) => {
        if (cancelled) return;
        setTrip(data);
        setPhase("done");
      })
      .catch((cause) => {
        if (cancelled) return;
        if (cause instanceof Error && cause.message === "not-found") {
          setPhase("not-found");
        } else {
          setError(cause instanceof Error ? cause.message : String(cause));
          setPhase("error");
        }
      });
    return () => {
      cancelled = true;
    };
  }, [id]);

  const days = parseItinerary(trip?.ai_recommendation ?? "");

  const place = trip ? findDestination([trip.destination]) : undefined;

  return (
    <RequireAuth>
    <main className="flex-1">
      <Nav />

      <section className="mx-auto max-w-6xl px-6 pb-16 pt-28">
        <Link
          href="/trips"
          className="font-board text-[11px] font-semibold uppercase tracking-[0.16em] text-mist transition hover:text-signal"
        >
          ← All trips
        </Link>
        {phase === "done" && (
          <button
            type="button"
            onClick={deleteTrip}
            className="float-right rounded-full border border-line bg-panel px-4 py-1.5 text-xs font-semibold text-red-700 transition hover:border-red-700"
          >
            Delete trip
          </button>
        )}
        {deleteError && <p role="alert" className="mt-2 text-sm text-red-700">{deleteError}</p>}

        {phase === "loading" && (
          <p className="mt-8 rounded-xl border border-dashed border-line px-6 py-10 text-center font-board text-[12px] uppercase tracking-[0.2em] text-mist">
            Loading trip
          </p>
        )}

        {phase === "not-found" && (
          <div className="mt-8 rounded-xl border border-dashed border-line px-6 py-10 text-center">
            <p className="font-board text-[12px] uppercase tracking-[0.2em] text-mist">
              This trip doesn&apos;t exist
            </p>
            <Link
              href="/trips"
              className="mt-5 inline-block rounded-lg border border-signal/50 px-5 py-2.5 font-board text-[12px] font-semibold uppercase tracking-[0.16em] text-signal transition hover:bg-signal hover:text-ink"
            >
              Back to trip history
            </Link>
          </div>
        )}

        {phase === "error" && (
          <div className="mt-8 rounded-xl border border-signal/40 bg-signal/10 px-6 py-8">
            <p className="font-display text-xl font-semibold text-signal">
              Couldn&apos;t load this trip
            </p>
            <p className="mt-2 text-sm leading-relaxed text-paper/80">
              {error}. Check that FastAPI is running on{" "}
              <code className="font-board text-signal">{API_BASE}</code>.
            </p>
          </div>
        )}

        {phase === "done" && trip && (
          <div className="mt-4 grid items-start gap-4 lg:grid-cols-[1fr_20rem]">
            <div className="glass p-5 sm:p-7">
              <h1 className="font-display text-3xl font-semibold tracking-tight sm:text-4xl">
                {trip.days} days in {trip.destination}
              </h1>
              <ul aria-label="Trip details" className="mt-4 flex flex-wrap gap-2">
                {[
                  trip.travel_season,
                  trip.travel_style,
                  trip.category,
                  formatUsd(trip.budget),
                  `${formatUsd(trip.daily_budget)} / day`,
                  trip.reccomendation_transport,
                ]
                  .filter(Boolean)
                  .map((chip, i) => (
                    <li key={i} className="rounded-full border border-line bg-panel px-3 py-1.5 text-xs">
                      {chip}
                    </li>
                  ))}
              </ul>

              <h2 className="mt-8 text-lg font-semibold">
                Itinerary{" "}
                {days.length > 0 && <span className="text-sm font-normal text-mist">{days.length} days</span>}
              </h2>
              {days.length > 0 ? (
                <ItineraryDays days={days} />
              ) : trip.ai_recommendation ? (
                <div className="mt-4">
                  <Markdown>{trip.ai_recommendation}</Markdown>
                </div>
              ) : (
                <p className="mt-4 rounded-2xl border border-dashed border-line px-6 py-10 text-center text-sm text-mist">
                  No itinerary generated for this trip yet
                </p>
              )}
              {trip.ai_recommendation && <SourceList sources={trip.sources ?? []} />}
            </div>

            <aside className="glass p-3 lg:sticky lg:top-4">
              {place && (
                <>
                  <Image
                    src={place.photo}
                    alt={place.name}
                    width={800}
                    height={600}
                    unoptimized
                    className="aspect-4/3 w-full rounded-2xl object-cover"
                  />
                  <p className="px-1 pt-3 text-sm leading-relaxed text-mist">{place.blurb}</p>
                </>
              )}
              <Link
                href="/chat"
                onClick={() => {
                  // Start a fresh chat with this trip typed into the composer.
                  localStorage.removeItem(CHAT_ID_KEY);
                  saveDraft(`Refine my ${trip.days}-day trip to ${trip.destination}: `, false);
                }}
                className="mt-3 flex justify-center rounded-xl bg-[#151515] px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-black/80"
              >
                Refine this plan in chat
              </Link>
            </aside>
          </div>
        )}
      </section>
    </main>
    </RequireAuth>
  );
}
