/** localStorage key: the conversation the chat page reopens. Remove it to start a new one. */
export const CHAT_ID_KEY = "kelana_chat_conversation_id";

const DRAFT_KEY = "kelana_trip_draft";

/** A question waiting for the chat: `send` posts it at once, otherwise it is only typed in. */
export function saveDraft(text: string, send: boolean) {
  try {
    sessionStorage.setItem(DRAFT_KEY, JSON.stringify({ text, send }));
  } catch {
    /* storage blocked - the visitor just retypes after signing up */
  }
}

export function readDraft(): { text: string; send: boolean } {
  try {
    const draft = JSON.parse(sessionStorage.getItem(DRAFT_KEY) ?? "null");
    if (typeof draft?.text === "string") return draft;
  } catch {
    /* server render, blocked storage or bad JSON */
  }
  return { text: "", send: false };
}

export function clearDraft() {
  sessionStorage.removeItem(DRAFT_KEY);
}
