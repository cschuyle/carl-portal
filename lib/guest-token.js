// Short-lived signed guest token for Snooooze. Contract (shared with Snooooze, must match exactly):
//   payload = base64url(JSON {"exp": <unix s>, "nonce": "<16 random bytes, base64url>"}), unpadded
//   sig     = base64url(HMAC-SHA256(key = UTF-8 bytes of secret, data = ASCII bytes of payload)), unpadded
//   token   = payload + "." + sig
// Web Crypto only, so it runs on Cloudflare and in Node alike.

const enc = new TextEncoder();

export const b64url = (bytes) =>
  btoa(String.fromCharCode(...new Uint8Array(bytes)))
    .replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");

export const newNonce = () => b64url(crypto.getRandomValues(new Uint8Array(16)));

export async function guestToken(secret, exp, nonce) {
  const payload = b64url(enc.encode(JSON.stringify({ exp, nonce })));
  const key = await crypto.subtle.importKey("raw", enc.encode(secret),
    { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const sig = b64url(await crypto.subtle.sign("HMAC", key, enc.encode(payload)));
  return `${payload}.${sig}`;
}
