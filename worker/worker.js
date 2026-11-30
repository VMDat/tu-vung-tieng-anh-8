// Cloudflare Worker cho trang “Từ vựng Tiếng Anh 8”.
//  • Đăng nhập Google (OAuth, chỉ xin quyền openid + email) để đồng bộ tiến độ giữa các thiết bị.
//  • Lưu tiến độ vào KV, mã hoá AES-GCM bằng khoá bí mật của Worker. Không lưu email, chỉ lưu mã băm tài khoản.
//  • (Tuỳ chọn, sau này) chấm phát âm bằng Azure: âm thanh chỉ đi qua bộ nhớ, không lưu.
//
// Cài đặt trong Cloudflare (Settings → Variables and Secrets / Bindings):
//   ALLOWED_ORIGIN       biến   https://vmdat.github.io
//   ALLOWED_EMAILS       biến   gmail của bé (và phụ huynh), cách nhau bằng dấu phẩy. Để trống = không ai đăng nhập được.
//   GOOGLE_CLIENT_ID     biến   lấy từ Google Cloud Console
//   GOOGLE_CLIENT_SECRET secret lấy từ Google Cloud Console
//   SESSION_SECRET       (tuỳ chọn) nếu không đặt, Worker tự tạo một khoá ngẫu nhiên và giữ trong KV (khoá "cfg:secret").
//                        ĐỪNG đổi/xoá khoá này sau khi đã dùng: mất khoá là mất dữ liệu cloud.
//   SYNC                 KV namespace binding
//   (sau này) AZURE_KEY secret, AZURE_REGION biến, RATE KV binding, DAILY_LIMIT biến
const GOOGLE_AUTH = "https://accounts.google.com/o/oauth2/v2/auth";
const GOOGLE_TOKEN = "https://oauth2.googleapis.com/token";
const SESSION_DAYS = 180;
const MAX_BYTES = 400000;           // ~12 giây WAV 16 kHz 16 bit
const MAX_TEXT = 60;
const MAX_PROGRESS = 100000;

const te = new TextEncoder(), td = new TextDecoder();
const b64u = u8 => { let s = ""; for (let i = 0; i < u8.length; i++) s += String.fromCharCode(u8[i]); return btoa(s).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, ""); };
const unb64u = s => Uint8Array.from(atob(s.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((s.length + 3) % 4)), c => c.charCodeAt(0));
const sha = async t => new Uint8Array(await crypto.subtle.digest("SHA-256", te.encode(t)));
const hex = u8 => [...u8].map(b => b.toString(16).padStart(2, "0")).join("");
const hkey = env => crypto.subtle.importKey("raw", te.encode(env.SESSION_SECRET), { name: "HMAC", hash: "SHA-256" }, false, ["sign", "verify"]);
const mkTok = async (env, o) => { const p = b64u(te.encode(JSON.stringify(o))); return p + "." + b64u(new Uint8Array(await crypto.subtle.sign("HMAC", await hkey(env), te.encode(p)))); };
const rdTok = async (env, t, kind) => {
  try {
    const [p, s, x] = String(t || "").split(".");
    if (!p || !s || x !== undefined) return null;
    if (!(await crypto.subtle.verify("HMAC", await hkey(env), unb64u(s), te.encode(p)))) return null;
    const o = JSON.parse(td.decode(unb64u(p)));
    return o && o.k === kind && o.x > Date.now() ? o : null;
  } catch (e) { return null; }
};
const atKey = async (env, uid) => crypto.subtle.importKey("raw", await sha("ta8-at:" + env.SESSION_SECRET + ":" + uid), "AES-GCM", false, ["encrypt", "decrypt"]);
const seal = async (env, uid, obj) => { const iv = crypto.getRandomValues(new Uint8Array(12)); const ct = new Uint8Array(await crypto.subtle.encrypt({ name: "AES-GCM", iv }, await atKey(env, uid), te.encode(JSON.stringify(obj)))); return JSON.stringify({ v: 1, iv: b64u(iv), ct: b64u(ct) }); };
const unseal = async (env, uid, s) => { const o = JSON.parse(s); return JSON.parse(td.decode(await crypto.subtle.decrypt({ name: "AES-GCM", iv: unb64u(o.iv) }, await atKey(env, uid), unb64u(o.ct)))); };
const okGoogle = env => !!(env.GOOGLE_CLIENT_ID && env.GOOGLE_CLIENT_SECRET && env.SESSION_SECRET && String(env.SESSION_SECRET).length >= 32 && env.SYNC && env.ALLOWED_ORIGIN);

