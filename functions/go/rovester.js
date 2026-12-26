// GET /go/rovester: redirect into the Rovester demo with a fresh signed token; each visitor gets a
// copy of the demo's data of their own. Needs env vars MORSOR_GUEST_KEY (encrypted; one key for the
// demo suite) and ROVESTER_URL (no trailing slash).
import { guestToken, newNonce } from "../../lib/guest-token.js";

// As for morsor: the demo runs on a free plan that sleeps when idle, and the token is checked only
// once it has woken up. Each token still works once.
const TTL_SECONDS = 300;

export async function onRequestGet({ env }) {
  // Tolerate stray whitespace or a trailing slash pasted into the dashboard.
  const base = (env.ROVESTER_URL || "").trim().replace(/\/+$/, "");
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
