export const API_BASE =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

/** The stored copy of a source PDF, opened at the page the answer came from. */
export const documentUrl = (file: string, page: number) =>
  `${API_BASE}/api/v1/documents/${encodeURIComponent(file)}#page=${page}`;
