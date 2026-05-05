# Linq AI Assistant

This application lets users chat with **Google Gemini** over **iMessage and SMS** using **[Linq](https://linqapp.com/)** as the bridge. Incoming Linq webhooks are handled by a small **FastAPI** service that calls Gemini and sends replies back through Linq.

## Demo

- [Screen recording of demo](https://drive.google.com/file/d/13fBJsSj9I9bRiLs5aOjysfW1SqVCcl3R/view?usp=sharing)

- [Loom explanation video](https://www.loom.com/share/fd34b93f7e2046768cdb8d536190c0da)

## Requirements

- **Python 3.9+** (virtualenv recommended)

## Prerequisites

- A [Google Gemini API key](https://ai.google.dev/gemini-api/docs/api-key)
- A [Linq](https://linqapp.com) account with a phone number and API key
- [ngrok](https://ngrok.com) (or similar) for local development, so Linq can reach your machine over HTTPS

## Flow

1. Linq receives a text to the configured number and sends an HTTP `POST` to `/webhook` with JSON.
2. The webhook handler checks that `event_type` is `message.received`. Other events are ignored.
3. The handler parses the body for the sender address and message text. If parsing fails, the request is ignored and no reply is sent.
4. For a valid message, the handler asks **Google Gemini** for a reply:
   - If the text is **`clear`** (trimmed, any case), `content.json` is wiped, Gemini is not called, and a short confirmation is returned. That turn is not appended to the file.
   - Otherwise the new user message is saved, the full conversation is read from disk and sent to Gemini, the model’s answer is saved, and that answer is what gets sent back.
5. The reply is sent through Linq’s API from the configured outbound number to the original sender.

## Limitations

- Chat history is a **single** `content.json` file for the process: every sender shares the same thread on that deployment.

## Environment variables

Create a `.env` file in the project root. The app loads it via `python-dotenv`.

| Variable | Description |
|----------|-------------|
| `LINQ_API_KEY` | Linq API key |
| `LINQ_PHONE_NUMBER` | Your Linq number used as the sender when creating outbound chats |
| `GEMINI_API_KEY` | Google Gemini API key |

## Setup

1. Clone this repository.
2. Create a virtual environment: `python3 -m venv .venv`
3. Activate it: `source .venv/bin/activate`
4. Install dependencies: `pip3 install -r requirements.txt`
5. Add your `.env` file with the variables above.

## Run locally

```bash
fastapi dev
ngrok http 8000
```

Expose the service with a public HTTPS URL: ngrok, then point Linq’s webhook to:

`https://<your-host>/webhook`

## Design decisions

- Chat history is stored in `content.json` so Gemini can use prior messages as context.
- Webhook payload parsing targets the **2026-02-03** Linq webhook payload shape.
- Webhook signature verification is not implemented in this version; it would be added before production.

## Future improvements

- Per-user chat history backed by Redis, Postgres, or similar.
- Webhook signature verification.
- Support for image and other media messages.
