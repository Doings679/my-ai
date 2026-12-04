import os
import requests
from flask import Flask, request, jsonify, render_template_string
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")
WEB3FORMS_KEY = "22520c20-2660-4143-9dcb-074a7d0fa249"

app = Flask(__name__)

SYSTEM_PROMPT = "You are a witty, helpful personal AI assistant built on Android. Keep answers clear and friendly."

host = ".".join(["generativelanguage", "googleapis", "com"])
path = "/v1beta/models/gemini-3.5-flash-lite:generateContent"
GEMINI_URL = "https://" + host + path

HTML_PAGE = """
<!DOCTYPE html>
<html>
<head>
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#121212">
  <link rel="manifest" href="/manifest.json">
  <link rel="icon" href="/icon-192.png" type="image/svg+xml">
  <title>DL. X</title>
  <style>
    body { font-family: sans-serif; background: #121212; color: #fff; margin: 0; display: flex; flex-direction: column; height: 100vh; }
    header { display: flex; justify-content: space-between; align-items: center; padding: 12px 16px; background: #1e1e1e; border-bottom: 1px solid #2c2c2c; }
    header span { font-weight: bold; font-size: 16px; }
    .header-btns { display: flex; gap: 8px; }
    .top-btn { background: #2c2c2c; color: #ccc; border: none; padding: 6px 12px; border-radius: 14px; font-size: 13px; cursor: pointer; }
    #chat { flex: 1; overflow-y: auto; padding: 16px; display: flex; flex-direction: column; gap: 10px; }
    .msg { padding: 10px 14px; border-radius: 14px; max-width: 80%; line-height: 1.4; white-space: pre-wrap; }
    .user { background: #2563eb; align-self: flex-end; }
    .ai { background: #262626; align-self: flex-start; }
    .typing { display: inline-flex; align-items: center; gap: 5px; padding: 14px 18px; }
    .typing span { width: 8px; height: 8px; background: #aaa; border-radius: 50%; animation: bounce 1.4s infinite ease-in-out both; }
    .typing span:nth-child(1) { animation-delay: -0.32s; }
    .typing span:nth-child(2) { animation-delay: -0.16s; }
    @keyframes bounce { 0%, 80%, 100% { transform: scale(0); } 40% { transform: scale(1); } }
    form#form { display: flex; padding: 10px; background: #1e1e1e; gap: 8px; }
    input, textarea { padding: 12px; border-radius: 16px; border: none; background: #2c2c2c; color: #fff; font-size: 15px; font-family: inherit; }
    form#form input { flex: 1; border-radius: 20px; }
    button[type="submit"] { padding: 12px 18px; border-radius: 20px; border: none; background: #2563eb; color: #fff; font-weight: bold; cursor: pointer; }
    /* Feedback Modal */
    #fb-modal { display: none; position: fixed; inset: 0; background: rgba(0,0,0,0.75); align-items: center; justify-content: center; padding: 16px; }
    .modal-box { background: #1e1e1e; padding: 20px; border-radius: 18px; width: 100%; max-width: 360px; display: flex; flex-direction: column; gap: 12px; }
    .modal-header { display: flex; justify-content: space-between; align-items: center; font-weight: bold; }
    .close-btn { background: none; border: none; color: #aaa; font-size: 20px; cursor: pointer; }
  </style>
</head>
<body>
  <header>
    <span>DL. X</span>
    <div class="header-btns">
      <button id="fb-open" class="top-btn" type="button">Feedback</button>
      <button id="clear-btn" class="top-btn" type="button">Clear Chat</button>
    </div>
  </header>
  <div id="chat"></div>
  <form id="form">
    <input id="input" placeholder="Type a message..." autocomplete="off" required />
    <button type="submit">Send</button>
  </form>

  <!-- Feedback Popup -->
  <div id="fb-modal">
    <div class="modal-box">
      <div class="modal-header">
        <span>Send Feedback to Admin</span>
        <button id="fb-close" class="close-btn" type="button">&times;</button>
      </div>
      <form id="fb-form" style="display:flex; flex-direction:column; gap:10px;">
        <input id="fb-name" placeholder="Your name or email (optional)" />
        <textarea id="fb-text" rows="4" placeholder="Write your suggestion, bug report, or feedback..." required></textarea>
        <button type="submit" id="fb-submit">Send to Gmail</button>
      </form>
    </div>
  </div>

  <script>
    const chat = document.getElementById('chat');
    const form = document.getElementById('form');
    const input = document.getElementById('input');
    const clearBtn = document.getElementById('clear-btn');
    const STORAGE_KEY = 'my_ai_private_chat_v1';

    let userHistory = JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]');

    function addMsg(text, cls) {
      const div = document.createElement('div');
      div.className = 'msg ' + cls;
      div.textContent = text;
      chat.appendChild(div);
      chat.scrollTop = chat.scrollHeight;
    }

    function renderSavedChat() {
      chat.innerHTML = '';
      addMsg("Hey! I'm online and your chat here is saved privately on your device. Ask me anything!", 'ai');
      userHistory.forEach(item => {
        const cls = item.role === 'user' ? 'user' : 'ai';
        addMsg(item.parts[0].text, cls);
      });
    }

    function showTyping() {
      const div = document.createElement('div');
      div.className = 'msg ai typing';
      div.innerHTML = '<span></span><span></span><span></span>';
      chat.appendChild(div);
      chat.scrollTop = chat.scrollHeight;
      return div;
    }

    clearBtn.onclick = () => {
      localStorage.removeItem(STORAGE_KEY);
      userHistory = [];
      renderSavedChat();
    };

    renderSavedChat();

    form.onsubmit = async (e) => {
      e.preventDefault();
      const text = input.value.trim();
      if (!text) return;
      addMsg(text, 'user');
      input.value = '';
      userHistory.push({ role: 'user', parts: [{ text: text }] });
      localStorage.setItem(STORAGE_KEY, JSON.stringify(userHistory));

      const typingBubble = showTyping();
      try {
        const res = await fetch('/chat', {
          method: 'POST',
          headers: {'Content-Type': 'application/json'},
          body: JSON.stringify({ history: userHistory })
        });
        const data = await res.json();
        typingBubble.remove();
        addMsg(data.reply, 'ai');
        if (!data.reply.startsWith('Error ')) {
          userHistory.push({ role: 'model', parts: [{ text: data.reply }] });
          localStorage.setItem(STORAGE_KEY, JSON.stringify(userHistory));
        }
      } catch (err) {
        typingBubble.remove();
        addMsg('Error connecting to AI.', 'ai');
      }
    };

    // Feedback Modal Logic
    const fbModal = document.getElementById('fb-modal');
    const fbForm = document.getElementById('fb-form');
    const fbSubmit = document.getElementById('fb-submit');
    document.getElementById('fb-open').onclick = () => { fbModal.style.display = 'flex'; };
    document.getElementById('fb-close').onclick = () => { fbModal.style.display = 'none'; };

    fbForm.onsubmit = async (e) => {
      e.preventDefault();
      fbSubmit.textContent = 'Sending...';
      fbSubmit.disabled = true;
      try {
        const res = await fetch('https://api.web3forms.com/submit', {
          method: 'POST',
          headers: {'Content-Type': 'application/json', 'Accept': 'application/json'},
          body: JSON.stringify({
            access_key: '79fb01d0-253a-495b-aaa5-d7114c1d7430',
            subject: 'New Feedback from My AI App',
            from_name: document.getElementById('fb-name').value.trim() || 'Anonymous User',
            message: document.getElementById('fb-text').value.trim()
          })
        });
        const data = await res.json();
        if (data.success) {
          alert('Feedback sent to Admin! Thank you.');
          fbForm.reset();
          fbModal.style.display = 'none';
        } else {
          alert('Error: ' + (data.message || 'Could not send feedback.'));
        }
      } catch (err) {
        alert('Failed to send feedback.');
      }
      fbSubmit.textContent = 'Send to Gmail';
      fbSubmit.disabled = false;
    };
    if ("serviceWorker" in navigator) {
      navigator.serviceWorker.register("/sw.js");
    }
  </script>
</body>
</html>
"""

