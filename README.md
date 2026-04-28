# WhatsApp Chat API Simulation

A fast and lightweight backend simulating a WhatsApp conversational agent routing system using FastAPI, LangChain, and Ollama (`gemma3:4b`).

## Requirements

- Python 3.10+
- [Ollama](https://ollama.com/) (running locally)

## Installation & Setup

1. **Clone and setup the environment:**
   ```bash
   python -m venv venv
   # Windows: .\venv\Scripts\activate
   # Mac/Linux: source venv/bin/activate
   pip install fastapi uvicorn pydantic python-dotenv langchain-core langchain-ollama
   ```

2. **Setup the LLM via Ollama:**
   Ensure Ollama is installed and running on your system, then pull the `gemma3:4b` model:
   ```bash
   ollama run gemma3:4b
   ```
   *(You can press `Ctrl+D` to exit the interactive prompt, but ensure the Ollama server remains active in the background).*

3. **Configure Environment Variables:**
   Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   # Edit .env and set your preferred BEARER_TOKEN
   ```

4. **Start the Application:**
   ```bash
   uvicorn main:app --reload
   ```

   The server will start on `http://127.0.0.1:8000`

---

## API Endpoints & `curl` Examples

### 1. `POST /webhook/whatsapp` (Requires Authentication)

This endpoint simulates receiving a message from the WhatsApp Business API. It requires a `Bearer` token in the `Authorization` header.

```bash
curl -X POST "http://127.0.0.1:8000/webhook/whatsapp" \
     -H "Content-Type: application/json" \
     -H "Authorization: Bearer your_super_secret_token_here" \
     -d '{
           "event_id": "unique-msg-id-12345",
           "user_id": "+1234567890",
           "message": "Hi, I have a problem with my order."
         }'
```

**Note:** If you send the exact same `event_id` again, the server will reject it with a `409 Conflict`.

### 2. `POST /simulate` (No Auth Needed)

This is a developer convenience endpoint to test the LLM agents without needing to generate HTTP headers or `event_id` variables manually.

```bash
curl -X POST "http://127.0.0.1:8000/simulate" \
     -H "Content-Type: application/json" \
     -d '{
           "user_id": "demo_user",
           "message": "What is the price of the pro plan?"
         }'
```

### 3. `GET /sessions`

Retrieves all recorded chat sessions sorted by their most recent activity.

```bash
curl -X GET "http://127.0.0.1:8000/sessions"
```

### 4. `GET /sessions/{session_id}/messages`

Lists the entire message history for a specific session (replace `1` with the respective `session_id`).

```bash
curl -X GET "http://127.0.0.1:8000/sessions/1/messages"
```

---

## Architecture & Decisions

- **Routing:** Incoming messages are evaluated for keywords (e.g., "cost", "broken"). Based on these keywords, the process routes traffic to specific agents (Sales, Support, General).
- **SQLite Database:** Utilizing the built-in `sqlite3` without an ORM for maximum speed and least configuration overhead.
- **Fail-safes:** If the local Ollama instance crashes or times out, the backend gracefully catches the omission and falls back to a default friendly message, saving it seamlessly to the database without throwing an HTTP 500 error.
