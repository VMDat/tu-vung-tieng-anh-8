// Môi trường giả để kiểm thử: chạy Worker thật trên máy (cổng 8790) + "Google giả" (cổng 8791).
// node tests/fake_env.mjs
import w from "../worker/worker.js";
import http from "node:http";
const kv = new Map();
let googleUser = { sub: "1001", email: "be@gmail.com" }, googleCancel = false;
const env = {
  ALLOWED_ORIGIN: "http://localhost:8766", ALLOWED_EMAILS: "be@gmail.com, Ba@Gmail.com",
  GOOGLE_CLIENT_ID: "cid.apps.googleusercontent.com", GOOGLE_CLIENT_SECRET: "gsecret",
  SESSION_SECRET: "test-secret-0123456789-abcdefghijklmnop", SYNC: { get: async k => kv.get(k) ?? null, put: async (k, v) => { kv.set(k, v); }, delete: async k => { kv.delete(k); } },
  GOOGLE_AUTH_URL: "http://localhost:8791/auth", GOOGLE_TOKEN_URL: "http://localhost:8791/token",
};
const codes = new Map();
const b64u = s => Buffer.from(s).toString("base64url");
http.createServer(async (rq, rs) => {
  const u = new URL(rq.url, "http://localhost:8791");
  if (u.pathname === "/__as") { googleUser = { sub: u.searchParams.get("sub"), email: u.searchParams.get("email") }; googleCancel = u.searchParams.get("cancel") === "1"; rs.end("ok"); return; }
  if (u.pathname === "/auth") {
    const ru = u.searchParams.get("redirect_uri"), st = u.searchParams.get("state");
    if (u.searchParams.get("client_id") !== env.GOOGLE_CLIENT_ID || u.searchParams.get("scope") !== "openid email") { rs.writeHead(400); rs.end("bad"); return; }
    if (googleCancel) { rs.writeHead(302, { Location: ru + "?error=access_denied&state=" + encodeURIComponent(st) }); rs.end(); return; }
    const code = "c" + Math.random().toString(36).slice(2);
    codes.set(code, { ...googleUser, nonce: u.searchParams.get("nonce"), ru });
    rs.writeHead(302, { Location: ru + "?code=" + code + "&state=" + encodeURIComponent(st) }); rs.end(); return;
  }
  if (u.pathname === "/token" && rq.method === "POST") {
    let b = ""; for await (const c of rq) b += c; const q = new URLSearchParams(b); const c = codes.get(q.get("code")); codes.delete(q.get("code"));
    if (!c || q.get("client_secret") !== env.GOOGLE_CLIENT_SECRET || q.get("redirect_uri") !== c.ru) { rs.writeHead(400); rs.end("{}"); return; }
    const p = { iss: "https://accounts.google.com", aud: env.GOOGLE_CLIENT_ID, sub: c.sub, email: c.email, email_verified: true, nonce: c.nonce, exp: Math.floor(Date.now() / 1000) + 3600 };
    rs.writeHead(200, { "Content-Type": "application/json" }); rs.end(JSON.stringify({ id_token: b64u('{"alg":"RS256"}') + "." + b64u(JSON.stringify(p)) + ".sig" })); return;
  }
  rs.writeHead(404); rs.end();
}).listen(8791);
http.createServer(async (rq, rs) => {
  if (rq.url === "/__dump") { rs.end(JSON.stringify([...kv.entries()])); return; }
  if (rq.url === "/__clear") { kv.clear(); rs.end("ok"); return; }
  const chunks = []; for await (const c of rq) chunks.push(c);
  const init = { method: rq.method, headers: rq.headers, redirect: "manual" }; if (!["GET", "HEAD"].includes(rq.method)) init.body = Buffer.concat(chunks);
  const r = await w.fetch(new Request("http://localhost:8790" + rq.url, init), env);
  rs.writeHead(r.status, Object.fromEntries(r.headers)); rs.end(Buffer.from(await r.arrayBuffer()));
}).listen(8790);
console.log("ready");