@app.route("/")
def home():
    return render_template_string(HTML_PAGE)

@app.route("/chat", methods=["POST"])
def chat():
    data = request.json or {}
    user_history = data.get("history")
    if not user_history:
        single_msg = data.get("message", "")
        if not single_msg:
            return jsonify({"reply": "Error: Please refresh the page and try again."})
        user_history = [{"role": "user", "parts": [{"text": single_msg}]}]

    response = requests.post(
        GEMINI_URL,
        headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
        json={
            "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
            "contents": user_history
        }
    )

    if response.status_code == 200:
        reply = response.json()["candidates"][0]["content"]["parts"][0]["text"]
        return jsonify({"reply": reply})
    else:
        return jsonify({"reply": f"Error {response.status_code}: {response.text}"})

@app.route("/feedback", methods=["POST"])
def feedback():
    data = request.json or {}
    res = requests.post(
        "https://web3forms.com",
        json={
            "access_key": WEB3FORMS_KEY,
            "subject": "New Feedback from My AI App",
            "from_name": data.get("name", "Anonymous User"),
            "message": data.get("message", "")
        }
    )
    if res.status_code == 200:
        return jsonify({"ok": True, "status": "Feedback sent to Admin! Thank you."})
    return jsonify({"ok": False, "status": "Could not send feedback right now."})


