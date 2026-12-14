"use client";

import { useEffect, useRef, useState } from "react";
import AppRail from "@/components/layout/AppRail";
import { useAuth } from "@/components/auth/AuthProvider";
import TravellerChoice from "@/components/auth/TravellerChoice";
import RequireAuth from "@/components/auth/RequireAuth";
import ChatSidebar from "@/components/chat/ChatSidebar";
import { DestinationCards, PhotoFan } from "@/components/landing/Destinations";
import PlacePanel from "@/components/chat/PlacePanel";
import TripProposalCard from "@/components/chat/TripProposalCard";
import Markdown from "@/components/ui/Markdown";
import SourceList from "@/components/ui/SourceList";
import { authFetch } from "@/lib/auth";
import { CHAT_ID_KEY, clearDraft, readDraft } from "@/lib/chat";
import { planPrompt } from "@/lib/destinations";
import { parseTripProposal } from "@/lib/itinerary";
import type { ConversationMessage, ConversationSummary } from "@/lib/types";

type Phase = "idle" | "asking" | "error";

function CopyButton({ text }: { text: string }) {
  const [copied, setCopied] = useState(false);
  return (
    <button
      type="button"
      onClick={async () => {
        try {
          await navigator.clipboard.writeText(text);
          setCopied(true);
          setTimeout(() => setCopied(false), 1500);
        } catch {
          /* clipboard blocked (non-secure context) - selection still works */
        }
      }}
      className="font-board text-[10px] font-semibold uppercase tracking-[0.14em] text-mist transition hover:text-signal"
    >
      {copied ? "Copied" : "Copy"}
    </button>
  );
}

const SUGGESTIONS = [
  "How much is the visa on arrival for Indonesia?",
  "Berapa pungutan bagi wisatawan asing di Bali?",
  "IMEI rules when bringing a phone into Indonesia",
  "3 relaxing days in Bali",
];
// Short labels keep the chips on one row; the full question is what gets sent.
const CHIPS = ["🛂 Visa on arrival", "🌺 Pungutan turis Bali", "📱 Indonesia IMEI rules", "🌴 3 relaxing days in Bali"];


