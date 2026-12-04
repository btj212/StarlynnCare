import { notFound } from "next/navigation";

/**
 * Proxy rewrites hidden-state URLs here. notFound() renders the branded
 * not-found page and sets the HTTP status to 404.
 */
export default function HiddenStatePage() {
  notFound();
}
