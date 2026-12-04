import os, io, zlib, struct, requests
from flask import Flask, request, jsonify, render_template_string, Response, send_file
from dotenv import load_dotenv
from gtts import gTTS

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")
WEB3FORMS_KEY = os.getenv("WEB3FORMS_KEY")
app = Flask(__name__)

PERSONAS = {
    "general": "You are DL. X, a witty, smart, and helpful personal AI assistant. Use clear formatting, bullet points, and code blocks when helpful.",
    "tutor": "You are DL. X in Study Tutor mode. Break complex topics down step-by-step with simple examples and quick self-check questions.",
    "coder": "You are DL. X in Pro Coder mode. Give clean, production-ready code and concise practical explanations.",
    "pidgin": "You are DL. X in Naija Pidgin mode. Reply in natural, friendly, sharp Nigerian Pidgin English while giving accurate answers."
}

GEMINI_URL = "https://googleapis.com"

HTML_PAGE = """<!DOCTYPE html>
<html>
<head>
  <meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1">
  <meta name="theme-color" content="#131314">
  <link rel="manifest" href="/manifest.json">
  <link rel="icon" href="/icon-192.png" type="image/png">
  <title>DL. X</title>
  <script src="https://jsdelivr.net"></script>
  <style>
    * { box-sizing: border-box; }
    body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #131314; color: #e3e3e3; margin: 0; display: flex; flex-direction: column; height: 100vh; overflow: hidden; }
    header { display: flex; justify-content: space-between; align-items: center; padding: 12px 14px; background: #131314; z-index: 10; gap: 6px; }
    .header-left { display: flex; align-items: center; gap: 10px; font-weight: 700; font-size: 17px; color: #fff; }
    .header-btns { display: flex; align-items: center; gap: 6px; }
    .top-btn, select#persona { background: #1e1f20; color: #e3e3e3; border: 1px solid #333537; padding: 6px 11px; border-radius: 16px; font-size: 12.5px; cursor: pointer; outline: none; }
    #chat { flex: 1; overflow-y: auto; padding: 14px 16px; display: flex; flex-direction: column; gap: 14px; }
    .msg { padding: 12px 16px; border-radius: 20px; max-width: 86%; line-height: 1.55; font-size: 15px; word-wrap: break-word; }
    .user { background: #282a2c; color: #e3e3e3; align-self: flex-end; border-bottom-right-radius: 6px; white-space: pre-wrap; }
    .ai { background: transparent; color: #e3e3e3; align-self: flex-start; padding: 4px 2px; max-width: 96%; }
    .msg img.chat-img { max-width: 100%; max-height: 220px; border-radius: 14px; display: block; margin-bottom: 8px; }
    .msg-actions { display: flex; justify-content: flex-start; margin-top: 8px; }
    .speak-btn { background: #1e1f20; color: #c4c7c5; border: 1px solid #333537; border-radius: 14px; padding: 5px 12px; font-size: 12px; cursor: pointer; }
    .ai p { margin: 0 0 10px 0; } .ai p:last-child { margin-bottom: 0; }
    .ai code { background: #1e1f20; padding: 2px 6px; border-radius: 6px; font-family: monospace; font-size: 13.5px; color: #a8c7fa; }
    .code-wrap { margin: 10px 0; background: #1e1f20; border: 1px solid #333537; border-radius: 14px; overflow: hidden; }
    .code-header { display: flex; justify-content: space-between; align-items: center; background: #282a2c; padding: 6px 12px; font-size: 12px; color: #c4c7c5; }
    .copy-code-btn { background: #333537; color: #fff; border: none; border-radius: 8px; padding: 4px 10px; font-size: 11px; cursor: pointer; }
    .code-wrap pre { margin: 0; padding: 12px; overflow-x: auto; font-size: 13px; }
    .code-wrap pre code { background: none; padding: 0; color: #e3e3e3; }
    .typing { display: inline-flex; align-items: center; gap: 6px; padding: 12px 16px; background: #1e1f20; border-radius: 20px; }
    .typing span { width: 7px; height: 7px; background: #9aa0a6; border-radius: 50%; animation: bounce 1.4s infinite ease-in-out both; }
    .typing span:nth-child(1) { animation-delay: -0.32s; } .typing span:nth-child(2) { animation-delay: -0.16s; }
    @keyframes bounce { 0%, 80%, 100% { transform: scale(0); } 40% { transform: scale(1); } }
    .composer-wrap { padding: 6px 12px 12px 12px; background: #131314; }
    .composer-box { background: #1e1f20; border: 1px solid #333537; border-radius: 26px; padding: 10px 12px; display: flex; flex-direction: column; gap: 8px; }
    #img-preview-bar { display: none; align-items: center; gap: 10px; padding-bottom: 4px; }
    #img-preview-thumb { height: 50px; width: 50px; object-fit: cover; border-radius: 10px; border: 1px solid #444746; }
    #remove-img-btn { background: #333537; color: #fff; border: none; border-radius: 50%; width: 22px; height: 22px; cursor: pointer; }
    #recording-bar { display: none; align-items: center; justify-content: space-between; gap: 10px; min-height: 76px; padding: 4px 6px; }
    .rec-left { display: flex; align-items: center; gap: 10px; flex: 1; }
    .rec-dot { width: 10px; height: 10px; border-radius: 50%; background: #f28b82; animation: blink 1s infinite; }
    .wave-bars { display: flex; align-items: center; gap: 3px; height: 20px; }
    .wave-bars span { width: 3px; height: 8px; background: #8ab4f8; border-radius: 2px; animation: wave 0.9s infinite ease-in-out; }
    .wave-bars span:nth-child(2) { animation-delay: 0.15s; } .wave-bars span:nth-child(3) { animation-delay: 0.3s; } .wave-bars span:nth-child(4) { animation-delay: 0.45s; }
    @keyframes wave { 0%, 100% { height: 6px; } 50% { height: 20px; } }
    @keyframes blink { 0%, 100% { opacity: 1; } 50% { opacity: 0.25; } }
    .rec-cancel { background: #282a2c; color: #e3e3e3; border: none; padding: 8px 14px; border-radius: 18px; font-size: 13px; cursor: pointer; }
    .rec-done { background: #a8c7fa; color: #062e6f; border: none; padding: 8px 16px; border-radius: 18px; font-size: 13px; font-weight: 600; cursor: pointer; }
    form#form { display: flex; flex-direction: column; gap: 8px; margin: 0; }
    form#form input[type="text"] { width: 100%; background: transparent; border: none; color: #e3e3e3; font-size: 16px; padding: 4px 6px; outline: none; }
    form#form input[type="text"]::placeholder { color: #9aa0a6; }
    .composer-bottom { display: flex; justify-content: space-between; align-items: center; }
    .composer-right { display: flex; align-items: center; gap: 8px; }
    .circle-btn { background: #282a2c; color: #e3e3e3; border: none; width: 38px; height: 38px; border-radius: 50%; cursor: pointer; display: flex; align-items: center; justify-content: center; padding: 0; }
    .ghost-btn { background: transparent; color: #e3e3e3; border: none; width: 38px; height: 38px; border-radius: 50%; cursor: pointer; display: flex; align-items: center; justify-content: center; padding: 0; }
    .send-circle { background: #3b4a6b; color: #a8c7fa; border: none; width: 38px; height: 38px; border-radius: 50%; cursor: pointer; display: flex; align-items: center; justify-content: center; padding: 0; }
    .send-circle.ready { background: #a8c7fa; color: #062e6f; }
    #drawer-backdrop { display: none; position: fixed; inset: 0; background: rgba(0,0,0,0.65); z-index: 30; }
    #drawer { position: fixed; top: 0; bottom: 0; left: -280px; width: 270px; background: #1e1f20; border-right: 1px solid #333537; z-index: 40; transition: left 0.22s ease; display: flex; flex-direction: column; padding: 14px; }
    #drawer.open { left: 0; }
    #new-chat-btn { width: 100%; padding: 11px; border-radius: 16px; border: none; background: #282a2c; color: #e3e3e3; font-weight: 600; cursor: pointer; margin-bottom: 12px; }
    #thread-list { flex: 1; overflow-y: auto; display: flex; flex-direction: column; gap: 6px; }
    .thread-item { display: flex; justify-content: space-between; align-items: center; padding: 10px 12px; border-radius: 12px; background: transparent; cursor: pointer; font-size: 14px; color: #c4c7c5; }
    .thread-item.active { background: #282a2c; color: #fff; font-weight: 600; }
    .thread-title { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; flex: 1; }
    .del-thread { background: none; border: none; color: #888; font-size: 16px; cursor: pointer; }
    #fb-modal { display: none; position: fixed; inset: 0; background: rgba(0,0,0,0.75); align-items: center; justify-content: center; padding: 16px; z-index: 50; }
    .modal-box { background: #1e1f20; padding: 20px; border-radius: 20px; width: 100%; max-width: 360px; display: flex; flex-direction: column; gap: 12px; border: 1px solid #333537; }
    .modal-header { display: flex; justify-content: space-between; align-items: center; font-weight: bold; }
    .close-btn { background: none; border: none; color: #aaa; font-size: 22px; cursor: pointer; }
    textarea { padding: 10px 14px; border-radius: 14px; border: 1px solid #333537; background: #131314; color: #fff; font-size: 15px; font-family: inherit; outline: none; }
  </style>
</head>
<body>
  <header>
    <div class="header-left"><button id="menu-btn" class="ghost-btn" type="button" style="font-size:18px;">☰</button><span>DL. X</span></div>
    <div class="header-btns">
      <select id="persona"><option value="general">General</option><option value="tutor">Study Tutor</option><option value="coder">Pro Coder</option><option value="pidgin">Naija Pidgin</option></select>
      <button id="new-top-btn" class="top-btn" type="button">+ New</button>
      <button id="fb-open" class="top-btn" type="button">Feedback</button>
    </div>
  </header>
  <div id="drawer-backdrop"></div>
  <aside id="drawer"><button id="new-chat-btn" type="button">+ Start New Chat</button><div id="thread-list"></div></aside>
  <div id="chat"></div>

  <div class="composer-wrap">
    <div class="composer-box">
      <div id="img-preview-bar"><img id="img-preview-thumb" src=""><span style="font-size:13px;color:#c4c7c5;flex:1;">Image attached</span><button id="remove-img-btn" type="button">×</button></div>
      <div id="recording-bar">
        <div class="rec-left"><span class="rec-dot"></span><div class="wave-bars"><span></span><span></span><span></span><span></span></div><span id="rec-status">Listening...</span></div>
        <div style="display:flex;gap:6px;"><button id="rec-cancel" class="rec-cancel" type="button">Cancel</button><button id="rec-done" class="rec-done" type="button">Done</button></div>
      </div>
      <form id="form">
        <input type="file" id="img-input" accept="image/*" style="display:none;">
        <input type="text" id="input" placeholder="Ask anything" autocomplete="off">
        <div class="composer-bottom">
          <button type="button" id="plus-btn" class="circle-btn" title="Attach image">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
          </button>
          <div class="composer-right">
            <button type="button" id="mic-btn" class="ghost-btn" title="Voice input">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor"><path d="M12 14c1.66 0 3-1.34 3-3V5c0-1.66-1.34-3-3-3S9 3.34 9 5v6c0 1.66 1.34 3 3 3zm5.91-3c-.49 0-.9.36-.98.85C16.52 14.2 14.47 16 12 16s-4.52-1.8-4.93-4.15c-.08-.49-.49-.85-.98-.85-.61 0-1.09.54-1 1.14.49 3 2.89 5.35 5.91 5.78V20c0 .55.45 1 1 1s1-.45 1-1v-2.08c3.02-.43 5.42-2.78 5.91-5.78.1-.6-.39-1.14-1-1.14z"/></svg>
            </button>
            <button type="submit" id="send-btn" class="send-circle" title="Send">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><line x1="12" y1="19" x2="12" y2="5"/><polyline points="5 12 12 5 19 12"/></svg>
            </button>
          </div>
        </div>
      </form>
    </div>
  </div>

  <div id="fb-modal"><div class="modal-box"><div class="modal-header"><span>Send Feedback</span><button id="fb-close" class="close-btn" type="button">×</button></div><textarea id="fb-text" rows="4" placeholder="Report a bug or suggest a feature..."></textarea><button id="fb-send" type="button" style="padding:10px;border-radius:14px;border:none;background:#a8c7fa;color:#062e6f;font-weight:600;cursor:pointer;">Submit</button><div id="fb-status" style="font-size:13px;color:#aaa;text-align:center;"></div></div></div>
        const reply = data.reply || data.error || 'No response.';
        t.messages.push({ role: 'ai', text: reply }); saveThreads(); appendMessage('ai', reply);
      } catch (err) { typing.remove(); appendMessage('ai', 'Connection error.'); }
    };
    function openDrawer() { drawer.classList.add('open'); backdrop.style.display = 'block'; }
    function closeDrawer() { drawer.classList.remove('open'); backdrop.style.display = 'none'; }
    document.getElementById('menu-btn').onclick = openDrawer; backdrop.onclick = closeDrawer;
    document.getElementById('new-chat-btn').onclick = startNewChat; document.getElementById('new-top-btn').onclick = startNewChat;
    const fbModal = document.getElementById('fb-modal');
    document.getElementById('fb-open').onclick = () => fbModal.style.display = 'flex';
    document.getElementById('fb-close').onclick = () => fbModal.style.display = 'none';
    document.getElementById('fb-send').onclick = async () => {
      const msg = document.getElementById('fb-text').value.trim(), status = document.getElementById('fb-status'); if (!msg) return;
      status.textContent = 'Sending...';
      const res = await fetch('/feedback', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ message: msg }) });
      const data = await res.json(); status.textContent = data.ok ? 'Sent!' : 'Failed.'; if (data.ok) document.getElementById('fb-text').value = '';
    };
    renderThreads(); renderChat();
  </script>
</body>
</html>"""

