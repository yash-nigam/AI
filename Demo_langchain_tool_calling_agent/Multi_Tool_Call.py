"""
Langchain Version V1 - Agents (multiple tools + visible tool calls)

Teaching idea: give the agent SEVERAL tools, then SHOW what it does internally.
For each question the agent: reads the tools -> decides which to call ->
calls it -> reads the result -> writes a final answer. The step trace below
makes that loop visible so students can see the function calls happen.

NOTE on the OpenAI 429 ('insufficient_quota'): billing state, not a bug.
PROVIDER="groq" (free) keeps you teaching without OpenAI credits.
"""

# Use the Windows certificate store for HTTPS (fixes CERTIFICATE_VERIFY_FAILED
# when antivirus / a proxy inspects traffic).
import truststore
truststore.inject_into_ssl()

import langchain
print("LangChain version:", langchain.__version__)

# ---------------------------------------------------------------------------
# Load environment / API keys
# ---------------------------------------------------------------------------
import os
from dotenv import load_dotenv, find_dotenv

load_dotenv(find_dotenv(), override=True)

# ---------------------------------------------------------------------------
# Pick your provider here.
# ---------------------------------------------------------------------------
# "groq"   -> free + fast.  Key: https://console.groq.com      (GROQ_API_KEY)
# "gemini" -> free tier.    Key: https://aistudio.google.com   (GOOGLE_API_KEY)
# "openai" -> needs billing/credits set up.                    (OPENAI_API_KEY)
PROVIDER = "groq"

if PROVIDER == "groq":
    # Groq model ids like "openai/gpt-oss-120b" need the "groq:" prefix so
    # LangChain knows which provider to use.
    MODEL = f"groq:{os.getenv('GROQ_MODEL', 'openai/gpt-oss-120b')}"
    REQUIRED_KEY = "GROQ_API_KEY"
elif PROVIDER == "gemini":
    MODEL = "google_genai:gemini-2.0-flash"
    REQUIRED_KEY = "GOOGLE_API_KEY"
else:  # openai
    MODEL = "openai:gpt-4o-mini"
    REQUIRED_KEY = "OPENAI_API_KEY"

key = os.environ.get(REQUIRED_KEY)
if not key:
    raise SystemExit(
        f"{REQUIRED_KEY} not found in environment. "
        f"Add it to your .env for provider '{PROVIDER}'."
    )
print(f"Provider={PROVIDER}  Model={MODEL}  Key={key[:6]}...{key[-4:]}")

# ---------------------------------------------------------------------------
# Tools
#   1. Type hints (city: str)  -> tell the model what arguments to pass
#   2. The docstring           -> tells the model WHEN to use this tool
# ---------------------------------------------------------------------------

import json
import urllib.parse
import urllib.request


def _fetch_json(url: str, params: dict) -> dict:
    """GET a URL with query params and return the parsed JSON response."""
    full_url = f"{url}?{urllib.parse.urlencode(params)}"
    with urllib.request.urlopen(full_url, timeout=10) as resp:
        return json.loads(resp.read().decode("utf-8"))


def get_city_coordinates(city: str) -> str:
    """Look up the latitude and longitude of a city by its name.

    Use this FIRST whenever you need a city's location, for example before
    calling get_weather, which needs latitude and longitude, not a city name.
    If the city is not found, call this again with its official name
    (e.g. "Bengaluru" instead of "Bangalore").

    Args:
        city: Name of the city, e.g. "Tokyo" or "New York".
    """
    data = _fetch_json(
        "https://geocoding-api.open-meteo.com/v1/search",
        {"name": city, "count": 1},
    )
    results = data.get("results")
    if not results:
        return f"Could not find coordinates for '{city}'."
    place = results[0]
    return (
        f"{place['name']}, {place.get('country', '')}: "
        f"latitude={place['latitude']}, longitude={place['longitude']}"
    )


def get_weather(latitude: float, longitude: float) -> str:
    """Get the live current weather (temperature and wind speed) at a location.

    Needs latitude and longitude. If you only have a city name, call
    get_city_coordinates first to get them.

    Args:
        latitude: Latitude of the location in decimal degrees, e.g. 35.6895.
        longitude: Longitude of the location in decimal degrees, e.g. 139.6917.
    """
    data = _fetch_json(
        "https://api.open-meteo.com/v1/forecast",
        {
            "latitude": latitude,
            "longitude": longitude,
            "current": "temperature_2m,wind_speed_10m",
        },
    )
    current = data.get("current")
    if not current:
        return f"Could not get weather for latitude={latitude}, longitude={longitude}."
    units = data.get("current_units", {})
    return (
        f"Current weather at ({latitude}, {longitude}) as of {current['time']}: "
        f"temperature {current['temperature_2m']}{units.get('temperature_2m', '')}, "
        f"wind speed {current['wind_speed_10m']} {units.get('wind_speed_10m', '')}"
    )


def add(a: float, b: float) -> float:
    """Add two numbers together."""
    return a + b


def multiply(a: float, b: float) -> float:
    """Multiply two numbers together."""
    return a * b


def get_population(city: str) -> str:
    """Get the population of a city by its name (live data from Open-Meteo).

    If no population is found, call this again with the city's official name
    (e.g. "Bengaluru" instead of "Bangalore").

    Args:
        city: Name of the city, e.g. "Bangalore" or "London".
    """
    data = _fetch_json(
        "https://geocoding-api.open-meteo.com/v1/search",
        {"name": city, "count": 5},
    )
    results = data.get("results")
    if not results:
        return f"Could not find the city '{city}'."
    # A name can match several places (e.g. "Bangalore" also matches a small
    # town with no population data), so pick the most populous match.
    place = max(results, key=lambda p: p.get("population") or 0)
    population = place.get("population")
    if population is None:
        return f"No population data available for {place['name']}."
    return f"The population of {place['name']}, {place.get('country', '')} is {population:,}."


TOOLS = [get_city_coordinates, get_weather, add, multiply, get_population]

# ---------------------------------------------------------------------------
# Build the agent
# ---------------------------------------------------------------------------
from langchain.agents import create_agent

agent = create_agent(
    model=MODEL,
    tools=TOOLS,
    # Tighter prompt: force the model to actually state the result so we don't
    # get vague answers like "that's the current weather".
    system_prompt=(
        "You are a helpful assistant. Use the available tools when needed. "
        "Always state the final result clearly and completely in your answer."
    ),
)


# ---------------------------------------------------------------------------
# Run a question and (optionally) show every tool call + tool result.
# ---------------------------------------------------------------------------
def ask(question: str, show_steps: bool = True) -> None:
    response = agent.invoke({"messages": [{"role": "user", "content": question}]})
    print(f"\nQ: {question}")

    if show_steps:
        for msg in response["messages"]:
            # The AI decided to call one or more tools
            if msg.type == "ai" and getattr(msg, "tool_calls", None):
                for tc in msg.tool_calls:
                    print(f"   [tool call]   {tc['name']}({tc['args']})")
            # A tool returned its result
            elif msg.type == "tool":
                print(f"   [tool result] {msg.content}")

    print(f"A: {response['messages'][-1].content}")


# ---------------------------------------------------------------------------
# Demo
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    ask("What is the weather like in New York?")          # -> get_weather
    ask("What is 25 multiplied by 4?")                     # -> multiply
    ask("What is 137 plus 568?")                           # -> add
    ask("What is the population of Bangalore?")            # -> get_population
    ask("What's the weather in Tokyo, and what is 12 times 12?")  # -> two tools
    ask("Who wrote the play Romeo and Juliet?")   # -> no tool needed