/*MERGE-BEGIN (bản giống hệt nằm trong index.html và worker/worker.js; sửa ở đây rồi chạy tests/build.py)*/
const canon=v=>Array.isArray(v)?"["+v.map(canon).join(",")+"]":v&&typeof v==="object"?"{"+Object.keys(v).sort().map(k=>JSON.stringify(k)+":"+canon(v[k])).join(",")+"}":JSON.stringify(v);
/* Gộp 2 bản tiến độ: mỗi từ lấy thay đổi mới nhất (theo dấu thời gian từng từ), điểm nói lấy cao nhất,
   ngày học cộng dồn; mọi thứ cũ hơn lần “Xoá tiến độ” (rz) bị bỏ. Cài đặt (unit, tab…) lấy từ bản mới hơn. */
const mergeP=(a,b)=>{
  if(!b||typeof b!=="object")return a||null;if(!a||typeof a!=="object")return b;
  const ta=+a.t||0,tb=+b.t||0,n=tb>ta?b:a,o=n===a?b:a;
  const ra=+a.rz||0,rb=+b.rz||0,rz=Math.max(ra,rb),rzd=String((ra>=rb?a.rzd:b.rzd)||"");
  const ob=x=>x&&typeof x==="object"&&!Array.isArray(x)?x:{};
  const st=(P,k)=>{const v=ob(P.ts)[k];return typeof v==="number"?v:(+P.t||0)};
  const live=P=>(+P.t||0)>=rz;
  const M={},sp={},ts={};
  const aM=ob(a.M),bM=ob(b.M);
  for(const k of new Set([...Object.keys(aM),...Object.keys(bM)])){
    const xa=k in aM?st(a,"M:"+k):-1,xb=k in bM?st(b,"M:"+k):-1;
    const useB=xb>xa||(xb===xa&&bM[k]>aM[k]),x=useB?xb:xa;
    if(x<rz)continue;
    M[k]=useB?bM[k]:aM[k];ts["M:"+k]=x;
  }
  const aS=ob(a.sp),bS=ob(b.sp);
  for(const k of new Set([...Object.keys(aS),...Object.keys(bS)])){
    let v=null,x=-1;
    for(const [P,S] of [[a,aS],[b,bS]]){
      if(typeof S[k]!=="number")continue;
      const y=st(P,"S:"+k);if(y<rz)continue;
      if(v==null||S[k]>v||(S[k]===v&&y>x)){v=S[k];x=y}
    }
    if(v!=null){sp[k]=v;ts["S:"+k]=x}
  }
  const arr=x=>Array.isArray(x)?x:[];
  const days=[...new Set([...(live(a)?arr(a.days):[]),...(live(b)?arr(b.days):[])])].filter(d=>typeof d==="string"&&(!rzd||d>=rzd)).sort().slice(-400);
  const tests=[],seen=new Set();
  for(const P of [n,o])if(live(P))for(const t of arr(P.tests)){if(!t||typeof t.sc!=="number")continue;const q=canon(t);if(seen.has(q))continue;seen.add(q);tests.push(t)}
  tests.sort((x,y)=>String(y.d||"")<String(x.d||"")?-1:String(y.d||"")>String(x.d||"")?1:0);
  const mt={};
  for(const P of [a,b])if(live(P))for(const [k,v] of Object.entries(ob(P.mt)))if(typeof v==="number"&&(mt[k]==null||v<mt[k]))mt[k]=v;
  /* lịch ôn (thẻ FSRS) của từng từ: lấy bản có lần ôn gần nhất (vị trí 4 = thời điểm ôn) */
  const aC=ob(a.C),bC=ob(b.C),C={},okC=v=>Array.isArray(v)&&typeof v[4]==="number";
  for(const k of new Set([...Object.keys(aC),...Object.keys(bC)])){
    const x=okC(aC[k])?aC[k]:null,y=okC(bC[k])?bC[k]:null;
    const c=x&&y?(y[4]>x[4]||(y[4]===x[4]&&(y[6]|0)>(x[6]|0))?y:x):(x||y);
    if(c&&c[4]>=rz)C[k]=c;
  }
  return {...n,v:3,t:Math.max(ta,tb),rz,rzd,M,sp,ts,days,tests:tests.slice(0,20),mt,C};
};
/*MERGE-END*/

