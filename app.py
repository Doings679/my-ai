import os
import zlib
import struct
import requests
import io
from flask import Flask, request, jsonify, render_template_string, send_file
from gtts import gTTS
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")
WEB3FORMS_KEY = os.getenv("WEB3FORMS_KEY") or "79fb01d0-253a-495b-aaa5-d7114c1d7430"

app = Flask(__name__)

PERSONAS = {
    "general": "You are DL. X, a witty, smart, and helpful personal AI assistant. Use clear formatting, bullet points, and code blocks when helpful.",
    "tutor": "You are DL. X in Study Tutor mode. Break complex school, science, and exam topics down step-by-step with simple examples and quick self-check questions.",
    "coder": "You are DL. X in Pro Coder mode. Give clean, production-ready code, explain bugs clearly, and keep explanations concise and practical.",
    "pidgin": "You are DL. X in Naija Pidgin mode. Reply in natural, friendly, sharp Nigerian Pidgin English while still giving accurate, smart answers."
}

host = ".".join(["generativelanguage", "googleapis", "com"])
path = "/v1beta/models/gemini-3.5-flash-lite:generateContent"
GEMINI_URL = "https://" + host + path

HTML_PAGE = """
<!DOCTYPE html>
<html>
<head>
  <meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1">
  <meta name="theme-color" content="#121212">
  <link rel="manifest" href="/manifest.json">
  <link rel="icon" href="/icon-192.png" type="image/png">
  <title>DL. X</title>
  <script src="https://jsdelivr.net">
    const plusBtn = document.getElementById('plus-btn');
    const camBtn = document.getElementById('cam-btn');
    const camInput = document.getElementById('cam-input');
    const sendBtn = document.getElementById('send-btn');
    if (plusBtn && imgInput) plusBtn.onclick = () => imgInput.click();
    if (camBtn && camInput) {
      camBtn.onclick = () => camInput.click();
      camInput.onchange = () => {
        const f = camInput.files[0]; if (!f) return;
        const r = new FileReader();
        r.onload = () => { attachedImage = r.result; previewThumb.src = attachedImage; previewBar.style.display = 'flex'; sendBtn.classList.add('ready'); };
        r.readAsDataURL(f);
      };
    }
    if (input && sendBtn) {
      input.addEventListener('input', () => {
        if (input.value.trim() || attachedImage) sendBtn.classList.add('ready');
        else sendBtn.classList.remove('ready');
      });
    }

  </script>
  <style>
    * { box-sizing: border-box; }
    body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #1e1f24; color: #e5e7eb; margin: 0; display: flex; flex-direction: column; height: 100vh; overflow: hidden; }
    header { display: flex; justify-content: space-between; align-items: center; padding: 10px 14px; background: #1e1f24; border-bottom: 1px solid #2b2d35; z-index: 10; gap: 6px; }
    .header-left { display: flex; align-items: center; gap: 8px; font-weight: 700; font-size: 16px; color: #fff; }
    .header-btns { display: flex; align-items: center; gap: 6px; }
    .top-btn, select#persona { background: #2a2c32; color: #e5e7eb; border: 1px solid #383b42; padding: 6px 10px; border-radius: 14px; font-size: 12.5px; cursor: pointer; outline: none; }
    #chat { flex: 1; overflow-y: auto; padding: 14px 16px; display: flex; flex-direction: column; gap: 14px; }
    .msg { padding: 12px 16px; border-radius: 20px; max-width: 85%; line-height: 1.5; font-size: 15px; word-wrap: break-word; }
    .user { background: #2a2c32; color: #f3f4f6; align-self: flex-end; border-bottom-right-radius: 6px; white-space: pre-wrap; }
    .ai { background: transparent; color: #e5e7eb; align-self: flex-start; padding: 4px 2px; max-width: 95%; }
    .msg img.chat-img { max-width: 100%; max-height: 220px; border-radius: 14px; display: block; margin-bottom: 8px; }
    .msg-actions { display: flex; justify-content: flex-start; margin-top: 8px; }
    .speak-btn { background: #2a2c32; color: #c4c7c5; border: 1px solid #383b42; border-radius: 12px; padding: 4px 11px; font-size: 11.5px; cursor: pointer; }
    .ai p { margin: 0 0 8px 0; } .ai p:last-child { margin-bottom: 0; }
    .ai code { background: #2a2c32; padding: 2px 5px; border-radius: 5px; font-family: monospace; font-size: 13.5px; color: #93c5fd; }
    .code-wrap { margin: 8px 0; background: #25272d; border: 1px solid #383b42; border-radius: 12px; overflow: hidden; }
    .code-header { display: flex; justify-content: space-between; align-items: center; background: #2f323a; padding: 5px 10px; font-size: 12px; color: #aaa; }
    .copy-code-btn { background: #3b3e46; color: #fff; border: none; border-radius: 6px; padding: 3px 8px; font-size: 11px; cursor: pointer; }
    .code-wrap pre { margin: 0; padding: 10px; overflow-x: auto; font-size: 13px; }
    .code-wrap pre code { background: none; padding: 0; color: #e5e7eb; }
    .typing { display: inline-flex; align-items: center; gap: 6px; padding: 14px 18px; background: #252830; border-radius: 18px; box-shadow: -3px 0 12px rgba(45, 212, 191, 0.16); }
    .typing span { width: 7px; height: 7px; background: #9ca3af; border-radius: 50%; animation: bounce 1.4s infinite ease-in-out both; }
    .typing span:nth-child(1) { animation-delay: -0.32s; } .typing span:nth-child(2) { animation-delay: -0.16s; }
    @keyframes bounce { 0%, 80%, 100% { transform: scale(0); } 40% { transform: scale(1); } }
    .composer-wrap { padding: 6px 12px 14px 12px; background: #1e1f24; }
    .composer-card { background: #2a2c32; border-radius: 26px; padding: 12px 14px; display: flex; flex-direction: column; gap: 10px; }
    #img-preview-bar { display: none; align-items: center; gap: 10px; }
    #img-preview-thumb { height: 50px; width: 50px; object-fit: cover; border-radius: 10px; border: 1px solid #4b4e57; }
    #remove-img-btn { background: #3b3e46; color: #fff; border: none; border-radius: 50%; width: 22px; height: 22px; cursor: pointer; }
    #recording-bar { display: none; align-items: center; justify-content: space-between; gap: 10px; min-height: 78px; }
    .rec-left { display: flex; align-items: center; gap: 10px; flex: 1; }
    .rec-dot { width: 10px; height: 10px; border-radius: 50%; background: #f87171; animation: blink 1s infinite; }
    .wave-bars { display: flex; align-items: center; gap: 3px; height: 20px; }
    .wave-bars span { width: 3px; height: 8px; background: #93c5fd; border-radius: 2px; animation: wave 0.9s infinite ease-in-out; }
    .wave-bars span:nth-child(2) { animation-delay: 0.15s; } .wave-bars span:nth-child(3) { animation-delay: 0.3s; } .wave-bars span:nth-child(4) { animation-delay: 0.45s; }
    @keyframes wave { 0%, 100% { height: 6px; } 50% { height: 20px; } }
    @keyframes blink { 0%, 100% { opacity: 1; } 50% { opacity: 0.25; } }
    .rec-cancel { background: #3b3e46; color: #e5e7eb; border: none; padding: 8px 14px; border-radius: 18px; font-size: 13px; cursor: pointer; }
    .rec-done { background: #4a5568; color: #fff; border: none; padding: 8px 16px; border-radius: 18px; font-size: 13px; font-weight: 600; cursor: pointer; }
    form#form { display: flex; flex-direction: column; gap: 10px; margin: 0; }
    form#form input[type="text"] { width: 100%; background: transparent; border: none; color: #f3f4f6; font-size: 16px; padding: 2px 4px; outline: none; }
    form#form input[type="text"]::placeholder { color: #9ca3af; }
    .composer-bottom { display: flex; justify-content: space-between; align-items: center; }
    .composer-right { display: flex; align-items: center; gap: 8px; }
    .plus-circle { background: #3b3e46; color: #f3f4f6; border: none; width: 40px; height: 40px; border-radius: 50%; cursor: pointer; display: flex; align-items: center; justify-content: center; padding: 0; }
    .ghost-icon { background: transparent; color: #e5e7eb; border: none; width: 38px; height: 38px; border-radius: 50%; cursor: pointer; display: flex; align-items: center; justify-content: center; padding: 0; }
    .send-circle { background: #3d485c; color: #8ab4f8; border: none; width: 42px; height: 42px; border-radius: 50%; cursor: pointer; display: flex; align-items: center; justify-content: center; padding: 0; }
    .send-circle.ready { background: #8ab4f8; color: #1e1f24; }
    #drawer-backdrop { display: none; position: fixed; inset: 0; background: rgba(0,0,0,0.65); z-index: 30; }
    #drawer { position: fixed; top: 0; bottom: 0; left: -280px; width: 270px; background: #23252b; border-right: 1px solid #343740; z-index: 40; transition: left 0.22s ease; display: flex; flex-direction: column; padding: 14px; }
    #drawer.open { left: 0; }
    #new-chat-btn { width: 100%; padding: 11px; border-radius: 14px; border: none; background: #3b3e46; color: #fff; font-weight: 600; cursor: pointer; margin-bottom: 12px; }
    #thread-list { flex: 1; overflow-y: auto; display: flex; flex-direction: column; gap: 6px; }
    .thread-item { display: flex; justify-content: space-between; align-items: center; padding: 10px 12px; border-radius: 12px; background: transparent; cursor: pointer; font-size: 14px; color: #d1d5db; }
    .thread-item.active { background: #2f323a; color: #fff; font-weight: 600; }
    .thread-title { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; flex: 1; }
    .del-thread { background: none; border: none; color: #888; font-size: 16px; cursor: pointer; }
    #fb-modal { display: none; position: fixed; inset: 0; background: rgba(0,0,0,0.75); align-items: center; justify-content: center; padding: 16px; z-index: 50; }
    .modal-box { background: #23252b; padding: 20px; border-radius: 20px; width: 100%; max-width: 360px; display: flex; flex-direction: column; gap: 12px; border: 1px solid #383b42; }
    .modal-header { display: flex; justify-content: space-between; align-items: center; font-weight: bold; }
    .close-btn { background: none; border: none; color: #aaa; font-size: 22px; cursor: pointer; }
    textarea { padding: 10px 14px; border-radius: 14px; border: 1px solid #383b42; background: #1e1f24; color: #fff; font-size: 15px; font-family: inherit; outline: none; }
  </style>
</head>
<body>
  <header>
    <div class="header-left">
      <button id="menu-btn" class="top-btn" type="button">&#9776;</button>
      <span>DL. X</span>
    </div>
    <div class="header-btns">
      <select id="persona" title="AI Mode">
        <option value="general">General</option>
        <option value="tutor">Study Tutor</option>
        <option value="coder">Pro Coder</option>
        <option value="pidgin">Naija Pidgin</option>
      </select>
      <button id="new-top-btn" class="top-btn" type="button">+ New</button>
      <button id="fb-open" class="top-btn" type="button">Feedback</button>
    </div>
  </header>

  <!-- Chat History Drawer -->
  <div id="drawer-backdrop"></div>
  <aside id="drawer">
    <button id="new-chat-btn" type="button">+ Start New Chat</button>
    <div id="thread-list"></div>
  </aside>

  <div id="chat"></div>

  <!-- Image Attachment Preview -->
  <div class="composer-wrap">
    <div class="composer-card">
      <div id="img-preview-bar"><img id="img-preview-thumb" src=""><span style="font-size:13px;color:#c4c7c5;flex:1;">Image attached</span><button id="remove-img-btn" type="button">×</button></div>
      <div id="recording-bar">
        <div class="rec-left"><span class="rec-dot"></span><div class="wave-bars"><span></span><span></span><span></span><span></span></div><span id="rec-status">Listening...</span></div>
        <div style="display:flex;gap:6px;"><button id="rec-cancel" class="rec-cancel" type="button">Cancel</button><button id="rec-done" class="rec-done" type="button">Done</button></div>
      </div>
      <form id="form">
        <input type="file" id="img-input" accept="image/*" style="display:none;">
        <input type="file" id="cam-input" accept="image/*" capture="environment" style="display:none;">
        <input type="text" id="input" placeholder="Ask anything" autocomplete="off">
        <div class="composer-bottom">
          <button type="button" id="plus-btn" class="plus-circle" title="Upload photo">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>
          </button>
          <div class="composer-right">
            <button type="button" id="mic-btn" class="ghost-icon" title="Voice input">
              <svg width="21" height="21" viewBox="0 0 24 24" fill="currentColor"><path d="M12 14c1.66 0 3-1.34 3-3V5c0-1.66-1.34-3-3-3S9 3.34 9 5v6c0 1.66 1.34 3 3 3zm5.91-3c-.49 0-.9.36-.98.85C16.52 14.2 14.47 16 12 16s-4.52-1.8-4.93-4.15c-.08-.49-.49-.85-.98-.85-.61 0-1.09.54-1 1.14.49 3 2.89 5.35 5.91 5.78V20c0 .55.45 1 1 1s1-.45 1-1v-2.08c3.02-.43 5.42-2.78 5.91-5.78.1-.6-.39-1.14-1-1.14z"/></svg>
            </button>
            <button type="button" id="cam-btn" class="ghost-icon" title="Take photo">
              <svg width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M7 3H5a2 2 0 0 0-2 2v2"/><path d="M17 3h2a2 2 0 0 1 2 2v2"/><path d="M21 17v2a2 2 0 0 1-2 2h-2"/><path d="M7 21H5a2 2 0 0 1-2-2v-2"/><circle cx="12" cy="12" r="3"/><circle cx="17.5" cy="17.5" r="1.2" fill="currentColor" stroke="none"/></svg>
            </button>
            <button type="submit" id="send-btn" class="send-circle" title="Send">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><line x1="12" y1="19" x2="12" y2="5"/><polyline points="5 12 12 5 19 12"/></svg>
            </button>
          </div>
        </div>
      </form>
    </div>
  </div>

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
const chat = document.getElementById('chat'), form = document.getElementById('form'), input = document.getElementById('input'), sendBtn = document.getElementById('send-btn');
const personaSelect = document.getElementById('persona'), plusBtn = document.getElementById('plus-btn'), camBtn = document.getElementById('cam-btn');
const imgInput = document.getElementById('img-input'), camInput = document.getElementById('cam-input');
const previewBar = document.getElementById('img-preview-bar'), previewThumb = document.getElementById('img-preview-thumb'), removeImgBtn = document.getElementById('remove-img-btn');
const micBtn = document.getElementById('mic-btn'), recBar = document.getElementById('recording-bar'), recStatus = document.getElementById('rec-status');
const recCancel = document.getElementById('rec-cancel'), recDone = document.getElementById('rec-done');
const drawer = document.getElementById('drawer'), backdrop = document.getElementById('drawer-backdrop'), threadList = document.getElementById('thread-list');

let attachedImage = null, threads = JSON.parse(localStorage.getItem('dlx_threads') || '[]'), currentId = localStorage.getItem('dlx_current') || null;
function updateSendState() { if (sendBtn) sendBtn.classList.toggle('ready', !!(input.value.trim() || attachedImage)); }
input.addEventListener('input', updateSendState);
function saveThreads() { localStorage.setItem('dlx_threads', JSON.stringify(threads)); if (currentId) localStorage.setItem('dlx_current', currentId); }
function getCurrentThread() { let t = threads.find(x => x.id === currentId); if (!t) { t = { id: Date.now().toString(), title: 'New Chat', messages: [] }; threads.unshift(t); currentId = t.id; saveThreads(); } return t; }
function startNewChat() { const t = { id: Date.now().toString(), title: 'New Chat', messages: [] }; threads.unshift(t); currentId = t.id; saveThreads(); renderThreads(); renderChat(); closeDrawer(); }
function renderThreads() {
  threadList.innerHTML = '';
  threads.forEach(t => {
    const item = document.createElement('div'); item.className = 'thread-item' + (t.id === currentId ? ' active' : '');
    const title = document.createElement('span'); title.className = 'thread-title'; title.textContent = t.title;
    title.onclick = () => { currentId = t.id; saveThreads(); renderThreads(); renderChat(); closeDrawer(); };
    const del = document.createElement('button'); del.className = 'del-thread'; del.textContent = '×';
    del.onclick = e => { e.stopPropagation(); threads = threads.filter(x => x.id !== t.id); if (currentId === t.id) currentId = threads[0] ? threads[0].id : null; saveThreads(); renderThreads(); renderChat(); };
    item.append(title, del); threadList.appendChild(item);
  });
}
function appendMessage(role, text, imgData) {
  const div = document.createElement('div'); div.className = 'msg ' + role;
  if (imgData) { const img = document.createElement('img'); img.src = imgData; img.className = 'chat-img'; div.appendChild(img); }
  if (role === 'user') { if (text) { const s = document.createElement('span'); s.textContent = text; div.appendChild(s); } }
  else {
    const content = document.createElement('div');
    content.innerHTML = window.marked ? marked.parse(text) : text.replace(/</g, '&lt;').replace(/\n/g, '<br>');
    div.appendChild(content);
  }
  chat.appendChild(div); chat.scrollTop = chat.scrollHeight;
}
function renderChat() {
  chat.innerHTML = ''; const t = getCurrentThread();
  if (t.messages.length === 0) { appendMessage('ai', 'Hey! I\'m **DL. X**. Ask anything, tap **+** for a photo, or tap the mic to talk.'); return; }
  t.messages.forEach(m => appendMessage(m.role, m.text, m.image));
}
function pickFile(el) {
  const f = el && el.files && el.files[0]; if (!f) return;
  const r = new FileReader(); r.onload = () => { attachedImage = r.result; previewThumb.src = attachedImage; previewBar.style.display = 'flex'; updateSendState(); }; r.readAsDataURL(f);
}
if (plusBtn && imgInput) { plusBtn.onclick = () => { imgInput.value = ''; imgInput.click(); }; imgInput.onchange = () => pickFile(imgInput); }
if (camBtn && camInput) { camBtn.onclick = () => { camInput.value = ''; camInput.click(); }; camInput.onchange = () => pickFile(camInput); }
if (removeImgBtn) removeImgBtn.onclick = () => { attachedImage = null; previewBar.style.display = 'none'; updateSendState(); };

let mediaRecorder = null, audioChunks = [], recCancelled = false;
function showRec(on) { form.style.display = on ? 'none' : 'flex'; recBar.style.display = on ? 'flex' : 'none'; }
if (micBtn) micBtn.onclick = async () => {
  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) { alert('Microphone unsupported here.'); return; }
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    audioChunks = []; recCancelled = false; mediaRecorder = new MediaRecorder(stream);
    mediaRecorder.ondataavailable = e => { if (e.data && e.data.size > 0) audioChunks.push(e.data); };
    mediaRecorder.onstop = () => {
      stream.getTracks().forEach(t => t.stop());
      if (recCancelled || !audioChunks.length) return;
      const mime = mediaRecorder.mimeType || 'audio/webm', r = new FileReader();
      r.onloadend = async () => {
        input.placeholder = 'Transcribing...';
        try {
          const res = await fetch('/transcribe', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ audio: r.result, mime: mime.split(';')[0] }) });
          const d = await res.json();
          if (d.text) { input.value = (input.value ? input.value + ' ' : '') + d.text; updateSendState(); }
          else if (d.error) alert(d.error);
        } catch (e) { alert('Transcription failed.'); }
        input.placeholder = 'Ask anything';
      };
      r.readAsDataURL(new Blob(audioChunks, { type: mime }));
    };
    mediaRecorder.start(); recStatus.textContent = 'Recording...'; showRec(true);
  } catch (e) { showRec(false); alert('Allow Microphone in Android Settings > Apps > DL. X.'); }
};
if (recCancel) recCancel.onclick = () => { recCancelled = true; showRec(false); if (mediaRecorder && mediaRecorder.state !== 'inactive') mediaRecorder.stop(); };
if (recDone) recDone.onclick = () => { showRec(false); if (mediaRecorder && mediaRecorder.state !== 'inactive') mediaRecorder.stop(); };

form.onsubmit = async e => {
  e.preventDefault(); const text = input.value.trim(), img = attachedImage; if (!text && !img) return;
  const t = getCurrentThread(); if (t.messages.length === 0 && text) { t.title = text.slice(0, 32); renderThreads(); }
  t.messages.push({ role: 'user', text, image: img }); saveThreads(); appendMessage('user', text, img);
  input.value = ''; attachedImage = null; previewBar.style.display = 'none'; updateSendState();
  const typing = document.createElement('div'); typing.className = 'msg ai typing'; typing.innerHTML = '<span></span><span></span><span></span>';
  chat.appendChild(typing); chat.scrollTop = chat.scrollHeight;
  try {
    const res = await fetch('/ask', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ history: t.messages.slice(-10), persona: personaSelect.value }) });
    const d = await res.json(); typing.remove();
    const reply = d.reply || d.error || 'No response.';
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
  const msg = document.getElementById('fb-text').value.trim(), st = document.getElementById('fb-status'); if (!msg) return;
  st.textContent = 'Sending...';
  const res = await fetch('/feedback', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ message: msg }) });
  const d = await res.json(); st.textContent = d.ok ? 'Sent!' : 'Failed.'; if (d.ok) document.getElementById('fb-text').value = '';
};
renderThreads(); renderChat();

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
    persona_key = data.get("persona", "general")
    system_prompt = PERSONAS.get(persona_key, PERSONAS["general"])

    if not user_history:
        single_msg = data.get("message", "")
        if not single_msg:
            return jsonify({"reply": "Error: Please refresh the page and try again."})
        user_history = [{"role": "user", "parts": [{"text": single_msg}]}]

    response = requests.post(
        GEMINI_URL,
        headers={"Content-Type": "application/json", "x-goog-api-key": api_key},
        json={
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": user_history
        }
    )

    if response.status_code == 200:
        reply = response.json()["candidates"][0]["content"]["parts"][0]["text"]
        return jsonify({"reply": reply})
    else:
        return jsonify({"reply": f"Error {response.status_code}: {response.text}"})

def make_png(size):
    rows = []
    for y in range(size):
        ny = y / size
        row = bytearray([0])
        for x in range(size):
            nx = x / size
            black = False
            if 0.25 <= ny <= 0.75 and 0.27 <= nx <= 0.35:
                black = True
            if 0.25 <= ny <= 0.33 and 0.27 <= nx <= 0.48:
                black = True
            if 0.67 <= ny <= 0.75 and 0.27 <= nx <= 0.48:
                black = True
            dx = (nx - 0.47) / 0.21
            dy = (ny - 0.50) / 0.25
            r2 = dx * dx + dy * dy
            if nx >= 0.47 and 0.38 <= r2 <= 1.0:
                black = True
            if 0.35 <= ny <= 0.65 and 0.39 <= nx <= 0.46:
                black = True
            if 0.67 <= ny <= 0.75 and 0.52 <= nx <= 0.74:
                black = True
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
        "name": "DL. SpaceX",
        "short_name": "DL. X",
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

@app.route("/ping")
def ping():
    return "ok", 200


@app.route("/transcribe", methods=["POST"])
def transcribe():
    if not api_key: return jsonify({"error": "Missing API key"}), 500
    d = request.get_json() or {}
    b64 = d.get("audio", "").split(",")[-1]
    mime = d.get("mime", "audio/webm")
    if not b64: return jsonify({"error": "No audio"}), 400
    p = {"contents": [{"role": "user", "parts": [{"text": "Transcribe accurately. Return ONLY spoken words."}, {"inline_data": {"mime_type": mime, "data": b64}}]}]}
    r = requests.post(f"{GEMINI_URL}?key={api_key}", json=p, timeout=30).json()
    if "candidates" in r: return jsonify({"text": r["candidates"][0]["content"]["parts"][0]["text"].strip()})
    return jsonify({"error": r.get("error", {}).get("message", "Error")}), 400

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
