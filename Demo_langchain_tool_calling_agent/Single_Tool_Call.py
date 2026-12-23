"""
Langchain Version V1 - Agents (single tool)
"""

# ---------------------------------------------------------------------------
# True  -> print full execution details (agent graph, nodes, every message),
#          using the helpers in agent_execution_details.py
# False -> print only the normal Q / tool call / A output
# ---------------------------------------------------------------------------
SHOW_EXECUTION_DETAILS = True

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
    REQUIRED_KEY = os.getenv("GROQ_API_KEY")
elif PROVIDER == "gemini":
    MODEL = "google_genai:gemini-2.0-flash"
    REQUIRED_KEY = "GOOGLE_API_KEY"
else:  # openai
    MODEL = "openai:gpt-4o-mini"
    REQUIRED_KEY = "OPENAI_API_KEY"

# key = os.environ.get(REQUIRED_KEY)
# if not key:
#     raise SystemExit(
#         f"{REQUIRED_KEY} not found in environment. "
#         f"Add it to your .env for provider '{PROVIDER}'."
#     )
print(f"Provider={PROVIDER}  Model={MODEL}  REQUIRED_KEY={REQUIRED_KEY[5:15]}....")

# ---------------------------------------------------------------------------
# One tool
# ---------------------------------------------------------------------------
def get_weather(city: str) -> str:
    """Get the current weather for a given city."""
    print("Starting function: get_weather")
    result = f"The weather in {city} is too hot to handle, 38 degrees C."
    print("Ending function: get_weather")
    return result

# ---------------------------------------------------------------------------
# Build the agent
# ---------------------------------------------------------------------------
from langchain.agents import create_agent

SYSTEM_PROMPT = (
    "You are a helpful assistant. Use the available tools when needed. "
    "Always state the final result clearly and completely in your answer."
)

agent = create_agent(
    model=MODEL,
    tools=[get_weather],
    system_prompt=SYSTEM_PROMPT,
)

# ---------------------------------------------------------------------------
# Run a question and show the tool call + tool result.
# ---------------------------------------------------------------------------
def ask(question: str, show_steps: bool = True) -> None:
    if SHOW_EXECUTION_DETAILS:
        print("==== Starting function: ask ====")
        print(f'Invoking agent with "role": "user", "content": {question}')

    response = agent.invoke({"messages": [{"role": "user", "content": question}]})

    if SHOW_EXECUTION_DETAILS:
        details.print_response_details(response)
        print(f"A: {response['messages'][-1].content}")
        print("==== Ending function: ask ====")
        return

    print(f"\nQ: {question}")

    # Check whether the LLM decided to call a tool or answered directly.
    tool_calls = [
        tc
        for msg in response["messages"]
        if msg.type == "ai" and getattr(msg, "tool_calls", None)
        for tc in msg.tool_calls
    ]
    if tool_calls:
        names = ", ".join(tc["name"] for tc in tool_calls)
        print(f"   >> LLM response HAS a tool call -> tool used: {names}")
    else:
        print("   >> LLM response has NO tool call -> answered directly")

    if show_steps:
        for msg in response["messages"]:
            if msg.type == "ai" and getattr(msg, "tool_calls", None):
                for tc in msg.tool_calls:
                    print(f"   [tool call]   {tc['name']}({tc['args']})")
            elif msg.type == "tool":
                print(f"   [tool result] {msg.content}")

    print(f"A: {response['messages'][-1].content}")

# ---------------------------------------------------------------------------
# Demo
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    if SHOW_EXECUTION_DETAILS:
        details.print_agent_details(agent, MODEL, SYSTEM_PROMPT)
    ask("What is the weather like in New York?")
    ask("What is Google company?")
