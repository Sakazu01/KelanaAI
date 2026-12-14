import type { ConversationSummary } from "@/lib/types";

type Props = {
  conversations: ConversationSummary[];
  activeId: number | null;
  onSelect: (id: number) => void;
  onDelete: (id: number) => void;
  className?: string;
};

export default function ChatSidebar({
  conversations,
  activeId,
  onSelect,
  onDelete,
  className = "",
}: Props) {
  return (
    <aside className={`flex-col ${className}`}>
      <div className="flex min-h-0 flex-1 flex-col">
        <p className="px-1 text-xs font-semibold text-mist">
          Recent
        </p>
        {conversations.length === 0 ? (
          <p className="mt-3 px-1 text-xs text-mist">No conversations yet</p>
        ) : (
          <ul className="mt-2 space-y-0.5 overflow-y-auto">
            {conversations.map((c) => {
              const active = c.id === activeId;
              return (
                <li key={c.id} className="group relative">
                  <button
                    type="button"
                    onClick={() => onSelect(c.id)}
                    aria-current={active ? "true" : undefined}
                    className={`flex w-full items-center gap-2 rounded-md py-2 pl-3 pr-8 text-left text-sm transition ${
                      active
                        ? "bg-signal/10 text-signal"
                        : "text-paper/75 hover:bg-paper/5 hover:text-paper"
                    }`}
                  >
                    <span
                      aria-hidden
                      className={`size-1.5 shrink-0 rounded-full ${active ? "bg-signal" : "bg-transparent"}`}
                    />
                    <span className="truncate">{c.title?.trim() || "Untitled chat"}</span>
                  </button>
                  <button
                    type="button"
                    onClick={() => onDelete(c.id)}
                    aria-label="Delete conversation"
                    className="absolute right-1 top-1/2 -translate-y-1/2 rounded p-1 text-base leading-none text-mist opacity-60 transition hover:text-signal group-hover:opacity-100"
                  >
                    &times;
                  </button>
                </li>
              );
            })}
          </ul>
        )}
      </div>
    </aside>
  );
}
