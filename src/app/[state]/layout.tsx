import { notFound } from "next/navigation";
import { isHiddenState } from "@/lib/states";

/**
 * Hidden states 404 here, in the route, so the proxy does not have to run
 * on every public page to catch them.
 */
export default async function StateLayout({
  children,
  params,
}: {
  children: React.ReactNode;
  params: Promise<{ state: string }>;
}) {
  const { state } = await params;
  if (isHiddenState(state)) notFound();
  return children;
}
