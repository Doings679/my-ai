import os
import requests
from flask import Flask, request, jsonify, render_template_string
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

app = Flask(__name__)

# 1. CUSTOM PERSONALITY
SYSTEM_PROMPT = "You are a witty, helpful personal AI assistant built on Android. Keep answers clear and friendly."

host = ".".join(["generativelanguage", "googleapis", "com"])
path = "/v1beta/models/gemini-3.5-flash-lite:generateContent"
GEMINI_URL = "https://" + host + path

HTML_PAGE = """
<!DOCTYPE html>
<html>
<head>
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>My AI</title>
  <style>
    body { font-family: sans-serif; background: #121212; color: #fff; margin: 0; display: flex; flex-direction: column; height: 100vh; }
    header { display: flex; justify-content: space-between; align-items: center; padding: 12px 16px; background: #1e1e1e; border-bottom: 1px solid #2c2c2c; }
    header span { font-weight: bold; font-size: 16px; }
    #clear-btn { background: #2c2c2c; color: #ccc; border: none; padding: 6px 12px; border-radius: 14px; font-size: 13px; cursor: pointer; }
    #chat { flex: 1; overflow-y: auto; padding: 16px; display: flex; flex-direction: column; gap: 10px; }
    .msg { padding: 10px 14px; border-radius: 14px; max-width: 80%; line-height: 1.4; white-space: pre-wrap; }
    .user { background: #2563eb; align-self: flex-end; }
    .ai { background: #262626; align-self: flex-start; }
    .typing { display: inline-flex; align-items: center; gap: 5px; padding: 14px 18px; }
    .typing span { width: 8px; height: 8px; background: #aaa; border-radius: 50%; animation: bounce 1.4s infinite ease-in-out both; }
    .typing span:nth-child(1) { animation-delay: -0.32s; }
    .typing span:nth-child(2) { animation-delay: -0.16s; }
    @keyframes bounce { 0%, 80%, 100% { transform: scale(0); } 40% { transform: scale(1); } }
    form { display: flex; padding: 10px; background: #1e1e1e; gap: 8px; }
    input { flex: 1; padding: 12px; border-radius: 20px; border: none; background: #2c2c2c; color: #fff; font-size: 16px; }
    button[type="submit"] { padding: 12px 18px; border-radius: 20px; border: none; background: #2563eb; color: #fff; font-weight: bold; }
  </style>
</head>
<body>
  <header>
    <span>My AI</span>
    <button id="clear-btn" type="button">Clear Chat</button>
  </header>
  <div id="chat"></div>
  <form id="form">
    <input id="input" placeholder="Type a message..." autocomplete="off" required />
    <button type="submit">Send</button>
  </form>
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

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
