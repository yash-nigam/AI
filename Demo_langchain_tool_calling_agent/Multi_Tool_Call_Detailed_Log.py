"""
Langchain Version V1 - Agents (multiple tools + visible tool calls)

Teaching idea: give the agent SEVERAL tools, then SHOW what it does internally.
For each question the agent: reads the tools -> decides which to call ->
calls it -> reads the result -> writes a final answer. The step trace below
makes that loop visible so students can see the function calls happen.

DETAILED LOG version of Multi_Tool_Call.py. The trace shows:
  1. Turn numbers   -> an agent is just a loop; each "Turn" is one LLM call.
  2. Ownership      -> [LLM decision] = the model only RETURNS a tool request
                       (JSON); [LOCAL exec] = OUR Python runs the function.
  3. Grouping       -> tool calls are listed under the turn that asked for
                       them, so parallel (same turn) vs sequential (later
                       turn) calls are obvious.
  4. finish_reason  -> tool_calls = loop continues; stop = loop exits.
  +  messages_in_context -> the LLM has no memory; the whole growing history
                       is resent on every turn.

NOTE on the OpenAI 429 ('insufficient_quota'): billing state, not a bug.
PROVIDER="groq" (free) keeps you teaching without OpenAI credits.
"""

# ---------------------------------------------------------------------------
# True  -> ALSO print execution details: agent graph, nodes, tools (at start,
#          via agent_execution_details.py) and the model's reasoning inside
#          each turn of the log
# False -> print only the turn-by-turn log below
# ---------------------------------------------------------------------------
SHOW_EXECUTION_DETAILS = True

if SHOW_EXECUTION_DETAILS:
    import agent_execution_details as details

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

# Tighter prompt: force the model to actually state the result so we don't
# get vague answers like "that's the current weather".
SYSTEM_PROMPT = (
    "You are a helpful assistant. Use the available tools when needed. "
    "Always state the final result clearly and completely in your answer."
)

agent = create_agent(
    model=MODEL,
    tools=TOOLS,
    system_prompt=SYSTEM_PROMPT,
)


# ---------------------------------------------------------------------------
# Run a question and show the agent loop turn by turn.
#
# response["messages"] is the full conversation the agent built:
#   HumanMessage -> AIMessage(tool_calls) -> ToolMessage(s) -> AIMessage ...
# Every AIMessage is one LLM call (one "Turn"). The ToolMessages after it are
# the results of OUR Python running the tools that turn asked for; each one
# points back to its request through tool_call_id.
# ---------------------------------------------------------------------------
def _print_reasoning(text: str) -> None:
    """Print the model's reasoning, one indented line per sentence block."""
    lines = [line.strip() for line in text.strip().splitlines() if line.strip()]
    for i, line in enumerate(lines):
        prefix = "  [LLM thinking]  " if i == 0 else "                  "
        print(f"{prefix}{line}")


def ask(question: str, show_steps: bool = True) -> None:
    response = agent.invoke({"messages": [{"role": "user", "content": question}]})
    messages = response["messages"]

    print(f"\n{'=' * 70}")
    print(f"Q: {question}")
    print('=' * 70)

    if show_steps:
        # Provider tool-call ids are long and random; give them short labels
        # (call_1, call_2, ...) so requests and results are easy to match up.
        short_id = {}
        turn = 0

        for index, msg in enumerate(messages):
            if msg.type == "ai":
                turn += 1
                # Messages that came BEFORE this AIMessage = what was sent to
                # the LLM on this turn (plus the system prompt).
                header = f"── Turn {turn} (LLM Call) "
                print(f"\n  {header.ljust(52, '─')}")
                print(f"  [context]       messages_in_context={index} (+ system prompt)")

                # The model's own reasoning for this turn (only some models,
                # e.g. gpt-oss on Groq, return it).
                reasoning = msg.additional_kwargs.get("reasoning_content")
                if SHOW_EXECUTION_DETAILS and reasoning:
                    _print_reasoning(reasoning)

                finish = msg.response_metadata.get("finish_reason", "unknown")
                calls = msg.tool_calls
                if calls:
                    kind = f"{len(calls)} parallel calls" if len(calls) > 1 else "1 call"
                    print(f"  [LLM decision]  finish_reason={finish} ({kind})")
                    for tc in calls:
                        short_id[tc["id"]] = f"call_{len(short_id) + 1}"
                        call_text = f"→ {tc['name']}({tc['args']})"
                        print(f"    {call_text.ljust(46)} [id: {short_id[tc['id']]}]")
                else:
                    print(f"  [LLM decision]  finish_reason={finish} (final answer ready)")

            elif msg.type == "tool":
                label = short_id.get(msg.tool_call_id, msg.tool_call_id)
                print(f"  [LOCAL exec]    {label} → {msg.name}: {msg.content}")

        print()
        print(f"  Total LLM calls: {turn}")

    print(f"\nA: {messages[-1].content}")


# ---------------------------------------------------------------------------
# Demo
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    if SHOW_EXECUTION_DETAILS:
        # Agent object, its nodes, the 5 tools and the detailed graph.
        details.print_agent_details(agent, MODEL, SYSTEM_PROMPT)
    ask("What is the weather like in New York?")          # -> get_weather
    ask("What is 25 multiplied by 4?")                     # -> multiply
    ask("What is 137 plus 568?")                           # -> add
    ask("What is the population of Bangalore?")            # -> get_population
    ask("What's the weather in Tokyo, and what is 12 times 12?")  # -> two tools
    ask("Who wrote the play Romeo and Juliet?")   # -> no tool needed