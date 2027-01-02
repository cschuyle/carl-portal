import assert from "node:assert/strict";
import test from "node:test";

import { guestToken, newNonce } from "../lib/guest-token.js";
import { onRequestGet } from "../functions/go/snooze-news.js";
import { onRequestGet as gnfj } from "../functions/go/gnfj.js";
import { onRequestGet as morsor } from "../functions/go/morsor.js";
import { onRequestGet as brdzai } from "../functions/go/brdzai.js";
import { onRequestGet as brdzaiTerminal } from "../functions/go/brdzai-terminal.js";
import { onRequestGet as rovester } from "../functions/go/rovester.js";

test("token matches the contract's test vector", async () => {
  assert.equal(
    await guestToken("test-secret", 1767225600, "AAAAAAAAAAAAAAAAAAAAAA"),
    "eyJleHAiOjE3NjcyMjU2MDAsIm5vbmNlIjoiQUFBQUFBQUFBQUFBQUFBQUFBQUFBQSJ9"
      + ".ILk6ePKVRHKiAs_XP_8vnyePDyGcDSfNnjRfIFK8CU0",
  );
});

test("nonce is 16 bytes, base64url, unpadded", () => {
  assert.match(newNonce(), /^[A-Za-z0-9_-]{22}$/);
});

test("redirects with a fresh, uncached token", async () => {
  const env = { SNOOZE_NEWS_GUEST_SECRET: "s", SNOOZE_NEWS_URL: "https://snooze.news" };
  const a = await onRequestGet({ env });
  const b = await onRequestGet({ env });
  assert.equal(a.status, 302);
  assert.equal(a.headers.get("Cache-Control"), "no-store");
  assert.match(a.headers.get("Location"), /^https:\/\/snooze\.news\/login\/guest\?t=[\w-]+\.[\w-]+$/);
  assert.notEqual(a.headers.get("Location"), b.headers.get("Location"));
  const exp = JSON.parse(atob(a.headers.get("Location").split("t=")[1].split(".")[0]
    .replace(/-/g, "+").replace(/_/g, "/"))).exp;
  const now = Math.floor(Date.now() / 1000);
  assert.ok(exp > now && exp <= now + 60);
});

test("tolerates whitespace and a trailing slash in the URL", async () => {
  const r = await onRequestGet({ env: { SNOOZE_NEWS_GUEST_SECRET: "s", SNOOZE_NEWS_URL: " https://snooze.news/ " } });
  assert.match(r.headers.get("Location"), /^https:\/\/snooze\.news\/login\/guest\?t=/);
});

test("refuses without configuration", async () => {
  const r = await onRequestGet({ env: {} });
  assert.equal(r.status, 503);
  assert.equal(r.headers.get("Cache-Control"), "no-store");
});

test("gnfj route redirects to its own app", async () => {
  const r = await gnfj({ env: { GNFJ_GUEST_SECRET: "s", GNFJ_URL: "https://gnfj.com" } });
  assert.equal(r.status, 302);
  assert.equal(r.headers.get("Cache-Control"), "no-store");
  assert.match(r.headers.get("Location"), /^https:\/\/gnfj\.com\/login\/guest\?t=[\w-]+\.[\w-]+$/);
  assert.equal((await gnfj({ env: {} })).status, 503);
});

test("morsor route redirects to its demo, with time for it to wake up", async () => {
  const r = await morsor({ env: { MORSOR_GUEST_KEY: "s", MORSOR_URL: " https://morsor-demo.onrender.com/ " } });
  assert.equal(r.status, 302);
  assert.equal(r.headers.get("Cache-Control"), "no-store");
  const location = r.headers.get("Location");
  assert.match(location, /^https:\/\/morsor-demo\.onrender\.com\/login\/guest\?t=[\w-]+\.[\w-]+$/);
  const exp = JSON.parse(atob(location.split("t=")[1].split(".")[0].replace(/-/g, "+").replace(/_/g, "/"))).exp;
  const now = Math.floor(Date.now() / 1000);
  assert.ok(exp > now + 60 && exp <= now + 300);
  assert.equal((await morsor({ env: {} })).status, 503);
});

test("brdzai route redirects to its demo with a link signed by morsor's guest key", async () => {
  const r = await brdzai({ env: { MORSOR_GUEST_KEY: "s", BRDZAI_URL: " https://brdzai-demo.onrender.com/ " } });
  assert.equal(r.status, 302);
  assert.equal(r.headers.get("Cache-Control"), "no-store");
  const location = r.headers.get("Location");
  assert.match(location, /^https:\/\/brdzai-demo\.onrender\.com\/login\/guest\?t=[\w-]+\.[\w-]+$/);
  const exp = JSON.parse(atob(location.split("t=")[1].split(".")[0].replace(/-/g, "+").replace(/_/g, "/"))).exp;
  const now = Math.floor(Date.now() / 1000);
  assert.ok(exp > now + 60 && exp <= now + 300);
  assert.equal((await brdzai({ env: { MORSOR_GUEST_KEY: "s" } })).status, 503);
  assert.equal((await brdzai({ env: { BRDZAI_URL: "https://x" } })).status, 503);
});

test("brdzai terminal route redirects to its browser terminal with a link signed by morsor's guest key", async () => {
  const r = await brdzaiTerminal({ env: { MORSOR_GUEST_KEY: "s", BRDZAI_TERMINAL_URL: " https://brdzai-term-demo.carlschuyler.com/ " } });
  assert.equal(r.status, 302);
  assert.equal(r.headers.get("Cache-Control"), "no-store");
  const location = r.headers.get("Location");
  assert.match(location, /^https:\/\/brdzai-term-demo\.carlschuyler\.com\/\?arg=[\w-]+\.[\w-]+$/);
  const exp = JSON.parse(atob(location.split("arg=")[1].split(".")[0].replace(/-/g, "+").replace(/_/g, "/"))).exp;
  const now = Math.floor(Date.now() / 1000);
  assert.ok(exp > now + 60 && exp <= now + 300);
  assert.equal((await brdzaiTerminal({ env: { MORSOR_GUEST_KEY: "s" } })).status, 503);
  assert.equal((await brdzaiTerminal({ env: { BRDZAI_TERMINAL_URL: "https://x" } })).status, 503);
});

test("rovester route redirects to its demo with a link signed by the suite's key", async () => {
  const r = await rovester({ env: { MORSOR_GUEST_KEY: "s", ROVESTER_URL: " https://rovester-demo.onrender.com/ " } });
  assert.equal(r.status, 302);
  assert.equal(r.headers.get("Cache-Control"), "no-store");
  const location = r.headers.get("Location");
  assert.match(location, /^https:\/\/rovester-demo\.onrender\.com\/login\/guest\?t=[\w-]+\.[\w-]+$/);
  const exp = JSON.parse(atob(location.split("t=")[1].split(".")[0].replace(/-/g, "+").replace(/_/g, "/"))).exp;
  const now = Math.floor(Date.now() / 1000);
  assert.ok(exp > now + 60 && exp <= now + 300);
  assert.equal((await rovester({ env: { MORSOR_GUEST_KEY: "s" } })).status, 503);
  assert.equal((await rovester({ env: { ROVESTER_URL: "https://x" } })).status, 503);
});
