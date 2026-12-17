# agent.py
# Block 11 — your first tiny AGENT: an LLM + one tool + a loop.
# The model decides, on its own, when to call the tool.
# Run:  python agent.py
import json
import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()
#client = OpenAI()
client = OpenAI(
    api_key=os.environ.get("GROQ_API_KEY"),
    base_url="https://api.groq.com/openai/v1"
)   # use your own key from .env
model="openai/gpt-oss-120b"

# ---- our tiny "database" (a dict standing in for a real one) ----
PRICES = {"shoes": 799, "hat": 399, "bag": 1420, "shorts": 1299, "pants": 1699}


# ---- Step 1: the tool is just a normal Python function ----
def get_price(item):
    print(f"[LOG]         get_price() started")
    print(f"[LOG]         🔧 tool called: get_price({item})")   # so you SEE it happen
    result = f"₹{PRICES.get(item.lower(), 'unknown')}"  # .get -> no crash if missing
    print(f"[LOG]         get_price() ended")
    return result


# ---- Step 2: describe the tool so the model knows it exists ----
tools = [{
    "type": "function",
    "function": {
        "name": "get_price",
        "description": "Get the price of a shop item the user asks about.",
        "parameters": {
            "type": "object",
            "properties": {"item": {"type": "string", "description": "the item name"}},
            "required": ["item"],
        },
    },
}]


# ---- Step 3: the loop — think -> maybe call tool -> answer ----
def agent(user_message, history=None):
    print("[LOG] agent() started")
    #messages = [{"role": "user", "content": user_message}]
    messages = []
    for turn in(history or []):   # 0 or more past turns
        content = turn["content"]
        if isinstance(content, list):   # Gradio 6 sends [{"type": "text", "text": "..."}]
            content = " ".join(part.get("text", "") for part in content if isinstance(part, dict))
        messages.append({"role": turn["role"], "content": content})
    messages.append({"role": "user", "content": user_message}) 
    print(f"[LOG] agent() messages so far: {messages}")
    # 1. send the message + the tools menu; the model may ask for a tool
    response = client.chat.completions.create(
        model=model, messages=messages, tools=tools)
    msg = response.choices[0].message
    print(f"[LOG] agent() model response: {msg}")

    # 2. did it ask for a tool?
    if msg.tool_calls:
        messages.append(msg)
        print(f"[LOG] agent() tool_calls: {msg.tool_calls}")
        print(f"[LOG] Tools calls in the message: {len(msg.tool_calls)}")
        print(f"[LOG] For loop - Iterating over tool calls...")
        for i,call in enumerate(msg.tool_calls):
            print(f"[LOG]     Tool call {i}: {call}")
            args = json.loads(call.function.arguments)   # 3. read its request...
            result = get_price(args["item"])             #    ...and run the real function
            print(f"[LOG]     Tool call {i} result: {result}")
            messages.append({
                "role": "tool",                          # a third role!
                "tool_call_id": call.id,
                "content": result,
            })
            print(f"[LOG]     Messages after tool call {i}: {messages}")
        # 4. send everything back so it can answer nicely
        response = client.chat.completions.create(model=model, messages=messages)
        print(f"[LOG] agent() model response after tool calls: {response.choices[0].message}")
        msg = response.choices[0].message
        print(f"[LOG] agent() final message: {msg}")
        print(f"[LOG] agent() New Tool calls in final message: {len(msg.tool_calls or [])}")

    print("[LOG] agent() ended")
    return msg.content


if __name__ == "__main__":
    print("[LOG] main() started")
    print("[LOG] agent() called with \"How much are the shoes?\"")
    print(agent("How much are the shoes?"))       # -> uses the tool -> "₹799"
    #print(agent("Hi! What can you help with?"))    # -> no tool needed -> just chats
    print("[LOG] main() ended")
