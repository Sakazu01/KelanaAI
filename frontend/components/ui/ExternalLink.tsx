import type { ComponentProps } from "react";

/** A link that opens in a new tab without handing that tab a way back to this one. */
export default function ExternalLink(props: ComponentProps<"a">) {
  return <a target="_blank" rel="noopener noreferrer" {...props} />;
}
