# LangChain Tool-Calling Agents

How to make an agent call functions (tools) — first a single tool, then
multiple tools — using LangChain v1's `create_agent`.

The key idea: **we never tell the agent which function to call.** We only give
it a list of tools and a question. The **LLM decides** whether a tool is needed,
which one, and with what arguments.

---

## Setup

1. Install the libraries:
   ```
   pip install -r requirements.txt
   ```
2. Create your `.env` file from the example and fill in your real key:
   ```
   Copy-Item .env.example .env     # Windows (PowerShell)
   cp .env.example .env            # macOS / Linux
   ```
   Only the key for the provider you use is needed (default: Groq, which is free).
3. Run a script:
   ```
   python Single_Tool_Call.py
   python Multi_Tool_Call.py
   python Multi_Tool_Call_Detailed_Log.py
   ```

## Files

| File | What it shows |
|---|---|
| `Single_Tool_Call.py` | An agent with one tool (`get_weather`). Prints whether the LLM made a tool call or answered directly. |
| `Multi_Tool_Call.py` | An agent with several tools, including live internet APIs. |
| `Multi_Tool_Call_Detailed_Log.py` | Same agent, with a turn-by-turn log of what happens inside the agent loop. |
| `agent_execution_details.py` | Helper that prints the agent's graph, nodes and tools. Used when `SHOW_EXECUTION_DETAILS = True`. |
| `.env.example` | Template for your `.env` file with API keys. |

---

## 1. Creating an agent

An agent needs three things: a **model**, a list of **tools**, and a
**system prompt**.

```python
from langchain.agents import create_agent

agent = create_agent(
    model=MODEL,                 # e.g. a Groq model such as gpt-oss or llama
    tools=[get_weather],         # the functions the LLM is allowed to call
    system_prompt=(
        "You are a helpful assistant. Use the available tools when needed. "
        "Always state the final result clearly and completely in your answer."
    ),
)
```

The system prompt tells the model not to invent anything and to state the
final result clearly.

## 2. Asking a question

The `ask` function takes the user's question and calls `agent.invoke` with it,
using the role `user`:

```python
response = agent.invoke(
    {"messages": [{"role": "user", "content": "How is the weather in Lucknow?"}]}
)
```

Notice that nothing here says "call `get_weather`". `agent.invoke` sends the
message (plus the list of tools) to the LLM, and **the LLM decides** whether to
call a tool.

## 3. Reading the response

`response["messages"]` is the whole conversation the agent built. For a
question that needs a tool, it looks like this:

| Message type | Who created it | What it contains |
|---|---|---|
| `human` | You | The question |
| `ai` with `tool_calls` | The LLM | A request to call a tool: the tool's **name** and its **arguments** |
| `tool` | Your Python code | The result of running that tool |
| `ai` (no `tool_calls`) | The LLM | The final answer, written using the tool's result |

To find the tool calls, check each message: is it of type `ai`, and does it
have `tool_calls` inside it? Then loop over `msg.tool_calls`:

```python
for msg in response["messages"]:
    if msg.type == "ai" and msg.tool_calls:
        for tc in msg.tool_calls:
            print(f"[tool call]   {tc['name']}({tc['args']})")
    elif msg.type == "tool":
        print(f"[tool result] {msg.content}")
```

**When no tool is needed** (for example "Who wrote Romeo and Juliet?"), the LLM
answers by itself. The response then has no `ai` message with `tool_calls` and
no `tool` message — just the question and the answer.

## 4. Tool descriptions matter

Every tool needs a **description** (the function's docstring) and **type
hints** on its arguments. The LLM reads them to decide *whether* to call the
tool and *what arguments* to pass. It can only choose from the tools in the
list you give it.

```python
def get_population(city: str) -> str:
    """Get the population of a city by its name (live data from Open-Meteo).

    Args:
        city: Name of the city, e.g. "Bangalore" or "London".
    """
    ...
```

A vague description leads to the wrong tool being called, or none at all.

## 5. Multiple tools

`Multi_Tool_Call.py` gives the agent five tools:

| Tool | Arguments | What it does |
|---|---|---|
| `get_city_coordinates` | `city` | Calls the Open-Meteo Geocoding API to turn a city name into latitude and longitude |
| `get_weather` | `latitude`, `longitude` | Calls the Open-Meteo Forecast API for live temperature and wind speed |
| `get_population` | `city` | Reads the city's population from the Open-Meteo Geocoding API |
| `add` | `a`, `b` | Adds two numbers |
| `multiply` | `a`, `b` | Multiplies two numbers |

`get_weather` now takes coordinates instead of a city name. So for "What is the
weather in New York?" the LLM has to **chain** two tools on its own: first
`get_city_coordinates`, then `get_weather` with the coordinates it got back.

The demo questions try different combinations:

- one question → one tool (`What is 25 multiplied by 4?`)
- one question → two tools in a chain (`What is the weather like in New York?`)
- one question about two things → several tools (`What's the weather in Tokyo, and what is 12 times 12?`)
- one question → no tool at all (`Who wrote the play Romeo and Juliet?`)

## 6. What happens inside the agent (detailed log)

`Multi_Tool_Call_Detailed_Log.py` shows that an agent is really just a loop:

```
  ── Turn 1 (LLM Call) ──────────────────────
  [LLM decision]  finish_reason=tool_calls (1 call)
    → get_city_coordinates({'city': 'Tokyo'})      [id: call_1]
  [LOCAL exec]    call_1 → get_city_coordinates: Tokyo, Japan: latitude=35.6895, ...

  ── Turn 2 (LLM Call) ──────────────────────
  [LLM decision]  finish_reason=tool_calls (1 call)
    → get_weather({'latitude': 35.6895, 'longitude': 139.69171}) [id: call_2]
  [LOCAL exec]    call_2 → get_weather: temperature 5.3°C, wind speed 3.4 km/h

  ── Turn 3 (LLM Call) ──────────────────────
  [LLM decision]  finish_reason=stop (final answer ready)
```

- **Each turn is one LLM call.** The New York question takes 3 calls.
- **The LLM only asks** for a tool (it returns JSON). **Your Python runs it**
  (`LOCAL exec`) — even when the function itself calls an internet API.
- **Several calls in one turn** are parallel; calls in later turns are sequential.
- **`finish_reason`** tells the loop what to do: `tool_calls` = keep going,
  `stop` = the answer is ready.
- **`messages_in_context`** grows every turn: the LLM has no memory, so the
  whole conversation is sent again each time.

Set `SHOW_EXECUTION_DETAILS = True` at the top of the script to also see the
model's reasoning in each turn and the agent's graph at startup.

## Troubleshooting

- **`429 Rate limit reached`** — the free Groq tier allows a limited number of
  requests per day *per model*, and each question uses 2–4 requests. Wait a
  few minutes, or set a different `GROQ_MODEL` in `.env`.
- **`GROQ_API_KEY not found`** — you haven't created `.env` yet, or the key
  is empty. See [Setup](#setup).
