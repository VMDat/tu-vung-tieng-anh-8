// Cloudflare Worker: nhận âm thanh WAV từ trang, chuyển cho Azure chấm phát âm, trả kết quả.
// Khoá Azure chỉ nằm ở đây (Secret). Âm thanh chỉ đi qua bộ nhớ, không lưu, không ghi log nội dung.
// Cần: Secret AZURE_KEY, biến AZURE_REGION (vd southeastasia), biến ALLOWED_ORIGIN (vd https://vmdat.github.io)
// Tuỳ chọn: KV namespace gắn tên RATE để giới hạn số lần chấm mỗi ngày (DAILY_LIMIT, mặc định 1500).
const MAX_BYTES = 400000;           // ~12 giây WAV 16 kHz 16 bit
const MAX_TEXT = 60;

export default {
  async fetch(req, env) {
    const origin = req.headers.get("Origin") || "";
    const ok = origin === env.ALLOWED_ORIGIN;
    const cors = {
      "Access-Control-Allow-Origin": ok ? origin : "null",
      "Access-Control-Allow-Methods": "POST, OPTIONS",
      "Access-Control-Allow-Headers": "Content-Type",
      "Access-Control-Max-Age": "86400",
      "Cache-Control": "no-store",
      "Vary": "Origin",
    };
    const json = (o, s = 200) => new Response(JSON.stringify(o), { status: s, headers: { ...cors, "Content-Type": "application/json" } });

    if (req.method === "OPTIONS") return new Response(null, { status: ok ? 204 : 403, headers: cors });
    if (!ok) return json({ error: "origin" }, 403);
    if (req.method !== "POST") return json({ error: "method" }, 405);

    const url = new URL(req.url);
    const text = (url.searchParams.get("text") || "").trim();
    if (!text || text.length > MAX_TEXT || !/^[A-Za-z' .,\-]+$/.test(text)) return json({ error: "text" }, 400);

    const audio = await req.arrayBuffer();
    if (audio.byteLength < 2000 || audio.byteLength > MAX_BYTES) return json({ error: "size" }, 413);

    if (env.RATE) {
      const day = new Date().toISOString().slice(0, 10);
      const key = "n:" + day;
      const n = parseInt((await env.RATE.get(key)) || "0", 10);
      if (n >= parseInt(env.DAILY_LIMIT || "1500", 10)) return json({ error: "limit" }, 429);
      await env.RATE.put(key, String(n + 1), { expirationTtl: 172800 });
    }

    const cfg = { ReferenceText: text, GradingSystem: "HundredMark", Granularity: "Phoneme", Dimension: "Comprehensive", EnableMiscue: true, PhonemeAlphabet: "IPA" };
    const hdr = btoa(JSON.stringify(cfg));
    const api = `https://${env.AZURE_REGION}.stt.speech.microsoft.com/speech/recognition/conversation/cognitiveservices/v1?language=en-US&format=detailed`;
    let r;
    try {
      r = await fetch(api, {
        method: "POST",
        headers: {
          "Ocp-Apim-Subscription-Key": env.AZURE_KEY,
          "Content-Type": "audio/wav; codecs=audio/pcm; samplerate=16000",
          "Pronunciation-Assessment": hdr,
          "Accept": "application/json",
        },
        body: audio,
      });
    } catch (e) { return json({ error: "upstream" }, 502); }
    if (!r.ok) return json({ error: "azure", status: r.status }, 502);
    const d = await r.json();
    return json(d);
  },
};
