import { ImageResponse } from "next/og";

export const alt = "KelanaAI travel planner";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

export default function Image() {
  return new ImageResponse(
    (
      <div
        style={{
          width: "100%",
          height: "100%",
          display: "flex",
          flexDirection: "column",
          justifyContent: "center",
          padding: 96,
          background: "#151515",
          color: "#f7f2e6",
          fontFamily: "sans-serif",
        }}
      >
        <svg width="240" height="96" viewBox="164 210 424 170">
          <path
            d="M187 267 L503 233 C545 229 565 250 565 281 C565 314 543 334 508 338 L293 356"
            fill="none"
            stroke="#f7f2e6"
            strokeWidth="42"
            strokeLinecap="round"
          />
        </svg>
        <div
          style={{
            display: "flex",
            marginTop: 40,
            fontSize: 100,
            fontWeight: 800,
            letterSpacing: "-0.03em",
          }}
        >
          Kelana AI
        </div>
        <div
          style={{
            marginTop: 24,
            fontSize: 36,
            color: "#8fa6c4",
            maxWidth: 880,
            lineHeight: 1.4,
          }}
        >
          Say where you&apos;re going and what you can spend. Get a day-by-day
          plan: morning, afternoon, evening.
        </div>
      </div>
    ),
    size,
  );
}
