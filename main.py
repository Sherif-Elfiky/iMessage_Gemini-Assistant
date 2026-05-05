import os
from typing import Any, Optional, Tuple
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from dotenv import load_dotenv
from linq import LinqAPIV3
from pydantic import BaseModel
from google import genai
from store_content import clear_json, load_json, write_to_json

load_dotenv()

app = FastAPI()

linq_client = LinqAPIV3(api_key=os.environ["LINQ_API_KEY"])
gemini_client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
linq_phone = os.environ["LINQ_PHONE_NUMBER"]


class MessageRequest(BaseModel):
    to: str
    message: str

# update content.json with the users new chats and model replies
async def get_ai_response(user_message: str) -> str:
    if user_message.strip().lower() == "clear":
        clear_json()
        return "Conversation cleared."

    write_to_json("user", user_message)

    history = load_json()
    contents = [
        {"role": m["role"], "parts": [{"text": m["message"]}]}
        for m in history
    ]

    response = await gemini_client.aio.models.generate_content(
        model="gemini-2.5-flash",
        contents=contents,
    )
    reply = response.text

    write_to_json("model", reply)
    return reply

#extracts only the text from an incoming message
def _text_from_parts(parts: list) -> str:
    chunks = []
    for p in parts:
        if isinstance(p, dict) and p.get("type") == "text" and p.get("value"):
            chunks.append(p["value"])
    return " ".join(chunks).strip()

# Extracts (sender_phone, message_text) from the Linq webhook payload, returns None if unparseable
def parse_incoming_sms(body: dict[str, Any]) -> Optional[Tuple[str, str]]:
    data = body.get("data")
    if not isinstance(data, dict):
        return None

    if "sender_handle" in data and "parts" in data:
        handle_obj = data["sender_handle"]
        if not isinstance(handle_obj, dict):
            return None
        sender = handle_obj.get("handle")
        text = _text_from_parts(data.get("parts") or [])
        if sender and text:
            return (sender, text)
        return None

# send message back to user
@app.post("/send")
async def send_message(payload: MessageRequest):
    try:
        linq_client.chats.create(
            from_=linq_phone,
            to=[payload.to],
            message={"parts": [{"type": "text", "value": payload.message}]}
        )
        return {"status": "ok"}
    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})


# watch for incoming messages
@app.post("/webhook")
async def webhook(request: Request):
    try:
        body = await request.json()

        if body.get("event_type") != "message.received":
            return {"status": "ignored"}

        parsed = parse_incoming_sms(body)
        if not parsed:
            return {"status": "ignored"}

        sender, user_message = parsed

        reply = await get_ai_response(user_message)

        await send_message(MessageRequest(to=sender, message=reply))

        return {"status": "ok"}

    except Exception as e:
        return JSONResponse(status_code=500, content={"error": str(e)})