@app.route("/")
def index():
    return render_template_string(HTML_PAGE)

@app.route("/ask", methods=["POST"])
def ask():
    if not api_key: return jsonify({"error": "GEMINI_API_KEY missing"}), 500
    data = request.get_json() or {}
    system_prompt = PERSONAS.get(data.get("persona", "general"), PERSONAS["general"])
    contents = []
    for item in data.get("history", []):
        role = "user" if item.get("role") == "user" else "model"
        parts = []
        if item.get("text"): parts.append({"text": item["text"]})
        if item.get("image") and "," in item["image"]:
            h, b64 = item["image"].split(",", 1)
            mime = h.split(";")[0].replace("data:", "") or "image/jpeg"
            parts.append({"inline_data": {"mime_type": mime, "data": b64}})
        if parts: contents.append({"role": role, "parts": parts})
    try:
        r = requests.post(f"https://googleapis.com{api_key}", json={"system_instruction": {"parts": [{"text": system_prompt}]}, "contents": contents}, timeout=30)
        res = r.json()
        if "candidates" in res: return jsonify({"reply": res["candidates"][0]["content"]["parts"][0]["text"]})
        return jsonify({"error": res.get("error", {}).get("message", "API error")}), 400
    except Exception as e: return jsonify({"error": str(e)}), 500

