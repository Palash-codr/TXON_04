"""
TXON Task 04 - Rule-Based AI Assistant with Basic Utilities
An interactive chatbot that:
  • routes math / weather / time requests to local helper functions (rule-based layer)
  • falls back to Google Gemini for general conversation
  • keeps the last few exchanges in memory so the chat feels continuous

Run: python main.py
API key: set GEMINI_API_KEY env var (or put it in a .env file)
"""

import datetime
import math
import os
import re
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv
from google import genai
from google.genai import types

# ─────────────────────────────────────────────
# CONFIGURATION
# ─────────────────────────────────────────────

load_dotenv()

API_KEY = os.environ.get("GEMINI_API_KEY", "YOUR_API_KEY_HERE")
MODEL_NAME = "gemini-3.8-flash"
MEMORY_SIZE = 5  # how many recent exchanges to remember

client = genai.Client(api_key=API_KEY)

SYSTEM_PROMPT = (
    "You are a friendly assistant that can also do simple utilities. "
    "If the user asks you to calculate something, check the weather, or tell the "
    "time, say that you have handled it with your built-in tools. For everything "
    "else, answer in a helpful and conversational way. Keep answers short."
)

BANNER = """\
=====================================================
  TXON Task 04 - Rule-Based AI Assistant
=====================================================
Try things like:
  • calculate 2 + 3 * 4
  • weather in mumbai
  • what time is it?
  • any other question you like (answered by Gemini)

Type 'quit' to exit, 'help' to see commands.
"""


# ─────────────────────────────────────────────
# 1. HELPER (UTILITY) FUNCTIONS
# ─────────────────────────────────────────────

SAFE_FUNCS = {"sqrt": math.sqrt, "abs": abs, "min": min, "max": max}
SAFE_CHARS = set("0123456789.+-*/% ()") | set("abcdefghijklmnopqrstuvwxyz")


def calculator(expression: str) -> str:
    """Evaluate a math expression like '2 + 3 * 4' or 'sqrt(16)'."""
    expr = expression.strip()
    if not expr:
        return "Please give me an expression, e.g. 'calculate 2 + 2'."
    if not all(ch in SAFE_CHARS for ch in expr.lower()):
        return "I can only handle basic math: + - * / % () and sqrt(), abs(), min(), max()."
    try:
        result = eval(expr, {"__builtins__": {}}, SAFE_FUNCS)  # noqa: S307 - inputs are character-whitelisted
        return f"{expression} = {result}"
    except ZeroDivisionError:
        return "You can't divide by zero!"
    except Exception:
        return "I couldn't evaluate that expression. Try something simpler, like '2 + 2 * 3'."


MOCK_WEATHER = {
    "delhi":     {"temp_c": 24, "condition": "Partly cloudy", "humidity": 55},
    "mumbai":    {"temp_c": 31, "condition": "Humid and overcast", "humidity": 80},
    "kolkata":   {"temp_c": 30, "condition": "Light rain", "humidity": 75},
    "london":    {"temp_c": 9,  "condition": "Light rain", "humidity": 88},
    "new york":  {"temp_c": 2,  "condition": "Snow showers", "humidity": 70},
    "tokyo":     {"temp_c": 11, "condition": "Clear and cold", "humidity": 60},
}


def weather_lookup(city: str) -> str:
    """Look up the (mock) weather for a city."""
    c = city.lower().strip()
    if c not in MOCK_WEATHER:
        known = ", ".join(sorted(MOCK_WEATHER))
        return f"I don't have weather data for '{city}'. Cities I know: {known}."
    w = MOCK_WEATHER[c]
    return f"{city.title()}: {w['temp_c']}°C, {w['condition'].lower()}, humidity {w['humidity']}%."


def get_current_time() -> str:
    """Return the current date and time."""
    return datetime.datetime.now().strftime("%A, %d %B %Y - %I:%M %p")


# ─────────────────────────────────────────────
# 2. RULE-BASED INTENT ROUTING
# ─────────────────────────────────────────────

def route_intent(user_msg: str) -> Optional[str]:
    """
    Check whether the message matches one of our helper-function rules.
    Returns the assistant's answer, or None if it's not a rule match
    (in which case the LLM gets a chance to answer).
    """
    m = user_msg.lower().strip()

    # Time: "what time is it", "what is the date", "today's date"
    # (checked before calculator so 'what is the date' lands here)
    if re.search(r"\b(time|date|today)\b", m) and len(m) <= 40:
        print("  [helper] calling get_current_time()")
        return get_current_time()

    # Calculator: "calculate 2+2", "calc 2+2", "what is 2+2"
    calc_match = re.match(r"^(?:calculate|calc|what is|solve)\s+(.+)$", m)
    if calc_match and re.search(r"\d", calc_match.group(1)):
        expr = calc_match.group(1)
        print("  [helper] calling calculator('...')")
        return calculator(expr)

    # Weather: "weather in mumbai", "weather for delhi", "weather mumbai"
    wx_match = re.match(r"^weather\s+(?:in|for|at)?\s*(.+)$", m)
    if wx_match:
        city = wx_match.group(1).strip()
        print(f"  [helper] calling weather_lookup('{city}')")
        return weather_lookup(city)

    return None  # not a rule match → let the LLM handle it


# ─────────────────────────────────────────────
# 3. LLM LAYER (with chat memory)
# ─────────────────────────────────────────────

history: List[Dict[str, str]] = []  # entries: {"role": "user"/"model", "text": "..."}


def build_contents(user_msg: str):
    """Build the Gemini message list from memory + the new user message."""
    contents = [
        types.Content(role=item["role"], parts=[types.Part.from_text(text=item["text"])])
        for item in history[-MEMORY_SIZE:]
    ]
    contents.append(types.Content(role="user", parts=[types.Part.from_text(text=user_msg)]))
    return contents


def llm_answer(user_msg: str) -> str:
    """Send recent memory + the new message to Gemini and return its reply."""
    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=build_contents(user_msg),
        config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT),
    )
    reply = response.text or "(The model returned an empty response.)"

    # Update memory (keep it bounded)
    history.append({"role": "user", "text": user_msg})
    history.append({"role": "model", "text": reply})
    if len(history) > MEMORY_SIZE * 2:
        del history[: -MEMORY_SIZE * 2]
    return reply


# ─────────────────────────────────────────────
# 4. INTERACTIVE LOOP
# ─────────────────────────────────────────────

def main():
    print(BANNER)

    while True:
        try:
            user_msg = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if not user_msg:
            continue
        if user_msg.lower() in ("quit", "exit", "q"):
            print("Goodbye!")
            break
        if user_msg.lower() == "help":
            print(BANNER)
            continue

        # 1) Try the rule-based layer first
        answer = route_intent(user_msg)

        # 2) Fall back to the LLM
        if answer is None:
            print("  [llm] asking Gemini...")
            answer = llm_answer(user_msg)

        print(f"\nAssistant: {answer}")
        print("-" * 55)


if __name__ == "__main__":
    main()
