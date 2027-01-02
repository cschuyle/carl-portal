// GET /go/brdzai-terminal: redirect into the brdzai terminal demo (a browser terminal running the brdzai
// terminal client) as a guest with a fresh signed token. Needs env vars MORSOR_GUEST_KEY (encrypted) and
// BRDZAI_TERMINAL_URL (no trailing slash). As for the web app, the link is signed with morsor's guest key:
// the terminal client trades it with the brdzai demo, which signs guests in through the morsor demo.
import { guestToken, newNonce } from "../../lib/guest-token.js";

// As for brdzai: the demos it signs in through may be waking up. Each token still works once.
const TTL_SECONDS = 300;

export async function onRequestGet({ env }) {
  // Tolerate stray whitespace or a trailing slash pasted into the dashboard.
  const base = (env.BRDZAI_TERMINAL_URL || "").trim().replace(/\/+$/, "");
  if (!env.MORSOR_GUEST_KEY || !base) {
    return new Response("Guest access isn't available right now.", {
      status: 503, headers: { "Cache-Control": "no-store", "Content-Type": "text/plain; charset=utf-8" },
    });
  }
  const exp = Math.floor(Date.now() / 1000) + TTL_SECONDS;
  const token = await guestToken(env.MORSOR_GUEST_KEY, exp, newNonce());
  // The browser terminal passes ?arg= to the session it starts as its one argument.
  return new Response(null, {
    status: 302,
    headers: { Location: `${base}/?arg=${token}`, "Cache-Control": "no-store" },
  });
}
