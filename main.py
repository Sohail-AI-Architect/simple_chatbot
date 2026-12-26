import os
from pathlib import Path

import chainlit as cl
from dotenv import load_dotenv
from openai import AsyncOpenAI

# 1. Load API Key from .env
load_dotenv(Path(__file__).with_name(".env"), override=False, interpolate=False)
gemini_key = os.getenv("GEMINI_API_KEY", "").strip()

if not gemini_key:
    raise ValueError("❌ GEMINI_API_KEY not found in .env")

# 2. Initialize Gemini client (OpenAI-compatible)
client = AsyncOpenAI(
    api_key=gemini_key,
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
    timeout=30,
)


# 3. Chainlit bot starts
@cl.on_chat_start
async def on_chat_start():
    await cl.Message(content="👋 Mera Chatbot.").send()


# 4. Handle user message
@cl.on_message
async def on_message(message: cl.Message):
    if not message.content.strip():
        await cl.Message(content="Please enter a message.").send()
        return
    try:
        response = await client.chat.completions.create(
            model="gemini-2.0-flash",
            messages=[{"role": "user", "content": message.content}],
        )
        content = response.choices[0].message.content
    except Exception:  # noqa: BLE001 - keep all SDK exceptions inside the provider boundary.
        # Never send raw provider details to the chat.
        content = None
    await cl.Message(
        content=content or "The assistant is temporarily unavailable. Please try again."
    ).send()
