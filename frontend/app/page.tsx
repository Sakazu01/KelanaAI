"use client";

import { useRouter } from "next/navigation";
import { useEffect } from "react";
import Landing from "@/components/landing/Landing";
import Nav from "@/components/layout/Nav";
import { useAuth } from "@/components/auth/AuthProvider";

/** Visitors see the landing page; trips are planned in the chat once signed in. */
export default function Home() {
  const { user, status } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (user) router.replace("/chat");
  }, [user, router]);

  if (status !== "ready" || user) return <main className="flex-1" />;

  return (
    <main data-landing className="flex-1">
      <Nav />
      <Landing />
    </main>
  );
}
