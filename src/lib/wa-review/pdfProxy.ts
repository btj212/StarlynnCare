const PREFIX = "/dshs/adsaapps/lookup/RCSForms/";

/**
 * The review proxy fetches only DSHS forms PDFs on fortress.wa.gov.
 * The working Anchor of Hope file (64892 - ec.pdf) sits under that prefix.
 */
export function fortressPdfAllowed(raw: string): boolean {
  let url: URL;
  try {
    url = new URL(raw);
  } catch {
    return false;
  }
  if (url.protocol !== "https:") return false;
  if (url.username || url.password) return false;
  if (url.hostname !== "fortress.wa.gov") return false;
  if (url.port) return false;
  const path = decodeURIComponent(url.pathname);
  if (!path.startsWith(PREFIX)) return false;
  if (path.includes("..")) return false;
  if (!path.toLowerCase().endsWith(".pdf")) return false;
  return true;
}

export function pdfBytes(bytes: Uint8Array): boolean {
  return (
    bytes.length >= 4 &&
    bytes[0] === 0x25 &&
    bytes[1] === 0x50 &&
    bytes[2] === 0x44 &&
    bytes[3] === 0x46
  );
}
