# TXON Task 04 - Rule-Based AI Assistant with Basic Utilities

An interactive chatbot that combines a **rule-based layer** with an **LLM fallback layer**:

- **Math** — "calculate 2 + 3 * 4" or "calc sqrt(16)" → handled by a local `calculator()` helper (safe, input-whitelisted `eval`)
- **Weather** — "weather in mumbai" → handled by a local `weather_lookup()` mock helper
- **Time** — "what time is it?" → handled by a local `get_current_time()` helper
- **Everything else** — routed to Google Gemini with the last 5 exchanges kept in memory, so the chat feels continuous

The program prints clear status updates (`[helper] calling ...` / `[llm] asking Gemini...`) so you can see which layer handled each message.

## Setup

1. Install dependencies:
   ```
   pip install -r requirements.txt
   ```
2. Get a free API key from [Google AI Studio](https://aistudio.google.com/apikey)
3. Set your key — either:
   - **Option A (easiest):** copy `.env.example` to `.env`, paste your key in
   - **Option B:** set the environment variable:
     ```
     set GEMINI_API_KEY=your_key        (cmd)
     $env:GEMINI_API_KEY="your_key"     (PowerShell)
     ```

## Run

```
python main.py
```

Example session:

```
You: calculate 2 + 3 * 4
  [helper] calling calculator('...')

Assistant: 2 + 3 * 4 = 14
-------------------------------------------------------

You: weather in delhi
  [helper] calling weather_lookup('delhi')

Assistant: Delhi: 24°C, partly cloudy, humidity 55%.
-------------------------------------------------------

You: what's a fun fact about space?
  [llm] asking Gemini...

Assistant: Space is completely silent...
-------------------------------------------------------

You: what did I just ask you?
  [llm] asking Gemini...

Assistant: You asked me for a fun fact about space!
-------------------------------------------------------
```

Type `help` in the chat for available commands, `quit` to exit.

## Tech stack

Python, Google AI Studio (Gemini 3.8 Flash API), regex-based intent routing, local helper functions, chat memory
