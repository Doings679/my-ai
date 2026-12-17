from flask import Blueprint, request, jsonify, render_template
from database import list_threads, get_thread_history, save_message, delete_thread
from gemini_service import ask_gemini
from config import WEB3FORMS_KEY

bp = Blueprint("main", __name__)


@bp.route("/")
def index():
    return render_template("index.html", web3forms_key=WEB3FORMS_KEY)


@bp.route("/api/threads", methods=["GET"])
def api_list_threads():
    return jsonify({"threads": list_threads()})


@bp.route("/api/threads/<thread_id>", methods=["GET"])
def api_get_thread(thread_id):
    history = get_thread_history(thread_id)
    return jsonify({"history": history})


@bp.route("/api/threads/<thread_id>", methods=["DELETE"])
def api_delete_thread(thread_id):
    delete_thread(thread_id)
    return jsonify({"status": "deleted"})


@bp.route("/chat", methods=["POST"])
def chat():
    data = request.get_json(force=True)
    thread_id = str(data.get("thread_id", "default"))
    persona = data.get("persona", "general")
    user_parts = data.get("user_parts", [])
    title = data.get("title", "New Chat")[:40]

    if not user_parts:
        return jsonify({"reply": "Error: Empty message."}), 400

    save_message(thread_id, title, persona, "user", user_parts)
    full_history = get_thread_history(thread_id)

    reply_text = ask_gemini(full_history, persona=persona)
    ai_parts = [{"text": reply_text}]

    if not reply_text.startswith("Error"):
        save_message(thread_id, title, persona, "model", ai_parts)

    return jsonify({"reply": reply_text})
