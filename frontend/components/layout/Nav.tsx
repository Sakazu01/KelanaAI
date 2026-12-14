"use client";

import Link from "next/link";
import { useAuth } from "@/components/auth/AuthProvider";
import AppRail from "./AppRail";
import Logo from "./Logo";

const link =
  "whitespace-nowrap rounded-full px-3 py-2 sm:px-4 text-xs font-semibold uppercase tracking-[0.1em] transition";

export default function Nav() {
  const { user } = useAuth();

  // Signed in: the same side rail as the chat window, on every page.
  if (user) {
    return (
      // data-rail pads the body so the fixed rail never covers content.
      <div data-rail className="fixed inset-y-0 left-0 z-20 flex">
        <AppRail />
      </div>
    );
  }

  return (
    // A floating pill sitting inside the landing photo.
    <div className="drop fixed inset-x-0 top-4 z-20 px-4 sm:top-6 sm:px-10">
      <nav className="mx-auto flex h-14 w-full max-w-6xl items-center justify-between gap-2 rounded-full sm:gap-4 border border-line/70 bg-panel/85 pl-4 pr-2 sm:pl-5 shadow-lg shadow-black/10 backdrop-blur">
        <Link href="/" className="flex items-center gap-2 whitespace-nowrap text-base font-medium sm:text-lg tracking-tight text-[#151515]">
          <Logo className="h-4 w-auto shrink-0" />
          <span>Kelana AI</span>
        </Link>
        <div className="flex items-center gap-1 sm:gap-2">
          <Link href="/login" className={`${link} text-paper/75 hover:text-signal`}>
            Log in
          </Link>
          <Link href="/register" className={`${link} bg-signal text-ink hover:bg-signal/85`}>
            Register
          </Link>
        </div>
      </nav>
    </div>
  );
}
