// GET /go/gnfj: redirect into gnfj as a guest with a fresh 60-second signed token.
// Needs env vars GNFJ_GUEST_SECRET (encrypted) and GNFJ_URL (no trailing slash).
import { guestToken, newNonce } from "../../lib/guest-token.js";

const TTL_SECONDS = 60;

export async function onRequestGet({ env }) {
  // Tolerate stray whitespace or a trailing slash pasted into the dashboard.
  const base = (env.GNFJ_URL || "").trim().replace(/\/+$/, "");
  if (!env.GNFJ_GUEST_SECRET || !base) {
    return new Response("Guest access isn't available right now.", {
      status: 503, headers: { "Cache-Control": "no-store", "Content-Type": "text/plain; charset=utf-8" },
    });
  }
  const exp = Math.floor(Date.now() / 1000) + TTL_SECONDS;
  const token = await guestToken(env.GNFJ_GUEST_SECRET, exp, newNonce());
  return new Response(null, {
    status: 302,
    headers: { Location: `${base}/login/guest?t=${token}`, "Cache-Control": "no-store" },
  });
}