function formatTime(iso: string) {
  return new Date(iso).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

export default function ChatPage() {
  const { user } = useAuth();
  const [conversations, setConversations] = useState<ConversationSummary[]>([]);
  const [conversationId, setConversationId] = useState<number | null>(null);
  const [title, setTitle] = useState<string | null>(null);
  const [messages, setMessages] = useState<ConversationMessage[]>([]);
  const [draft] = useState(readDraft);
  const [input, setInput] = useState(draft.send ? "" : draft.text);
  const draftSent = useRef(false);
  const [phase, setPhase] = useState<Phase>("idle");
  const [error, setError] = useState("");
  // null = automatic: shown on wide screens once there is something to list.
  const [historyOpen, setHistoryOpen] = useState<boolean | null>(null);
  const bottomRef = useRef<HTMLDivElement>(null);

  // Sidebar list of every past conversation (backend returns them newest-first).
  useEffect(() => {
    authFetch("/api/v1/conversations")
      .then((res) => (res.ok ? res.json() : []))
      .then((rows: ConversationSummary[]) => setConversations(rows))
      .catch(() => {});
  }, []);

  // Resume the last-opened conversation on first load (if any).
  useEffect(() => {
    const stored = window.localStorage.getItem(CHAT_ID_KEY);
    if (!stored || draft.send) return; // a waiting question starts its own conversation
    const id = Number(stored);
    authFetch(`/api/v1/conversations/${id}/messages`)
      .then((res) => (res.ok ? res.json() : Promise.reject(res)))
      .then((rows: ConversationMessage[]) => {
        setConversationId(id);
        setMessages(rows);
        if (rows[0]) setTitle(rows[0].content.slice(0, 60));
      })
      .catch(() => window.localStorage.removeItem(CHAT_ID_KEY));
  }, [draft]);

  // Auto-scroll to the latest message on open and on every new message.
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ block: "end" });
  }, [messages.length, phase]);

  function startNewChat() {
    // Only resets the view - past conversations stay in the DB and the sidebar.
    window.localStorage.removeItem(CHAT_ID_KEY);
    setConversationId(null);
    setTitle(null);
    setMessages([]);
    setPhase("idle");
    setError("");
    setHistoryOpen(null);
  }

  async function deleteConversation(id: number) {
    if (!window.confirm("Delete this conversation? This can't be undone.")) return;
    const res = await authFetch(`/api/v1/conversations/${id}`, { method: "DELETE" });
    if (!res.ok) {
      setError(`Couldn't delete that conversation (${res.status}).`);
      setPhase("error");
      return;
    }
    setConversations((prev) => prev.filter((c) => c.id !== id));
    if (id === conversationId) startNewChat();
  }

  function openConversation(id: number) {
    setHistoryOpen(null);
    if (id === conversationId) return;
    setPhase("idle");
    setError("");
    authFetch(`/api/v1/conversations/${id}/messages`)
      .then((res) => (res.ok ? res.json() : Promise.reject(res)))
      .then((rows: ConversationMessage[]) => {
        setConversationId(id);
        setMessages(rows);
        setTitle(rows[0]?.content.slice(0, 60) ?? null);
        window.localStorage.setItem(CHAT_ID_KEY, String(id));
      })
      .catch(() => {
        setError("Couldn't load that conversation.");
        setPhase("error");
      });
  }

  async function send(text: string) {
    const trimmed = text.trim();
    if (!trimmed || phase === "asking") return;
    setPhase("asking");
    setError("");
    setInput("");

    const optimisticUser: ConversationMessage = {
      id: Date.now(),
      conversation_id: conversationId ?? 0,
      role: "user",
      content: trimmed,
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, optimisticUser]);
    if (!title) setTitle(trimmed.slice(0, 60));

    try {
      let id = conversationId;
      if (id === null) {
        const created = await authFetch("/api/v1/conversations", { method: "POST", body: "{}" });
        if (!created.ok) throw new Error(`POST /api/v1/conversations returned ${created.status}`);
        const newId = (await created.json()).conversation_id as number;
        id = newId;
        setConversationId(newId);
        window.localStorage.setItem(CHAT_ID_KEY, String(newId));
        setConversations((prev) => [
          { id: newId, title: trimmed.slice(0, 60), created_at: new Date().toISOString() },
          ...prev,
        ]);
      }

      const response = await authFetch(`/api/v1/conversations/${id}/messages`, {
        method: "POST",
        body: JSON.stringify({ content: trimmed }),
      });
      if (response.status === 429) throw new Error("Too many messages. Wait a minute and try again.");
      if (!response.ok) {
        throw new Error(`POST /api/v1/conversations/${id}/messages returned ${response.status}`);
      }
      const aiMessage = (await response.json()) as ConversationMessage;
      setMessages((prev) => [...prev, aiMessage]);
      setPhase("idle");
    } catch (cause) {
      console.error(cause);
      // Nothing was saved, so drop the bubble; the text goes back into the composer.
      setMessages((prev) => prev.filter((m) => m.id !== optimisticUser.id));
      const limited = cause instanceof Error && cause.message.startsWith("Too many");
      setError(limited ? cause.message : "Your message didn't get a reply. Please try again.");
      setInput(trimmed);
      setPhase("error");
    }
  }

  // Send the question typed on the landing page, once, then forget it.
  useEffect(() => {
    if (!user || draftSent.current) return;
    draftSent.current = true;
    clearDraft();
    if (draft.send) queueMicrotask(() => void send(draft.text));
  });

  const sidebarProps = {
    conversations,
    activeId: conversationId,
    onSelect: openConversation,
    onDelete: deleteConversation,
  };

  const empty = messages.length === 0 && phase === "idle";

  // One composer: centred under the greeting on a new chat, docked at the bottom after.
  const composer = (
    <>
    {user && !user.traveller_type && (
      <div className="mb-3">
        <p className="mb-2 text-center text-xs text-mist">Who is travelling?</p>
        <TravellerChoice />
      </div>
    )}
    <form
      className="w-full"
      onSubmit={(e) => {
        e.preventDefault();
        send(input);
      }}
    >
      <div className="flex items-end gap-2 rounded-3xl bg-[#151515] p-2 text-left text-white shadow-lg shadow-black/20 focus-within:ring-2 focus-within:ring-signal">
        <span aria-hidden className="ml-1 grid size-9 shrink-0 place-items-center self-center rounded-full bg-white/10 text-sm">✈️</span>
        <textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              send(input);
            }
          }}
          rows={1}
          maxLength={2000}
          aria-label="Message"
          placeholder="Ask anything, e.g. 3 days in Yogyakarta"
          className="field-sizing-content max-h-40 w-full resize-none bg-transparent px-3 py-2 text-[15px] placeholder:text-white/60 focus:outline-none"
        />
        <button
          type="submit"
          aria-label="Send message"
          disabled={phase === "asking" || !input.trim()}
          className="grid size-10 shrink-0 place-items-center rounded-full bg-white text-paper transition hover:bg-white/85 disabled:opacity-30"
        >
          &#8593;
        </button>
      </div>
    </form>
    </>
  );

  const historyClass =
    historyOpen === true ? "flex" : historyOpen === false || conversations.length === 0 ? "hidden" : "hidden lg:flex";

  function toggleHistory() {
    const visible =
      historyClass === "flex" || (historyClass !== "hidden" && window.matchMedia("(min-width: 1024px)").matches);
    setHistoryOpen(!visible);
  }

  return (
    <RequireAuth>
      <main data-chat className="flex h-svh">
        <div className="flex min-h-0 w-full overflow-hidden">
          <AppRail onNewChat={startNewChat} onToggleHistory={toggleHistory} wide={historyOpen === true}>
            <ChatSidebar {...sidebarProps} className={`${historyClass} mt-2 min-h-0 w-full flex-1 border-t border-line pt-3`} />
          </AppRail>

          <section className={`m-2 flex min-w-0 flex-1 flex-col sm:m-3 ${empty ? "" : "glass overflow-hidden"}`}>
            <div className="min-h-0 flex-1 overflow-y-auto px-4 sm:px-8">
              {empty ? (
                <div className="mx-auto flex min-h-full max-w-6xl flex-col justify-center py-8 text-center">
                  <div className="glass mx-auto w-full max-w-3xl px-4 py-7">
                  <PhotoFan />
                  <p className="rise mt-3 text-sm text-paper/80">Welcome to Kelana AI{user?.name ? `, ${user.name}` : ""}</p>
                  <h1 className="rise mt-1 text-3xl font-semibold tracking-tight [--delay:100ms]">
                    Plan smarter. Travel better.
                  </h1>
                  <p className="rise mx-auto mt-2 max-w-sm text-sm leading-relaxed text-paper/80 [--delay:150ms]">
                    From quick weekend escapes to dream vacations, get a personal plan in seconds.
                  </p>
                  <div className="rise mx-auto mt-6 w-full max-w-xl [--delay:250ms]">{composer}</div>
                  <div className="rise mt-5 flex flex-wrap justify-center gap-2 [--delay:350ms]">
                    {SUGGESTIONS.map((suggestion, i) => (
                      <button
                        key={suggestion}
                        type="button"
                        onClick={() => send(suggestion)}
                        className="rounded-lg border border-line bg-panel px-3 py-2 text-xs text-paper/70 transition hover:-translate-y-0.5 hover:shadow"
                      >
                        {CHIPS[i]}
                      </button>
                    ))}
                  </div>
                  </div>
                  <DestinationCards onPick={(name) => send(planPrompt(name))} />
                </div>
              ) : (
                <div className="mx-auto max-w-3xl space-y-8 py-8">
                  <h1 className="sr-only">{title ?? "Conversation"}</h1>
                  {messages.map((m) => {
                    if (m.role === "user") {
                      return (
                        <article key={m.id} className="rise ml-auto w-fit max-w-[85%] rounded-3xl bg-deep px-5 py-3">
                          <p className="whitespace-pre-wrap text-[15px] leading-relaxed">{m.content}</p>
                        </article>
                      );
                    }
                    const { proposal, cleaned } = parseTripProposal(m.content);
                    return (
                      <article key={m.id} className="rise">
                        <Markdown>{cleaned}</Markdown>

                        {proposal && <TripProposalCard proposal={proposal} messageId={m.id} />}

                        <SourceList sources={m.source_details ?? []} />

                        <div className="mt-2 flex items-center gap-4">
                          <CopyButton text={cleaned} />
                          <p className="text-[11px] text-mist">{formatTime(m.created_at)}</p>
                        </div>
                      </article>
                    );
                  })}

                  {phase === "asking" && (
                    <p role="status" className="animate-pulse text-sm text-mist">
                      Thinking…
                    </p>
                  )}

                  {phase === "error" && (
                    <p role="alert" className="rounded-xl border border-signal/40 bg-signal/10 px-4 py-3 text-sm text-signal">
                      {error}
                    </p>
                  )}

                  <div ref={bottomRef} />
                </div>
              )}
            </div>

            {!empty && <div className="mx-auto w-full max-w-3xl px-4 pt-2">{composer}</div>}
            <p className="px-4 py-2 text-center text-[11px] text-paper/80">
              KelanaAI can be wrong. Check visa and customs rules with official sources.
            </p>
          </section>

          {!empty && (
            <div className="hidden py-3 pr-3 lg:flex">
              <PlacePanel messages={messages} onAsk={send} />
            </div>
          )}
        </div>
      </main>
    </RequireAuth>
  );
}
