export type User = {
  id: number;
  name: string | null;
  email: string;
  traveller_type?: "foreign" | "domestic" | null;
  created_at?: string;
};

export type ConversationMessage = {
  id: number;
  conversation_id: number;
  role: "user" | "assistant";
  content: string;
  created_at: string;
  sources?: string[] | null;
  source_details?: Source[];
};

// A document behind an answer. Null fields have not been filled in yet.
export type Source = {
  page?: number | null; // the PDF page the answer came from
  file: string;
  title: string;
  publisher: string | null;
  url: string | null;
  checked_at: string | null;
};

export type ConversationSummary = {
  id: number;
  title: string | null;
  created_at: string;
};

// The model closes a concrete plan with a ```trip block carrying these four
// fields; the chat turns it into a one-click "save as trip".
export type TripProposal = {
  destination: string;
  days: number;
  budget: number;
  travel_style: string;
};

export type Trip = {
  id: number;
  destination: string;
  days: number;
  budget: number;
  category: string;
  daily_budget: number;
  travel_season: string;
  reccomendation_transport: string;
  travel_style: string | null;
  ai_recommendation: string | null;
  sources?: Source[] | null;
  created_at: string;
};
