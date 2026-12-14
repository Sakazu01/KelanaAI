import { mapsUrl } from "@/lib/itinerary";

/** Opens the place in Google Maps. Also the quickest way to see that it really exists. */
export default function MapLink({ place, city }: { place: string; city: string }) {
  return (
    <a
      href={mapsUrl(place, city)}
      target="_blank"
      rel="noopener noreferrer"
      aria-label={`Open ${place} in Google Maps`}
      className="whitespace-nowrap text-xs font-semibold text-signal underline-offset-2 hover:underline"
    >
      📍 Maps
    </a>
  );
}
