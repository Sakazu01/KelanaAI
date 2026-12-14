import { documentUrl } from "@/lib/api";
import type { Source } from "@/lib/types";

/** The documents an answer or a saved plan was built with. */
export default function SourceList({ sources }: { sources: Source[] }) {
  if (sources.length === 0) {
    return (
      <p className="mt-4 text-xs text-mist">
        No sources: this comes from general knowledge. Check official websites before relying on it.
      </p>
    );
  }

  return (
    <div className="mt-4">
      <p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-mist">Documents consulted</p>
      <ul className="mt-2 space-y-1">
        {sources.map((s) => (
          <li key={s.file} className="text-xs text-paper/80">
            {s.page ? (
              <a href={documentUrl(s.file, s.page)} target="_blank" rel="noopener noreferrer" className="underline">
                {s.title} (page {s.page})
              </a>
            ) : s.url?.startsWith("https://") ? (
              <a href={s.url} target="_blank" rel="noopener noreferrer" className="underline">
                {s.title}
              </a>
            ) : (
              s.title
            )}
            {s.page && s.url?.startsWith("https://") && (
              <a href={s.url} target="_blank" rel="noopener noreferrer" className="ml-1 text-mist underline">
                official source
              </a>
            )}
            <span className="text-mist">
              {s.publisher ? ` · ${s.publisher}` : ""}
              {s.checked_at ? ` · checked ${s.checked_at}` : " · not verified yet"}
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}
