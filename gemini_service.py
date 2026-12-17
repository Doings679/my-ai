import requests
from config import GEMINI_API_KEY, GEMINI_URL, PERSONAS


def ask_gemini(history, persona="general"):
    if not GEMINI_API_KEY or GEMINI_API_KEY == "YOUR_ACTUAL_GEMINI_KEY":
        return "Error: GEMINI_API_KEY is missing in your .env file."

    system_prompt = PERSONAS.get(persona, PERSONAS["general"])

    payload = {
        "system_instruction": {
            "parts": [{"text": system_prompt}]
        },
        "contents": history
    }

    try:
        res = requests.post(
            GEMINI_URL,
            headers={
                "Content-Type": "application/json",
                "x-goog-api-key": GEMINI_API_KEY
            },
            json=payload,
            timeout=60
        )
        if res.status_code == 200:
            data = res.json()
            return data["candidates"][0]["content"]["parts"][0]["text"]
        return f"Error {res.status_code}: {res.text}"
    except Exception as e:
        return f"Error connecting to Gemini: {str(e)}"
