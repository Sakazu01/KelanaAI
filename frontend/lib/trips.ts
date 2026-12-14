import { authFetch } from "./auth";
import type { Trip } from "./types";

export const formatUsd = (amount: number) => `USD ${amount.toLocaleString("en-US")}`;

/** Save the plan shown in one chat message, exactly as the traveller saw it. */
export async function saveTripFromMessage(messageId: number): Promise<Trip> {
  const response = await authFetch("/api/v1/trips/from-message", {
    method: "POST",
    body: JSON.stringify({ message_id: messageId }),
  });
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(typeof body?.detail === "string" ? body.detail : `Request failed (${response.status})`);
  }
  return response.json();
}
