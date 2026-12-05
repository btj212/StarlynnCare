import { notFound } from "next/navigation";
import { isHiddenState } from "@/lib/states";

/**
 * Texas articles are real files, so they do not pass through [state].
 * The same hidden-state switch 404s them. Removing "TX" from
 * HIDDEN_STATE_CODES publishes these pages again.
 */
export default function TexasArticleLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  if (isHiddenState("TX")) notFound();
  return children;
}
