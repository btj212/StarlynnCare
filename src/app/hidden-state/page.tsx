import { notFound } from "next/navigation";

/**
 * Old hidden-state URLs land here. notFound() renders the branded
 * not-found page and sets the HTTP status to 404.
 */
export default function HiddenStatePage() {
  notFound();
}