@app.route("/transcribe", methods=["POST"])
def transcribe():
    if not api_key: return jsonify({"error": "GEMINI_API_KEY missing"}), 500
    data = request.get_json() or {}
    audio_b64 = data.get("audio", "")
    mime = data.get("mime", "audio/webm")
    if "," in audio_b64: audio_b64 = audio_b64.split(",", 1)[1]
    if not audio_b64: return jsonify({"error": "No audio"}), 400
    payload = {"contents": [{"role": "user", "parts": [{"text": "Transcribe this audio accurately into text. Return ONLY the spoken words."}, {"inline_data": {"mime_type": mime, "data": audio_b64}}]}]}
    try:
        r = requests.post(f"https://googleapis.com{api_key}", json=payload, timeout=30)
        res = r.json()
        if "candidates" in res: return jsonify({"text": res["candidates"][0]["content"]["parts"][0]["text"].strip()})
        return jsonify({"error": res.get("error", {}).get("message", "Transcription error")}), 400
    except Exception as e: return jsonify({"error": str(e)}), 500

@app.route("/tts", methods=["POST"])
def tts():
    data = request.get_json() or {}
    text = (data.get("text") or "")[:1500]
    if not text: return jsonify({"error": "No text"}), 400
    buf = io.BytesIO()
    gTTS(text=text, lang="en").write_to_fp(buf)
    buf.seek(0)
    return send_file(buf, mimetype="audio/mpeg")

@app.route("/feedback", methods=["POST"])
def feedback():
    if not WEB3FORMS_KEY: return jsonify({"ok": False}), 500
    data = request.get_json() or {}
    r = requests.post("https://web3forms.com", json={"access_key": WEB3FORMS_KEY, "subject": "DL. X App Feedback", "message": data.get("message", "")}, timeout=15)
    return jsonify({"ok": r.status_code == 200})

@app.route("/manifest.json")
def manifest():
    return jsonify({"name": "DL. X", "short_name": "DL. X", "start_url": "/", "display": "standalone", "background_color": "#131314", "theme_color": "#131314", "icons": [{"src": "/icon-192.png", "sizes": "192x192", "type": "image/png"}]})

@app.route("/icon-192.png")
def icon():
    w, h = 192, 192
    raw = b"".join(b"\x00" + b"\x25\x63\xeb" * w for _ in range(h))
    def chunk(tag, d): return struct.pack("!I", len(d)) + tag + d + struct.pack("!I", zlib.crc32(tag + d) & 0xffffffff)
    return Response(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack("!IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""), mimetype="image/png")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
