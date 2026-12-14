import type { Metadata } from "next";
import Link from "next/link";
import { DM_Sans, Newsreader } from "next/font/google";
import "./globals.css";
import AuthProvider from "@/components/auth/AuthProvider";
import Logo from "@/components/layout/Logo";

const newsreader = Newsreader({
  variable: "--font-newsreader",
  subsets: ["latin"],
});

const dmSans = DM_Sans({
  variable: "--font-dm-sans",
  subsets: ["latin"],
});

const SITE_URL =
  process.env.NEXT_PUBLIC_SITE_URL ?? "https://kelana-ai-ashy.vercel.app";
const DESCRIPTION =
  "Say where you're going and what you can spend. KelanaAI writes the day-by-day plan: morning, afternoon, and evening.";

export const metadata: Metadata = {
  metadataBase: new URL(SITE_URL),
  title: "KelanaAI travel planner",
  description: DESCRIPTION,
  openGraph: {
    title: "KelanaAI travel planner",
    description: DESCRIPTION,
    url: SITE_URL,
    siteName: "KelanaAI",
    type: "website",
  },
  twitter: {
    card: "summary_large_image",
    title: "KelanaAI travel planner",
    description: DESCRIPTION,
  },
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang="en"
      className={`${newsreader.variable} ${dmSans.variable} h-full antialiased`}
    >
      <body className="flex min-h-full flex-col bg-night font-sans text-paper">
        <AuthProvider>{children}</AuthProvider>

        <footer className="mx-auto mt-auto flex w-full max-w-6xl flex-wrap items-center justify-between gap-3 px-6 py-8 text-xs text-mist">
          <p className="flex items-center gap-2">
            <Logo className="h-3 w-auto shrink-0" />
            © {new Date().getFullYear()} Kelana AI
          </p>
          <Link className="transition hover:text-signal" href="/chat">
            Plan a trip
          </Link>
        </footer>
      </body>
    </html>
  );
}
