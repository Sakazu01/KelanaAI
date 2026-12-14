/** Unsplash photos shared by the landing page and the empty chat screen. */
export const DESTINATIONS = [
  {
    name: "Kyoto",
    blurb: "Old streets, temples and tea houses.",
    photo: "photo-1493976040374-85c8e12f0c0e",
  },
  {
    name: "Bali",
    blurb: "Lake temples, rice terraces and beaches.",
    photo: "photo-1537996194471-e657df975ab4",
  },
  {
    name: "Krabi",
    blurb: "Longtail boats between limestone cliffs.",
    photo: "photo-1552465011-b4e21bf6e79a",
  },
  {
    name: "Paris",
    blurb: "Museums by day, the Seine by night.",
    photo: "photo-1502602898657-3e91760cbb34",
  },
  {
    name: "Seoul",
    blurb: "Night markets, palaces and neon streets.",
    photo: "photo-1538485399081-7191377e8241",
  },
  {
    name: "Singapore",
    blurb: "Gardens, hawker food and Marina Bay.",
    photo: "photo-1565967511849-76a60a516170",
  },
];

export const photoUrl = (id: string, w: number, h: number) =>
  `https://images.unsplash.com/${id}?auto=format&fit=crop&w=${w}&h=${h}&q=70`;

/** The destination named most recently; "Japan" counts as Kyoto. */
export function findDestination(texts: string[]) {
  for (let i = texts.length - 1; i >= 0; i--) {
    const text = texts[i].toLowerCase().replace("japan", "kyoto");
    const found = DESTINATIONS.find((d) => text.includes(d.name.toLowerCase()));
    if (found) return found;
  }
}

/** sessionStorage key: the search a visitor typed before signing up. */
export const DRAFT_KEY = "kelana_trip_draft";
