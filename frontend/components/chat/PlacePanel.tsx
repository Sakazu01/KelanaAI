import Image from "next/image";
import { DESTINATIONS, findDestination, photoUrl } from "@/lib/destinations";
import ItineraryDays from "@/components/trip/ItineraryDays";
import { parseItinerary, type Day } from "@/lib/itinerary";

const planFor = (place: string) => `Plan a 5-day solo trip to ${place} with a budget of USD 1500`;

const ASKS = [
  ["📅 5-day plan", planFor],
  ["🧳 What to pack", (p: string) => `What should I pack for ${p}?`],
  ["🍜 Local food", (p: string) => `What food should I try in ${p}?`],
  ["🛂 Entry rules", (p: string) => `What documents do I need to visit ${p}?`],
] as const;

/** Side panel of a running chat: the place being talked about, plus others to jump to. */
export default function PlacePanel({
  messages,
  onAsk,
}: {
  messages: { content: string }[];
  onAsk: (question: string) => void;
}) {
  const place = findDestination(messages.map((m) => m.content));
  // The newest reply that reads as a day-by-day plan.
  let days: Day[] = [];
  for (let i = messages.length - 1; i >= 0 && days.length === 0; i--) {
    days = parseItinerary(messages[i].content);
  }

  return (
    <aside className="hidden w-80 shrink-0 flex-col overflow-y-auto glass p-3 lg:flex xl:w-[26rem]">
      {place && (
        <>
          <Image
            key={place.photo}
            src={photoUrl(place.photo, 800, 600)}
            alt={place.name}
            width={800}
            height={600}
            unoptimized
            className="rise aspect-video w-full shrink-0 rounded-2xl object-cover"
          />
          <h2 className="px-1 pt-4 text-xl font-semibold tracking-tight">{place.name}</h2>
          <p className="px-1 pt-1 text-sm leading-relaxed text-mist">{place.blurb}</p>
          <div className="flex flex-wrap gap-2 px-1 pt-3">
            {ASKS.map(([label, question]) => (
              <button
                key={label}
                type="button"
                onClick={() => onAsk(question(place.name))}
                className="rounded-full border border-line bg-panel px-3 py-1.5 text-xs transition hover:shadow"
              >
                {label}
              </button>
            ))}
          </div>
        </>
      )}

      {days.length > 0 && (
        <section aria-label="Itinerary" className="px-1 pt-5">
          <h3 className="text-sm font-semibold">
            Itinerary <span className="font-normal text-mist">{days.length} days</span>
          </h3>
          <ItineraryDays days={days} />
        </section>
      )}

      <h3 className="px-1 pb-2 pt-5 text-sm font-semibold">{place ? "More places" : "Where to next?"}</h3>
      <div className="grid grid-cols-2 gap-2">
        {DESTINATIONS.filter((d) => d.name !== place?.name).map((d) => (
          <button
            key={d.name}
            type="button"
            onClick={() => onAsk(planFor(d.name))}
            className="group relative shrink-0 overflow-hidden rounded-xl text-left"
          >
            <Image
              src={photoUrl(d.photo, 320, 220)}
              alt=""
              width={320}
              height={220}
              unoptimized
              className="aspect-16/11 w-full object-cover transition duration-500 group-hover:scale-105"
            />
            <span className="absolute inset-x-0 bottom-0 bg-linear-to-t from-black/70 to-transparent px-2.5 pb-2 pt-6 text-xs font-semibold text-white">
              {d.name}
            </span>
          </button>
        ))}
      </div>
    </aside>
  );
}
