import os
from openai import OpenAI
from dotenv import load_dotenv
from tools import TOOLS, execute_tool

load_dotenv()  # reads .env into environment variables
OPENAI_API_URL = os.environ["OPENAI_API_URL"]
# the SDK appends /chat/completions itself, so strip it from the configured endpoint URL
OPENAI_BASE_URL = OPENAI_API_URL.removesuffix("/").removesuffix("/chat/completions")
openai_client = OpenAI(base_url=OPENAI_BASE_URL, api_key=os.environ["OPENAI_API_KEY"], timeout=60)

MODEL = "gpt-4o-mini"

# safety net so a confused model cannot loop forever (and burn tokens)
MAX_AGENT_ITERATIONS = 10


def run_agent_loop(messages: list):
    """Agent loop: call the LLM, and while it keeps asking for tools, run them, append the
    results to `messages` and call the LLM again. Mutates `messages`.
    A tool result may lead the LLM to request another tool (e.g. city -> lat/long -> weather),
    which is why this is a loop and not a single follow-up call.
    Returns (final_message, input_tokens, output_tokens, used_tools).
    OpenAI exceptions are not caught here, the caller handles them."""
    input_tokens = 0
    output_tokens = 0
    used_tools = False

    for iteration in range(MAX_AGENT_ITERATIONS):
        response = openai_client.chat.completions.create(model=MODEL, messages=messages, tools=TOOLS)
        print(f"[agent loop {iteration + 1}] Response from OpenAI API:\n{response.model_dump_json(indent=4)}\n")
        input_tokens += response.usage.prompt_tokens
        output_tokens += response.usage.completion_tokens

        message = response.choices[0].message
        # how to recognize a tool call: the assistant message carries a non-empty tool_calls list
        if not message.tool_calls:
            return message, input_tokens, output_tokens, used_tools

        used_tools = True
        # the assistant message that requested the tools must go into the history first ...
        messages.append({
            "role": "assistant",
            "content": message.content,
            "tool_calls": [
                {"id": tc.id, "type": "function", "function": {"name": tc.function.name, "arguments": tc.function.arguments}}
                for tc in message.tool_calls
            ],
        })
        # ... followed by one role=tool message per call, matched by tool_call_id
        for tool_call in message.tool_calls:
            result = execute_tool(tool_call)
            print(f"Tool response from {tool_call.function.name}: {result}")
            messages.append({"role": "tool", "tool_call_id": tool_call.id, "content": result})

    print(f"Agent loop stopped after {MAX_AGENT_ITERATIONS} iterations without a final answer")
    return None, input_tokens, output_tokens, used_tools


def main():
    messages = [{"role": "user", "content": "how is the weather in bangalore"}]
    final_message, input_tokens, output_tokens, used_tools = run_agent_loop(messages)
    if final_message is None:
        print("Agent did not produce a final answer")
        return
    print(f"\nFinal answer: {final_message.content}")
    print(f"Input tokens: {input_tokens}, Output tokens: {output_tokens}, Used tools: {used_tools}")


if __name__ == "__main__":
    main()
