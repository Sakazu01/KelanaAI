/** Indonesian places for the landing page and chat. Photos: Wikimedia Commons, credited as licensed. */
export const DESTINATIONS = [
  {
    name: "Bali",
    blurb: "Lake temples, rice terraces and beaches.",
    photo: "https://thumb.wikimedia.org/wikipedia/commons/thumb/c/c0/Brantan_Bali_Pura-Ulun-Danu-Bratan-01.jpg/960px-Brantan_Bali_Pura-Ulun-Danu-Bratan-01.jpg",
    credit: "CEphoto, Uwe Aranas · CC BY-SA 3.0",
    aliases: [] as string[],
  },
  {
    name: "Yogyakarta",
    blurb: "Temples, batik and royal Javanese culture.",
    photo: "https://thumb.wikimedia.org/wikipedia/commons/thumb/6/66/Yogyakarta_Indonesia_Prambanan-temple-complex-02.jpg/960px-Yogyakarta_Indonesia_Prambanan-temple-complex-02.jpg",
    credit: "CEphoto, Uwe Aranas · CC BY-SA 3.0",
    aliases: ["jogja", "yogya"] as string[],
  },
  {
    name: "Bromo",
    blurb: "Sunrise over a smoking volcano.",
    photo: "https://thumb.wikimedia.org/wikipedia/commons/thumb/d/d0/Gunung_Bromo_sunrise_-_Indonesia.jpg/960px-Gunung_Bromo_sunrise_-_Indonesia.jpg",
    credit: "Thomas Fuhrmann · CC BY-SA 4.0",
    aliases: [] as string[],
  },
  {
    name: "Raja Ampat",
    blurb: "Karst islands and coral reefs.",
    photo: "https://thumb.wikimedia.org/wikipedia/commons/thumb/e/e2/Piaynemo%2C_Raja_Ampat_%2831683906917%29.jpg/960px-Piaynemo%2C_Raja_Ampat_%2831683906917%29.jpg",
    credit: "Peter Harris · CC0",
    aliases: [] as string[],
  },
  {
    name: "Labuan Bajo",
    blurb: "Boats to Komodo and Padar Island.",
    photo: "https://thumb.wikimedia.org/wikipedia/commons/thumb/7/7b/Padar_Island%2C_Komodo_National_Park%2C_Indonesia%2C_20250822_0929_2659.jpg/960px-Padar_Island%2C_Komodo_National_Park%2C_Indonesia%2C_20250822_0929_2659.jpg",
    credit: "Jakub Hałun · CC BY 4.0",
    aliases: ["komodo"] as string[],
  },
  {
    name: "Danau Toba",
    blurb: "A crater lake with an island in the middle.",
    photo: "https://thumb.wikimedia.org/wikipedia/commons/thumb/7/7b/Lake_Toba_%26_Samosir_Island_01.JPG/960px-Lake_Toba_%26_Samosir_Island_01.JPG",
    credit: "Christian Advs Sltg · CC BY-SA 3.0",
    aliases: ["lake toba"] as string[],
  },
];

export const planPrompt = (place: string) => `Plan a 5-day trip to ${place}`;

/** The destination named most recently, by its name or a common alias. */
export function findDestination(texts: string[]) {
  for (let i = texts.length - 1; i >= 0; i--) {
    const text = texts[i].toLowerCase();
    const found = DESTINATIONS.find((d) => [d.name.toLowerCase(), ...d.aliases].some((word) => text.includes(word)));
    if (found) return found;
  }
}
