import os
import requests
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    print("ERROR: GEMINI_API_KEY not found in .env!")
    exit()

host = ".".join(["generativelanguage", "googleapis", "com"])
path = "/v1beta/models/gemini-3.5-flash-lite:generateContent"
url = "https://" + host + path

print("Gemini AI ready! Type 'quit' to exit.\n")

while True:
    user_input = input("You: ")
    if user_input.lower() in ["quit", "exit"]:
        break

    response = requests.post(
        url,
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": api_key
        },
        json={
            "contents": [{"parts": [{"text": user_input}]}]
        }
    )

    if response.status_code == 200:
        data = response.json()
        reply = data["candidates"][0]["content"]["parts"][0]["text"]
        print(f"\nGemini: {reply}\n")
    else:
        print(f"\nError {response.status_code}: {response.text}\n")
