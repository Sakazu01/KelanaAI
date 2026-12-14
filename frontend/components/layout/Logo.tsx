/** KelanaAI route mark: one bending line. Takes the surrounding text colour. */
export default function Logo({ className = "h-4 w-auto" }: { className?: string }) {
  return (
    <svg viewBox="164 210 424 170" className={className} aria-hidden="true">
      <path
        d="M187 267 L503 233 C545 229 565 250 565 281 C565 314 543 334 508 338 L293 356"
        fill="none"
        stroke="currentColor"
        strokeWidth="42"
        strokeLinecap="round"
      />
    </svg>
  );
}
