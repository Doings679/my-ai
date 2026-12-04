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
