import Image from "next/image";
import { useRef } from "react";
import { DESTINATIONS } from "@/lib/destinations";

// Shared by the landing page and the empty chat screen.
const TILT = ["-rotate-12 translate-y-3", "-rotate-6 translate-y-1", "z-10", "rotate-6 translate-y-1", "rotate-12 translate-y-3"];

/** Fanned photos above the greeting. */
export function PhotoFan() {
  return (
    <div aria-hidden className="rise flex justify-center pb-2">
      {DESTINATIONS.slice(0, 5).map(({ name, photo }, i) => (
        <Image
          key={name}
          src={photo}
          alt=""
          width={200}
          height={260}
          unoptimized
          className={`-mx-2 h-20 w-14 sm:h-28 sm:w-20 rounded-2xl border-4 border-white object-cover shadow-lg ${TILT[i]}`}
        />
      ))}
    </div>
  );
}

/** Horizontally scrolling "Popular Destinations" cards. */
export function DestinationCards({ onPick }: { onPick: (name: string) => void }) {
  const row = useRef<HTMLDivElement>(null);
  const slide = (direction: 1 | -1) =>
    row.current?.scrollBy({ left: direction * row.current.clientWidth * 0.8, behavior: "smooth" });

  return (
    <>
      <div className="rise mt-8 flex items-center justify-between [--delay:450ms]">
        <h2 className="glass w-fit px-4 py-1.5 text-left text-sm font-semibold">Popular Destinations</h2>
        <div className="flex gap-2">
          {([-1, 1] as const).map((direction) => (
            <button
              key={direction}
              type="button"
              onClick={() => slide(direction)}
              aria-label={direction < 0 ? "Previous destinations" : "Next destinations"}
              className="grid size-9 place-items-center rounded-full border border-white/75 bg-white/70 text-paper backdrop-blur-md transition hover:bg-white"
            >
              {direction < 0 ? "←" : "→"}
            </button>
          ))}
        </div>
      </div>
      <div ref={row} className="mt-1 flex snap-x gap-4 overflow-x-auto pb-3 pt-2 [scrollbar-width:none]">
        {DESTINATIONS.map(({ name, blurb, photo, credit }, i) => (
          <button
            key={name}
            type="button"
            onClick={() => onPick(name)}
            style={{ animationDelay: `${450 + i * 90}ms` }}
            className="rise group flex w-64 sm:w-72 shrink-0 snap-start flex-col rounded-2xl border border-white/75 bg-white/60 p-1.5 backdrop-blur-md text-left text-paper transition duration-300 hover:-translate-y-1.5 hover:bg-white/80 hover:shadow-xl"
          >
            <span className="block overflow-hidden rounded-xl">
              <Image
                src={photo}
                alt=""
                width={480}
                height={300}
                unoptimized
                className="aspect-8/5 w-full object-cover transition duration-500 group-hover:scale-105"
              />
            </span>
            <span className="block px-2 pt-2.5 text-sm font-semibold">{name}</span>
            <span className="block flex-1 px-2 pt-1 text-xs leading-relaxed text-mist">{blurb}</span>
            <span className="block px-2 pb-1.5 pt-1 text-[10px] text-mist">Photo: {credit}</span>
          </button>
        ))}
      </div>
    </>
  );
}