import zlib, struct

def make_png(size):
    rows = []
    for y in range(size):
        ny = y / size
        row = bytearray([0])
        for x in range(size):
            nx = x / size
            black = False
            # Outer D stem & horizontals
            if 0.25 <= ny <= 0.75 and 0.27 <= nx <= 0.35:
                black = True
            if 0.25 <= ny <= 0.33 and 0.27 <= nx <= 0.48:
                black = True
            if 0.67 <= ny <= 0.75 and 0.27 <= nx <= 0.48:
                black = True
            # D outer curve (right half)
            dx = (nx - 0.47) / 0.21
            dy = (ny - 0.50) / 0.25
            r2 = dx * dx + dy * dy
            if nx >= 0.47 and 0.38 <= r2 <= 1.0:
                black = True
            # Inner bent L vertical bar inside D
            if 0.35 <= ny <= 0.65 and 0.39 <= nx <= 0.46:
                black = True
            # L bottom foot extending right
            if 0.67 <= ny <= 0.75 and 0.52 <= nx <= 0.74:
                black = True
            # L top-right accent notch
            if 0.25 <= ny <= 0.33 and 0.56 <= nx <= 0.62 and (nx + ny) <= 0.90:
                black = True
            row.extend(b"\x00\x00\x00" if black else b"\xff\xff\xff")
        rows.append(bytes(row))
    raw = b"".join(rows)
    def chunk(tag, data):
        return struct.pack("!I", len(data)) + tag + data + struct.pack("!I", zlib.crc32(tag + data) & 0xffffffff)
    ihdr = struct.pack("!IIBBBBB", size, size, 8, 2, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")

@app.route("/icon-192.png")
def icon192():
    return make_png(192), 200, {"Content-Type": "image/png"}

@app.route("/icon-512.png")
def icon512():
    return make_png(512), 200, {"Content-Type": "image/png"}

@app.route("/manifest.json")
def manifest():
    return jsonify({
        "id": "/",
        "name": "My AI",
        "short_name": "My AI",
        "start_url": "/",
        "display": "standalone",
        "background_color": "#ffffff",
        "theme_color": "#121212",
        "icons": [
            {"src": "/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
            {"src": "/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"}
        ]
    })

@app.route("/sw.js")
def sw():
    return "self.addEventListener('fetch', () => {});", 200, {"Content-Type": "application/javascript"}


@app.route("/.well-known/assetlinks.json")
def assetlinks():
    return jsonify([{
        "relation": ["delegate_permission/common.handle_all_urls"],
        "target": {
            "namespace": "android_app",
            "package_name": "com.onrender.doings_ai.twa",
            "sha256_cert_fingerprints": [
                "B2:57:0F:DD:8F:CD:36:B6:97:CF:C2:05:21:33:A6:D5:45:50:30:A5:F8:36:B5:4C:E5:94:E7:E3:FE:5F:7B:44"
            ]
        }
    }])

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