let SECRET_CACHE = "";
const withSecret = async env => {
  if (env.SESSION_SECRET || !env.SYNC) return env;
  if (!SECRET_CACHE) {
    let s = await env.SYNC.get("cfg:secret");
    if (!s) { s = b64u(crypto.getRandomValues(new Uint8Array(48))); await env.SYNC.put("cfg:secret", s); }
    SECRET_CACHE = s;
  }
  return { ...env, SESSION_SECRET: SECRET_CACHE };
};

export default {
  async fetch(req, env0) {
    const env = await withSecret(env0);
    const url = new URL(req.url);
    const path = url.pathname;
    const nostore = { "Cache-Control": "no-store", "Referrer-Policy": "no-referrer" };

    // ---------- Đăng nhập Google: trang chuyển hẳn sang đây (không phải fetch) ----------
    if (path === "/auth/start" || path === "/auth/callback") {
      const back = (ret, frag) => new Response(null, { status: 302, headers: { ...nostore, Location: env.ALLOWED_ORIGIN + ret + "#" + frag, "Set-Cookie": "ta8n=; Path=/auth; Max-Age=0; HttpOnly; Secure; SameSite=Lax" } });
      let ret = url.searchParams.get("ret") || "/";
      if (!/^\/[A-Za-z0-9\-._~\/]{0,200}$/.test(ret)) ret = "/";
      if (!env.ALLOWED_ORIGIN) return new Response("Chưa cài ALLOWED_ORIGIN", { status: 500, headers: nostore });
      if (!okGoogle(env)) return back(ret, "gerr=config");
      const redirect_uri = url.origin + "/auth/callback";
      if (path === "/auth/start") {
        const nonce = b64u(crypto.getRandomValues(new Uint8Array(18)));
        const state = await mkTok(env, { k: "st", n: nonce, r: ret, x: Date.now() + 600000 });
        const q = new URLSearchParams({ client_id: env.GOOGLE_CLIENT_ID, redirect_uri, response_type: "code", scope: "openid email", state, nonce, prompt: "select_account" });
        return new Response(null, { status: 302, headers: { ...nostore, Location: (env.GOOGLE_AUTH_URL || GOOGLE_AUTH) + "?" + q, "Set-Cookie": `ta8n=${nonce}; Path=/auth; Max-Age=600; HttpOnly; Secure; SameSite=Lax` } });
      }
      const st = await rdTok(env, url.searchParams.get("state"), "st");
      const ck = (req.headers.get("Cookie") || "").match(/(?:^|;\s*)ta8n=([A-Za-z0-9_-]+)/);
      if (!st || !ck || ck[1] !== st.n) return back(st ? st.r : "/", "gerr=state");
      if (url.searchParams.get("error") || !url.searchParams.get("code")) return back(st.r, "gerr=cancel");
      let p;
      try {
        const tr = await fetch(env.GOOGLE_TOKEN_URL || GOOGLE_TOKEN, { method: "POST", headers: { "Content-Type": "application/x-www-form-urlencoded" },
          body: new URLSearchParams({ code: url.searchParams.get("code"), client_id: env.GOOGLE_CLIENT_ID, client_secret: env.GOOGLE_CLIENT_SECRET, redirect_uri, grant_type: "authorization_code" }) });
        if (!tr.ok) return back(st.r, "gerr=google");
        const tj = await tr.json();
        // id_token nhận trực tiếp từ Google qua HTTPS nên không cần kiểm chữ ký (OpenID Connect Core 3.1.3.7); vẫn kiểm các trường.
        p = JSON.parse(td.decode(unb64u(String(tj.id_token || "").split(".")[1] || "")));
      } catch (e) { return back(st.r, "gerr=google"); }
      const iss = p && (p.iss === "https://accounts.google.com" || p.iss === "accounts.google.com");
      if (!iss || p.aud !== env.GOOGLE_CLIENT_ID || !(p.exp * 1000 > Date.now()) || p.nonce !== st.n || !p.sub || p.email_verified !== true) return back(st.r, "gerr=google");
      const email = String(p.email || "").toLowerCase();
      const allow = String(env.ALLOWED_EMAILS || "").toLowerCase().split(",").map(s => s.trim()).filter(Boolean);
      if (!allow.includes(email)) return back(st.r, "gerr=notallowed");
      const uid = hex(await sha("ta8-uid:" + p.sub));
      const tok = await mkTok(env, { k: "s", u: uid, x: Date.now() + SESSION_DAYS * 864e5 });
      return back(st.r, "gst=" + tok + "&gem=" + encodeURIComponent(email));
    }

    // ---------- Các lệnh gọi từ trang (fetch): chỉ nhận từ trang của mình ----------
    const origin = req.headers.get("Origin") || "";
    const ok = !!env.ALLOWED_ORIGIN && origin === env.ALLOWED_ORIGIN;
    const cors = {
      ...nostore,
      "Access-Control-Allow-Origin": ok ? origin : "null",
      "Access-Control-Allow-Methods": "GET, PUT, POST, DELETE, OPTIONS",
      "Access-Control-Allow-Headers": "Content-Type, Authorization",
      "Access-Control-Max-Age": "86400",
      "Vary": "Origin",
    };
    const json = (o, s = 200) => new Response(JSON.stringify(o), { status: s, headers: { ...cors, "Content-Type": "application/json" } });
    if (req.method === "OPTIONS") return new Response(null, { status: ok ? 204 : 403, headers: cors });
    if (!ok) return json({ error: "origin" }, 403);

    // ---------- Tiến độ của tài khoản đang đăng nhập ----------
    if (path === "/me/progress") {
      if (!okGoogle(env)) return json({ error: "config" }, 501);
      const a = req.headers.get("Authorization") || "";
      const s = await rdTok(env, a.startsWith("Bearer ") ? a.slice(7) : "", "s");
      if (!s || !/^[0-9a-f]{64}$/.test(s.u)) return json({ error: "auth" }, 401);
      const key = "g:" + s.u;
      const read = async () => { const v = await env.SYNC.get(key); if (!v) return null; try { return await unseal(env, s.u, v); } catch (e) { return null; } };
      if (req.method === "GET") { const d = await read(); return d ? json(d) : json({ error: "none" }, 404); }
      if (req.method === "DELETE") { await env.SYNC.delete(key); return json({ ok: true }); }
      if (req.method === "PUT") {
        const body = await req.text();
        if (body.length < 10 || body.length > MAX_PROGRESS) return json({ error: "size" }, 413);
        let inc; try { inc = JSON.parse(body); } catch (e) { return json({ error: "format" }, 400); }
        if (!inc || typeof inc !== "object" || Array.isArray(inc) || inc.v !== 3) return json({ error: "format" }, 400);
        const cur = await read();
        const m = mergeP(cur, inc);
        if (!cur || canon(m) !== canon(cur)) {
          try { await env.SYNC.put(key, await seal(env, s.u, m), { expirationTtl: 60 * 60 * 24 * 400 }); }
          catch (e) { return json({ error: "store" }, 503); }
        }
        return json(m);
      }
      return json({ error: "method" }, 405);
    }

    // ---------- Chấm phát âm bằng Azure (tuỳ chọn) ----------
    if (path === "/assess") {
      if (req.method !== "POST") return json({ error: "method" }, 405);
      if (!env.AZURE_KEY || !env.AZURE_REGION) return json({ error: "noazure" }, 501);
      const text = (url.searchParams.get("text") || "").trim();
      if (!text || text.length > MAX_TEXT || !/^[A-Za-z' .,\-()]+$/.test(text)) return json({ error: "text" }, 400);
      const audio = await req.arrayBuffer();
      if (audio.byteLength < 2000 || audio.byteLength > MAX_BYTES) return json({ error: "size" }, 413);
      if (env.RATE) {
        const k = "n:" + new Date().toISOString().slice(0, 10);
        const n = parseInt((await env.RATE.get(k)) || "0", 10);
        if (n >= parseInt(env.DAILY_LIMIT || "1500", 10)) return json({ error: "limit" }, 429);
        await env.RATE.put(k, String(n + 1), { expirationTtl: 172800 });
      }
      const cfg = { ReferenceText: text, GradingSystem: "HundredMark", Granularity: "Phoneme", Dimension: "Comprehensive", EnableMiscue: true, PhonemeAlphabet: "IPA" };
      const api = `https://${env.AZURE_REGION}.stt.speech.microsoft.com/speech/recognition/conversation/cognitiveservices/v1?language=en-US&format=detailed`;
      let r;
      try {
        r = await fetch(api, { method: "POST", body: audio, headers: { "Ocp-Apim-Subscription-Key": env.AZURE_KEY, "Content-Type": "audio/wav; codecs=audio/pcm; samplerate=16000", "Pronunciation-Assessment": btoa(JSON.stringify(cfg)), "Accept": "application/json" } });
      } catch (e) { return json({ error: "upstream" }, 502); }
      if (!r.ok) return json({ error: "azure", status: r.status }, 502);
      return json(await r.json());
    }

    return json({ error: "notfound" }, 404);
  },
};
