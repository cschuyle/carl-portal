// GET /go/morsor: redirect into the morsor demo as a guest with a fresh signed token.
// Needs env vars MORSOR_GUEST_KEY (encrypted) and MORSOR_URL (no trailing slash).
import { guestToken, newNonce } from "../../lib/guest-token.js";

// Longer than the other apps' 60 seconds: the demo runs on a free plan that sleeps when idle, and the
// token is checked only once it has woken up. Each token still works once.
const TTL_SECONDS = 300;

export async function onRequestGet({ env }) {
  // Tolerate stray whitespace or a trailing slash pasted into the dashboard.
  const base = (env.MORSOR_URL || "").trim().replace(/\/+$/, "");
  if (!env.MORSOR_GUEST_KEY || !base) {
    return new Response("Guest access isn't available right now.", {
      status: 503, headers: { "Cache-Control": "no-store", "Content-Type": "text/plain; charset=utf-8" },
    });
  }
  const exp = Math.floor(Date.now() / 1000) + TTL_SECONDS;
  const token = await guestToken(env.MORSOR_GUEST_KEY, exp, newNonce());
  return new Response(null, {
    status: 302,
    headers: { Location: `${base}/login/guest?t=${token}`, "Cache-Control": "no-store" },
  });
}
