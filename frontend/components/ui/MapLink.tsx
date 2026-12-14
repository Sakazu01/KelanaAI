import ExternalLink from "@/components/ui/ExternalLink";
import { mapsUrl } from "@/lib/itinerary";

/** Opens the place in Google Maps. Also the quickest way to see that it really exists. */
export default function MapLink({ place, city }: { place: string; city: string }) {
  return (
    <ExternalLink
      href={mapsUrl(place, city)}
      aria-label={`Open ${place} in Google Maps`}
      className="whitespace-nowrap text-xs font-semibold text-signal underline-offset-2 hover:underline"
    >
      📍 Maps
    </ExternalLink>
  );
}
