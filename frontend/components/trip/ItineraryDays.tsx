import MapLink from "@/components/ui/MapLink";
import { dayCity, type Day } from "@/lib/itinerary";

/** Collapsible days with a timeline of places. Used by the trip page and the chat side panel. */
export default function ItineraryDays({ days }: { days: Day[] }) {
  return (
    <>
      {days.map((day) => (
        <details key={day.title} open className="mt-4">
          <summary className="cursor-pointer text-sm font-semibold">{day.title}</summary>
          <ol className="ml-1.5 mt-3 space-y-2.5 border-l border-line">
            {day.slots.flatMap((slot) =>
              slot.items.map((item, i) => (
                <li key={`${slot.label}-${i}`} className="relative ml-4 rounded-2xl border border-line bg-panel px-4 py-3">
                  <span aria-hidden className="absolute -left-[1.3rem] top-4 size-2 rounded-full border-2 border-paper bg-panel" />
                  <p className="text-xs text-mist">{slot.label}</p>
                  {item.name && (
                    <p className="flex flex-wrap items-baseline justify-between gap-x-3 text-sm font-semibold">
                      {item.name}
                      <MapLink place={item.name} city={dayCity(day.title)} />
                    </p>
                  )}
                  {item.detail && <p className="text-sm leading-relaxed text-paper/80">{item.detail}</p>}
                </li>
              )),
            )}
          </ol>
        </details>
      ))}
    </>
  );
}
