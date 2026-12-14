"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useAuth } from "@/components/auth/AuthProvider";
import Logo from "./Logo";
import { CHAT_ID_KEY } from "@/lib/chat";

const ICONS = {
  new: "M12 20h9M16.5 3.5a2.1 2.1 0 013 3L7 19l-4 1 1-4z",
  history: "M3 12a9 9 0 103-6.7L3 8M3 3v5h5M12 7v5l3 2",
  trips: "M4 8h16v12H4zM9 8V5h6v3",
  logout: "M9 4H5v16h4M16 8l4 4-4 4M20 12H10",
};

function Icon({ name }: { name: keyof typeof ICONS }) {
  return (
    <svg viewBox="0 0 24 24" className="size-4" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d={ICONS[name]} />
    </svg>
  );
}

/** Side menu of every signed-in page: icons on narrow screens, labelled from lg up. */
export default function AppRail({
  onNewChat,
  onToggleHistory,
  wide = false,
  children,
}: {
  onNewChat?: () => void;
  onToggleHistory?: () => void;
  wide?: boolean;
  children?: React.ReactNode;
}) {
  const router = useRouter();
  const { user, logout } = useAuth();
  const label = wide ? "inline" : "hidden lg:inline";
  const item = `flex h-9 items-center gap-3 rounded-xl px-2.5 text-sm text-mist transition hover:bg-paper/5 hover:text-paper ${wide ? "w-full" : "lg:w-full"}`;
  const primary = `flex h-9 items-center gap-3 rounded-xl bg-[#151515] px-2.5 text-sm font-semibold text-white transition hover:bg-black/80 ${wide ? "w-full justify-center" : "lg:w-full lg:justify-center"}`;

  return (
    <nav aria-label="Main" className={`flex min-h-0 shrink-0 flex-col items-center gap-1.5 border-r border-white/70 bg-white/55 px-2.5 py-4 backdrop-blur-lg ${wide ? "w-60" : "w-14 lg:w-60"}`}>
      <Link href="/chat" aria-label="Kelana AI" className={`mb-3 flex items-center gap-2.5 ${wide ? "w-full" : "lg:w-full"}`}>
        <span className="grid size-9 place-items-center rounded-xl bg-[#151515] text-[#f7f2e6]">
          <Logo className="w-6" />
        </span>
        <span className={`${label} font-semibold`}>Kelana AI</span>
      </Link>
      {onNewChat ? (
        <button type="button" onClick={onNewChat} aria-label="New chat" title="New chat" className={primary}>
          <Icon name="new" />
          <span className={label}>New chat</span>
        </button>
      ) : (
        <Link href="/chat" onClick={() => localStorage.removeItem(CHAT_ID_KEY)} aria-label="New chat" title="New chat" className={primary}>
          <Icon name="new" />
          <span className={label}>New chat</span>
        </Link>
      )}
      {onToggleHistory ? (
        <button type="button" onClick={onToggleHistory} aria-label="Chat history" title="Chat history" className={item}>
          <Icon name="history" />
          <span className={label}>History</span>
        </button>
      ) : (
        <Link href="/chat" aria-label="Chat history" title="Chat history" className={item}>
          <Icon name="history" />
          <span className={label}>History</span>
        </Link>
      )}
      <Link href="/trips" aria-label="My trips" title="My trips" className={item}>
        <Icon name="trips" />
        <span className={label}>My trips</span>
      </Link>

      {children}

      <button
        type="button"
        onClick={() => {
          logout();
          router.push("/login");
        }}
        aria-label="Log out"
        title="Log out"
        className={`mt-auto ${item}`}
      >
        <Icon name="logout" />
        <span className={label}>Log out</span>
      </button>
      <Link href="/profile" aria-label="Profile" title="Profile" className={`flex items-center gap-2.5 ${wide ? "w-full" : "lg:w-full"}`}>
        <span className="grid size-8 shrink-0 place-items-center rounded-full bg-deep text-xs font-semibold">
          {(user?.name || "K").charAt(0).toUpperCase()}
        </span>
        <span className={`${label} truncate text-sm`}>{user?.name || "Profile"}</span>
      </Link>
    </nav>
  );
}
